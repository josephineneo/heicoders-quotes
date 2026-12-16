"""Check handoff data against the schemas in schemas/."""
import json
import sys
from decimal import Decimal
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import best_match

SCHEMAS = Path(__file__).resolve().parent.parent / "schemas"

TYPE_WORDS = {
    "string": "text in quotes", "integer": "a whole number", "array": "a list",
    "object": "a group of named fields", "null": "empty (null)",
}


def validate_enquiry(data):
    """Return one phrase saying what to fix, or None if the data is fine."""
    return _validate(data, "enquiry")


def validate_quote(data):
    """Return one phrase saying what to fix, or None if the data is fine."""
    return _validate(data, "quote")


def _validate(data, kind):
    schema = json.loads((SCHEMAS / f"{kind}.schema.json").read_text(encoding="utf-8"))
    error = best_match(Draft202012Validator(schema).iter_errors(data))
    return None if error is None else _describe(error)


def _describe(error):
    """Turn a jsonschema error into plain English."""
    where = ""
    for part in error.absolute_path:
        if isinstance(part, int):
            where += f" item {part + 1}"
        else:
            where += f".{part}" if where else part
    name = where or "the file"
    rule, wanted = error.validator, error.validator_value

    if rule == "required":
        missing = [field for field in wanted if field not in error.instance]
        return f"add the missing field(s) {', '.join(missing)} to {name}"
    if rule == "additionalProperties":
        known = error.schema.get("properties", {})
        extra = [field for field in error.instance if field not in known]
        return f"remove the field(s) {', '.join(extra)} from {name}, which are not allowed"
    if rule == "type":
        kinds = [wanted] if isinstance(wanted, str) else wanted
        words = " or ".join(TYPE_WORDS.get(kind, kind) for kind in kinds)
        return f"make {name} {words}"
    if rule == "pattern":
        if where.endswith("_date"):
            return f"write {name} as YYYY-MM-DD"
        if where == "enquiry_id":
            return f'write {name} as digits in quotes, such as "07"'
        return f'write {name} as a plain amount, such as "40.00"'
    if rule == "enum":
        return f"set {name} to one of: {', '.join(wanted)}"
    if rule == "minimum":
        return f"make {name} at least {wanted}"
    if rule in ("minLength", "minItems"):
        return f"fill in {name}, which must not be empty"
    return f"correct {name}: {error.message}"


def main(path):
    """Check one handoff file from the command line."""
    data = json.loads(Path(path).read_text(encoding="utf-8"), parse_float=Decimal)
    check = validate_quote if Path(path).name.startswith("quote-") else validate_enquiry
    problem = check(data)
    print(problem or "OK")
    return 1 if problem else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
