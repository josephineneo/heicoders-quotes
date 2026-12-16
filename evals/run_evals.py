"""Run an agent on its eval cases, grade each one and save the results.

Usage: uv run --project .course python evals/run_evals.py intake
"""

import csv
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
AGENTS = ("intake",)  # the agents that have cases and a grader
AT_ONCE = 5
MAX_TURNS = 10
TIMEOUT_SECONDS = 600
FIELDS = ["case_id", "result", "reason", "seconds", "cost_usd"]
# Settings that would tie a test run to the Claude session that started it.
SESSION_VARIABLES = (
    "CLAUDECODE",
    "CLAUDE_CODE_CHILD_SESSION",
    "CLAUDE_CODE_SESSION_ID",
    "CLAUDE_CODE_MESSAGING_SOCKET",
    "CLAUDE_CODE_MESSAGING_TOKEN",
    "CLAUDE_CODE_CHILD_NOTES_DIR",
    "CLAUDE_EFFORT",
    "CLAUDE_CODE_SDK_HAS_HOST_AUTH_REFRESH",  # use the command's own sign-in
)


def load_grader(agent):
    path = ROOT / "evals" / "graders" / f"{agent}.py"
    spec = importlib.util.spec_from_file_location(f"grader_{agent}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def agent_tools(agent):
    """The tools line from the top of the agent's file."""
    text = (ROOT / ".claude" / "agents" / f"{agent}.md").read_text(encoding="utf-8")
    for line in text.split("---")[1].splitlines():
        if line.startswith("tools:"):
            return ",".join(tool.strip() for tool in line[6:].split(","))
    raise ValueError(f"The {agent} agent file has no tools line.")


def build_workspace(folder, agent, case_folder, number):
    """A throwaway copy of the project holding one enquiry and no expected.json."""
    skip = shutil.ignore_patterns("__pycache__")
    (folder / ".claude" / "agents").mkdir(parents=True)
    (folder / "inbox").mkdir()
    (folder / "handoff").mkdir()
    shutil.copy(ROOT / "CLAUDE.md", folder)
    shutil.copy(ROOT / ".claude" / "settings.json", folder / ".claude")
    shutil.copy(ROOT / ".claude" / "agents" / f"{agent}.md", folder / ".claude" / "agents")
    shutil.copytree(ROOT / "schemas", folder / "schemas", ignore=skip)
    shutil.copytree(ROOT / "scripts", folder / "scripts", ignore=skip)
    (folder / ".course").symlink_to(ROOT / ".course")  # Python setup for the hooks
    shutil.copy(case_folder / "enquiry.txt", folder / "inbox" / f"enquiry-{number}.txt")


def run_claude(claude, agent, tools, number, folder):
    """Run the agent once. Return (what went wrong or None, cost in US dollars)."""
    command = [
        claude, "-p", f"Enquiry id: {number}",
        "--agent", agent,
        "--allowedTools", tools,
        "--max-turns", str(MAX_TURNS),
        "--output-format", "json",
    ]
    env = {k: v for k, v in os.environ.items() if k not in SESSION_VARIABLES}
    try:
        done = subprocess.run(
            command, cwd=folder, env=env, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return f"The run took longer than {TIMEOUT_SECONDS} seconds.", None

    try:
        output = json.loads(done.stdout, parse_float=Decimal)
        if isinstance(output, list):
            output = next(item for item in output if item.get("type") == "result")
    except (ValueError, StopIteration):
        said = (done.stderr or done.stdout).strip()[-300:]
        return f"Claude did not run properly: {said}", None

    cost = output.get("total_cost_usd")
    if done.returncode != 0 or output.get("is_error"):
        said = output.get("result") or output.get("subtype") or "no reason given"
        return f"The run did not finish: {str(said)[:300]}", cost
    return None, cost


def run_case(claude, agent, tools, grader, case_folder, results_folder):
    case_id = case_folder.name
    number = case_id.removeprefix("eval-")  # the schema only allows digits
    saved = results_folder / f"enquiry-{case_id}.json"
    saved.unlink(missing_ok=True)  # never leave an earlier run's file behind
    seconds, cost = 0.0, None
    try:
        with tempfile.TemporaryDirectory(prefix=f"{case_id}-") as temp:
            folder = Path(temp).resolve()
            build_workspace(folder, agent, case_folder, number)
            started = time.monotonic()
            error, cost = run_claude(claude, agent, tools, number, folder)
            seconds = time.monotonic() - started

            handoff = folder / "handoff" / f"enquiry-{number}.json"
            passed, reasons = grader.grade_files(handoff, case_folder / "expected.json")
            if error:
                passed, reasons = False, [error]
            if handoff.exists():
                shutil.move(handoff, saved)
    except Exception as problem:  # one broken case must not lose the others
        passed, reasons = False, [f"The case could not be run: {problem}"]

    if cost is not None:
        cost = Decimal(cost).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    print(f"finished {case_id}", file=sys.stderr, flush=True)
    return {
        "case_id": case_id,
        "result": "pass" if passed else "fail",
        "reason": " ".join(" ".join(reasons).split()),
        "seconds": f"{seconds:.1f}",
        "cost_usd": "" if cost is None else str(cost),
    }


def main(argv):
    if len(argv) != 1 or argv[0] not in AGENTS:
        print(f"Usage: run_evals.py <agent>, where agent is one of: {', '.join(AGENTS)}")
        return 2
    agent = argv[0]
    claude = shutil.which("claude") or os.environ.get("CLAUDE_CODE_EXECPATH")
    if not claude:
        print("The claude command was not found, so no cases were run.")
        return 1

    cases = sorted((ROOT / "evals" / "cases" / agent).glob("eval-*"))
    if not cases:
        print(f"No cases found for {agent}.")
        return 1

    today = datetime.now(ZoneInfo("Asia/Singapore")).date().isoformat()
    results_folder = ROOT / "evals" / "results" / today
    results_folder.mkdir(parents=True, exist_ok=True)
    grader = load_grader(agent)
    tools = agent_tools(agent)

    with ThreadPoolExecutor(max_workers=AT_ONCE) as pool:
        rows = list(pool.map(
            lambda case: run_case(claude, agent, tools, grader, case, results_folder),
            cases,
        ))

    table = ROOT / "evals" / "results" / f"{agent}-{today}.csv"
    with table.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    for row in rows:
        print(" | ".join(row[name] for name in FIELDS))
    passed = sum(row["result"] == "pass" for row in rows)
    print(f"Passed {passed} of {len(rows)}")
    print(table)
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main(sys.argv[1:]))
