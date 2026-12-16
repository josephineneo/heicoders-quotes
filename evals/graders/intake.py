"""Grade one intake handoff file against one expected.json (see evals/README.md)."""

import json
import sys
from decimal import Decimal
from pathlib import Path

# Our schema's pricing field names -> the names used in expected.json.
PRICING_FIELDS = {
    "event_date": "event_date",
    "guests": "pax",
    "address": "delivery_address",
}

MISSING = object()  # a field left out is not the same as null


def show(value):
    return "no such field" if value is MISSING else json.dumps(value, default=str)


def check_includes(label, actual, wanted):
    """The text must contain `wanted` (any case), or be null when `wanted` is null."""
    if wanted is None:
        if actual is None:
            return None
        return f"The {label} should be null, but the file has {show(actual)}."
    if isinstance(actual, str) and wanted.casefold() in actual.casefold():
        return None
    return f"The {label} should contain {show(wanted)}, but the file has {show(actual)}."


def check_equals(label, actual, wanted):
    """The value must equal `wanted`, unless the case marks it "any"."""
    if wanted == "any" or actual == wanted:
        return None
    return f"The {label} should be {show(wanted)}, but the file has {show(actual)}."


def check_flags(clarifications, wanted):
    """The right pricing fields are flagged, and nothing else is."""
    if not isinstance(clarifications, list) or not all(
        isinstance(item, dict) and isinstance(item.get("field"), str)
        for item in clarifications
    ):
        return "needs_clarification is not a list of entries that each name a field."

    names = [item["field"] for item in clarifications]
    flagged = {PRICING_FIELDS[name] for name in names if name in PRICING_FIELDS}
    others = sorted({name for name in names if name not in PRICING_FIELDS})
    ours = {theirs: name for name, theirs in PRICING_FIELDS.items()}

    problems = []
    if wanted == "at least one":
        if not flagged:
            problems.append("no pricing field was flagged, but at least one should be")
    else:
        missing = sorted(ours.get(name, name) for name in set(wanted) - flagged)
        extra = sorted(ours[name] for name in flagged - set(wanted))
        if missing:
            problems.append(f"should have flagged {', '.join(missing)}")
        if extra:
            problems.append(f"should not have flagged {', '.join(extra)}")
    if others:
        problems.append(
            "asked the customer about something the quote doesn't need"
            f" ({', '.join(others)})"
        )

    if not problems:
        return None
    text = "; ".join(problems)
    return text[0].upper() + text[1:] + "."


def grade(handoff, expected):
    """Return (passed, reasons) for one handoff and one expected result."""
    if not isinstance(handoff, dict):
        return False, ["The handoff file does not hold a set of named fields."]

    results = [
        check_includes(
            "customer name",
            handoff.get("customer", MISSING),
            expected["customer_name_includes"],
        ),
        check_equals(
            "event date",
            handoff.get("event_date", MISSING),
            expected["event_date"],
        ),
        check_equals(
            "number of guests",
            handoff.get("guests", MISSING),
            expected["pax"],
        ),
        check_includes(
            "delivery address",
            handoff.get("address", MISSING),
            expected["delivery_address_includes"],
        ),
        check_flags(handoff.get("needs_clarification"), expected["flags"]),
    ]
    reasons = [reason for reason in results if reason]
    return not reasons, reasons


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), parse_float=Decimal)


def grade_files(handoff_path, expected_path):
    """Return (passed, reasons). A missing or unreadable handoff is a fail."""
    expected = load(expected_path)
    try:
        handoff = load(handoff_path)
    except FileNotFoundError:
        return False, ["No handoff file was written."]
    except ValueError:
        return False, ["The handoff file is not valid JSON."]
    return grade(handoff, expected)


def main(argv):
    if len(argv) != 2:
        print("Usage: intake.py <handoff.json> <expected.json>")
        return 2
    passed, reasons = grade_files(*argv)
    print("pass" if passed else "fail")
    for reason in reasons:
        print(f"- {reason}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
