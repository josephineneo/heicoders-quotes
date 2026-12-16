"""Hook: stop the intake agent from looking at anything in reference/."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REASON = "The intake agent may not look in reference/; use only the enquiry and its schema."


def parts(path):
    # Lower case because macOS treats Reference/ and reference/ as the same folder.
    return [part.casefold() for part in path.resolve().parts]


def check_event(event):
    """Return one sentence saying why the call is rejected, or None to allow it."""
    if event.get("agent_type") != "intake":
        return None
    tool = event.get("tool_name")
    tool_input = event.get("tool_input", {})
    base = Path(event.get("cwd") or ROOT)
    reference = parts(ROOT / "reference")

    if tool == "Read" and "file_path" in tool_input:
        target = parts(base / tool_input["file_path"])
        return REASON if target[:len(reference)] == reference else None

    if tool in ("Grep", "Glob"):
        target = parts(base / (tool_input.get("path") or "."))
        # A search of a parent folder would reach into reference/ too.
        shared = min(len(target), len(reference))
        pattern = tool_input.get("pattern", "") if tool == "Glob" else tool_input.get("glob", "")
        if target[:shared] == reference[:shared] or "reference" in pattern.casefold():
            return REASON
    return None


def main():
    sentence = check_event(json.load(sys.stdin))
    if sentence:
        print(sentence, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
