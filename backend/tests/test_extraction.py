from datetime import date

import pytest

from app.errors import Problem
from app.services.dates import resolve_deadline
from app.services.extraction import NoteContext, validate_analysis
from tests.support import action, result

REFERENCE = date(2026, 12, 22)


@pytest.mark.parametrize(
    ("cue", "expected"),
    [
        ("today", REFERENCE),
        ("by tomorrow", date(2026, 12, 23)),
        ("Friday", date(2026, 12, 25)),
        ("Tuesday", None),
        ("next Friday", None),
        ("03/04/2027", None),
        ("soon", None),
        ("25 December 2026", date(2026, 12, 25)),
        ("December 25", None),
        ("2027-02-29", None),
        ("2028-02-29", date(2028, 2, 29)),
        ("asap", None),
    ],
)
def test_supported_deadlines(cue, expected):
    assert resolve_deadline(cue, REFERENCE) == expected


def check(body, raw, author=None):
    return validate_analysis(
        raw, NoteContext(body, "", author, REFERENCE, "Africa/Johannesburg"), None, "fixture"
    )


def test_literal_provenance_conservative_uncertainty_and_exact_deduplication():
    body = "I will send <b>the report</b> tomorrow.\nMaybe look at billing next Friday.\nAsk Sipho about the room."
    exact = action(
        "Send <b>the report</b>",
        "I will send <b>the report</b> tomorrow.",
        owner="Frank",
        due="tomorrow",
        priority="high",
        priority_quote="tomorrow",
    )
    output = check(
        body,
        result(
            exact,
            exact,
            action(
                "Check billing", "Maybe look at billing next Friday.", owner="Admin", due="Friday"
            ),
            action("Ask about the room", "Ask Sipho about the room.", owner="Sipho"),
            action("Invented", "this is not in the source"),
        ),
    )
    assert len(output.candidates) == 3 and "1" in output.warnings[0]
    first, second, third = output.candidates
    assert (
        first.owner is None and first.dueDate == date(2026, 12, 23) and first.priority == "medium"
    )
    assert first.sourceQuote in body and first.selected
    assert (
        second.owner is None
        and second.dueDate is None
        and second.kind == "suggested"
        and not second.selected
    )
    assert third.owner is None
    assert check(body, result(exact), "Frank").candidates[0].owner == "Frank"


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "{}",
        "x" * 64001,
        result(action("Hallucination", "Nonexistent quote")),
        result(*([action("Task", "Notes")] * 31)),
    ],
)
def test_malformed_oversize_or_all_invalid(raw):
    with pytest.raises(Problem, match="saved") as exc:
        check("Notes", raw)
    assert exc.value.status == 502


def test_conflicting_cues_are_not_resolved():
    body = "Lee will check it by Thursday or Friday."
    item = action("Check it", body, owner="Lee", due="Thursday")
    item["due_quote"] = "by Thursday"
    assert check(body, result(item)).candidates[0].dueDate is None
