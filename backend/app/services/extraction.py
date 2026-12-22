import re
from dataclasses import dataclass
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from ..errors import Problem
from ..models import uid
from ..schemas import Analysis, Candidate, Points, Priority, Summary, Title
from .dates import resolve_deadline

PROMPT_VERSION = "clarity-extract-1"
MAX_OUTPUT_BYTES = 64000
HIGH_CUE = r"urgent(?:ly)?|high priority|must (?:be )?prioriti[sz](?:e|ed)|top priority|asap"
LOW_CUE = r"low priority|no rush|not urgent|when you have time"
TENTATIVE = r"^\s*(?:[-•]\s*)?(?:maybe|consider|we should probably|we could|perhaps)\b"
VAGUE_OWNER = {
    "i",
    "me",
    "myself",
    "we",
    "us",
    "someone",
    "somebody",
    "anyone",
    "the team",
    "team",
    "everyone",
    "they",
    "you",
    "tbd",
    "unassigned",
    "unknown",
    "none",
}


@dataclass(frozen=True)
class NoteContext:
    body: str
    title: str
    author: str | None
    reference_date: date
    timezone: str


def bounded(length):
    return StringConstraints(min_length=1, max_length=length)


class ModelAction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    title: Title
    kind: Literal["explicit", "suggested"]
    source_quote: Annotated[str, bounded(1500)]
    owner: Annotated[str, bounded(100)] | None
    owner_quote: Annotated[str, bounded(500)] | None
    due_text: Annotated[str, bounded(100)] | None
    due_quote: Annotated[str, bounded(500)] | None
    priority: Priority
    priority_quote: Annotated[str, bounded(500)] | None


class ModelResult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    summary: Summary
    key_points: Points
    actions: Annotated[list[ModelAction], Field(max_length=30)]


def bad_result(
    message="The AI returned a result Clarity could not verify. Your note is saved; try again.",
):
    return Problem(502, "AI_INVALID_RESULT", message, True)


def matches(phrase, text):
    return re.search(rf"(?<!\w)(?:{phrase})(?!\w)", text, flags=re.IGNORECASE) is not None


def literal(field_quote, excerpt):
    return field_quote if field_quote and field_quote.strip() and field_quote in excerpt else None


def owner_for(action, owner_quote, context, flags):
    owner = (action.owner or "").strip()
    if owner and owner.casefold() not in VAGUE_OWNER and owner_quote:
        if matches(re.escape(owner), owner_quote):
            # A mentioned recipient is not the person responsible for asking them.
            if not matches(
                rf"(?:ask|tell|remind|email|call|contact)\s+{re.escape(owner)}", action.source_quote
            ):
                return owner
        if (
            context.author
            and owner.casefold() == context.author.casefold()
            and matches(r"I|me", owner_quote)
        ):
            flags.append("Owner uses the supplied author for first-person wording. Please verify.")
            return context.author
    flags.append("Owner not specified or evidence unclear.")
    return None


def validate_analysis(raw, context, project_id, model):
    if not isinstance(raw, str) or len(raw.encode()) > MAX_OUTPUT_BYTES:
        raise bad_result()
    try:
        result = ModelResult.model_validate_json(raw)
    except ValidationError:
        raise bad_result() from None
    candidates = []
    lost = 0
    fingerprints = set()
    for action in result.actions:
        excerpt = action.source_quote
        if not excerpt.strip() or excerpt not in context.body:
            lost += 1
            continue
        kind = "suggested" if re.search(TENTATIVE, excerpt, re.IGNORECASE) else action.kind
        flags = (
            ["Tentative wording — included only if you select it."] if kind == "suggested" else []
        )
        owner_quote = literal(action.owner_quote, excerpt)
        due_quote = literal(action.due_quote, excerpt)
        priority_quote = literal(action.priority_quote, excerpt)
        owner = owner_for(action, owner_quote, context, flags)
        due_text = (action.due_text or "").strip() or None
        due = None
        if due_text:
            if due_quote and matches(re.escape(due_text), due_quote):
                due = resolve_deadline(due_text, context.reference_date)
                has_qualifier = matches(
                    rf"(?:next|this coming|this|last|possibly)\s+(?:{re.escape(due_text)})", excerpt
                )
                has_conflict = matches(r"or|either", due_quote) or re.search(
                    r"\bby\b[^.?!;\n]+\bor\b", excerpt, re.IGNORECASE
                )
                if has_qualifier or has_conflict:
                    due = None
            if due is None:
                flags.append("Deadline cue is ambiguous, unsupported or not tied to this action.")
        priority = action.priority
        if priority != "medium":
            cue = HIGH_CUE if priority == "high" else LOW_CUE
            if (
                not priority_quote
                or not matches(cue, priority_quote)
                or (priority == "high" and matches(r"not urgent", priority_quote))
            ):
                priority = "medium"
                flags.append(
                    "Priority set to Medium because the source did not support the suggested priority."
                )
        fingerprint = (
            " ".join(action.title.casefold().split()),
            excerpt,
            (owner or "").casefold(),
            due,
            due_text,
        )
        if fingerprint in fingerprints:
            continue
        fingerprints.add(fingerprint)
        candidates.append(
            Candidate(
                id=uid(),
                title=action.title,
                kind=kind,
                sourceQuote=excerpt,
                owner=owner,
                dueDate=due,
                dueText=due_text,
                priority=priority,
                flags=flags,
                selected=kind == "explicit",
                projectId=project_id,
                evidence={"owner": owner_quote, "deadline": due_quote, "priority": priority_quote},
            )
        )
    if lost and not candidates:
        raise bad_result(
            "The AI’s action quotes did not match your note. Your note is saved; try again."
        )
    return Analysis(
        summary=result.summary,
        keyPoints=result.key_points,
        candidates=candidates,
        warnings=[f"{lost} action(s) omitted because their quotes did not match the original."]
        if lost
        else [],
        promptVersion=PROMPT_VERSION,
        model=model,
    )
