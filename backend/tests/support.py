import json
from pathlib import Path

from app.errors import Problem

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
PRODUCT, VOICE, PERSONAL = [path.read_text() for path in sorted(SAMPLES.glob("*.txt"))]


def action(
    title, quote, *, owner=None, due=None, priority="medium", priority_quote=None, kind="explicit"
):
    return {
        "title": title,
        "kind": kind,
        "source_quote": quote,
        "owner": owner,
        "owner_quote": quote if owner else None,
        "due_text": due,
        "due_quote": quote if due else None,
        "priority": priority,
        "priority_quote": priority_quote,
    }


def result(*actions, summary="The note is ready for review.", points=None):
    return json.dumps({"summary": summary, "key_points": points or [], "actions": actions})


class FixtureProvider:
    configured = True
    label = "Deterministic test fixture"
    model = "test-fixture"

    def analyze(self, context):
        if context.body == "Fixture: malformed result":
            return "not JSON"
        if context.body.startswith("Fixture: service unavailable"):
            raise Problem(
                503,
                "AI_RATE_LIMIT",
                "Azure is rate limiting requests. Your draft is saved; wait a moment before retrying.",
                True,
            )
        if context.body == PRODUCT:
            return result(
                action(
                    "Review the API documentation",
                    "Sarah will review the API documentation by Friday.",
                    owner="Sarah",
                    due="Friday",
                ),
                action(
                    "Finish the integration tests",
                    "Thabo must prioritise the integration tests and finish them by 2026-12-24.",
                    owner="Thabo",
                    due="2026-12-24",
                    priority="high",
                    priority_quote="must prioritise",
                ),
                action(
                    "Prepare a short announcement",
                    "Marketing to prepare a short announcement; no rush.",
                    owner="Marketing",
                    priority="low",
                    priority_quote="no rush",
                ),
                summary="The release candidate is stable enough for QA and the landing page is already published. The team agreed to review the API documentation, finish integration tests and prepare a short announcement.",
                points=[
                    "Release candidate can enter QA.",
                    "The landing page is already published.",
                ],
            )
        if context.body == VOICE:
            return result(
                action(
                    "Update the course outline",
                    "I will update the course outline tomorrow, and send it for review.",
                    owner="Frank",
                    due="tomorrow",
                ),
                action(
                    "Update the website", "Someone needs to update the website — not sure who yet."
                ),
                action(
                    "Investigate the authentication issue",
                    "Maybe investigate the authentication issue next week?",
                    due="next week",
                    kind="suggested",
                ),
                summary="The course outline needs updating and review, and the website update has no named owner. Investigating authentication is only a suggestion; the login button has already been fixed.",
                points=[
                    "Course outline update is planned for tomorrow.",
                    "Website ownership remains open.",
                ],
            )
        if context.body == PERSONAL:
            return result(
                action("Book a study session", "Need to book a study session, no date yet."),
                action(
                    "Prepare the security lab",
                    "Urgent: prepare the security lab by tomorrow.",
                    due="tomorrow",
                    priority="high",
                    priority_quote="Urgent",
                ),
                action(
                    "Ask Sipho about room availability",
                    "Ask Sipho to confirm whether the room is available (no date agreed).",
                ),
                action(
                    "Read the new research paper",
                    "Maybe read the new research paper later.",
                    kind="suggested",
                    due="later",
                ),
                summary="A study session and room availability need attention, and the security lab is urgent. Reading the new paper is tentative.",
            )
        return result(summary="The note contains information but no new commitments.")
