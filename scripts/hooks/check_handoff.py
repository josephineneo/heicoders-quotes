"""Hook: after a write to handoff/, check the file against its schema."""
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HANDOFF = ROOT / "handoff"
sys.path.insert(0, str(ROOT / "scripts"))

from validate import validate_enquiry, validate_quote  # noqa: E402

CHECKS = {"enquiry": validate_enquiry, "quote": validate_quote}


def check_file(path):
    """Return one sentence saying what to fix, or None if there is nothing to say."""
    path = Path(path)
    match = re.fullmatch(r"(enquiry|quote)-.+\.json", path.name)
    if not match or not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"), parse_float=Decimal)
    except ValueError as error:
        line = getattr(error, "lineno", None)
        at = f" near line {line}" if line else ""
        return f"Fix handoff/{path.name}: it is not valid JSON{at}."
    problem = CHECKS[match.group(1)](data)
    return f"Fix handoff/{path.name}: {problem}." if problem else None


def written_files(event):
    """List the handoff/ files a tool call may have written."""
    tool_input = event.get("tool_input", {})
    if event.get("tool_name") == "Bash":
        # Scripts write files too, so look for handoff paths in the command.
        names = re.findall(r"handoff/([\w.-]+\.json)", tool_input.get("command", ""))
        return [HANDOFF / name for name in dict.fromkeys(names)]
    if "file_path" not in tool_input:
        return []
    path = (ROOT / tool_input["file_path"]).resolve()
    return [path] if path.parent == HANDOFF else []


def main():
    for path in written_files(json.load(sys.stdin)):
        sentence = check_file(path)
        if sentence:
            print(sentence, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
