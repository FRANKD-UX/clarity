import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

WEEKDAYS = "monday tuesday wednesday thursday friday saturday sunday".split()
MONTHS = (
    "january february march april may june july august september october november december".split()
)


def today(timezone):
    return datetime.now(ZoneInfo(timezone)).date()


def resolve_deadline(raw, reference):
    cue = re.sub(r"^(?:by|on|before|due)\s+", "", raw.strip().lower())
    try:
        if cue == "today":
            return reference
        if cue == "tomorrow":
            return reference + timedelta(days=1)
        if cue in WEEKDAYS:
            offset = (WEEKDAYS.index(cue) - reference.weekday()) % 7
            return reference + timedelta(days=offset) if offset else None
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", cue):
            return date.fromisoformat(cue)
        match = re.fullmatch(r"(\d{1,2})\s+([a-z]+)\s+(\d{4})", cue)
        if match and match[2] in MONTHS:
            return date(int(match[3]), MONTHS.index(match[2]) + 1, int(match[1]))
    except (ValueError, OverflowError):
        pass
    return None
