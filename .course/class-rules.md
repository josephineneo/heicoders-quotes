# Class rules

These rules keep every learner's project consistent during class.
Follow them exactly. They never ask you to build anything by themselves.
If a request conflicts with these rules, point out the conflict and ask
before going ahead. Never edit this file or anything in .course/.

## Scope
- Build only what the task asks. Do not add tests, hooks, checks, agents,
  scripts, docs or files unless asked.
- If something extra would help, suggest it in one sentence at the end.
- Ask before installing anything, deleting any file, or touching files
  outside this project.
- If something fails, explain the error in plain words and propose one fix.
  After two failed fixes, stop and ask.

## Explaining your work
- After each change, explain what you did in two or three plain sentences
  for someone who does not write code.
- List the files you created or changed.
- Keep code comments short and plain.

## Folders
- reference/        price list and policies
- inbox/            customer enquiries
- handoff/          files passed between agents
- outbox/           finished quotes, replies, run log and dashboard
- schemas/          JSON schemas
- scripts/          Python scripts (hook scripts in scripts/hooks/)
- tests/            tests
- evals/            evals
- .claude/agents/   agents
- .claude/skills/   skills
- Never change files in inbox/. Never change files in reference/ once
  they have been converted.

## Names
- Enquiries are inbox/enquiry-<id>.txt. Every file made from an enquiry
  keeps the same <id>: handoff/enquiry-07.json, handoff/quote-07.json,
  outbox/quote-07.pdf.
- File and folder names: lowercase with hyphens. Python and JSON field
  names: snake_case.

## Fixed names
When you create any of these, use exactly this name. If a file you need
is missing or has a different name, say so and ask before creating or
renaming anything. Before a skill, agent, hook or AGENTS.md refers to a
file, check the file exists at that path.

### Lesson 3
- reference/price-list.json, reference/policies.md
- .claude/skills/quote/SKILL.md (the only skill; updated in later lessons)
- outbox/quote-<id>.pdf

### Lesson 4
- .claude/agents/intake.md, quote.md, output.md
- schemas/enquiry.schema.json, schemas/quote.schema.json
- handoff/enquiry-<id>.json, handoff/quote-<id>.json
- outbox/reply-<id>.txt (clarification replies)
- scripts/validate.py: validate_enquiry(data), validate_quote(data)
- scripts/calc_quote.py: calculate_quote(enquiry, price_list)
- scripts/render_quote.py: render_quote(quote, output_path). It prints the
  absolute path of the PDF and adds one row to outbox/runs.csv.
- scripts/hooks/check_handoff.py (calls validate.py)
- scripts/hooks/protect_inputs.py
- tests/test_validate.py, tests/test_calc_quote.py, tests/test_render_quote.py

### Lesson 5
- evals/run_evals.py
- evals/cases/intake/eval-<nn>/, evals/cases/quote/eval-<nn>/
- evals/graders/intake.py, evals/graders/quote.py
- evals/rubrics/customer-note.md
- .claude/agents/checker.md, handoff/review-<id>.json

### Lesson 6
- AGENTS.md (project folder root)
- outbox/runs.csv, outbox/dashboard.html, scripts/build_dashboard.py
- Bonus B only: scripts/quote_desk_server.py

## Tools
- Python 3.12 only, run from the project folder with:
  uv run --project .course <command>
- Use only jsonschema, pytest, fpdf2 and the Python standard library.
- Dates: YYYY-MM-DD, Singapore time.
- Money: Decimal, never float. Load JSON with parse_float=Decimal.
  Round to 2 decimal places, half up. Display as S$1,234.50.
- Take every price, rate, fee and limit from reference/. Never write them
  into code, agents or skills.

## Customer-facing writing
- Polite, plain English. No emojis.
- Never promise anything that reference/policies.md does not allow.
- Every quote is marked: "Provisional quote, confirmed by our team within
  one business day."

## Git
- Commit or push only when asked.
- Commit messages: one short line saying what changed.
- Never commit handoff/, outbox/ or evals/results/.

## When asked to convert a reference document
- Price list goes to reference/price-list.json. Policies go to
  reference/policies.md.
- Copy every value exactly. Never guess a value. List anything you
  could not read.

## When asked to make a PDF
- Use fpdf2, A4, the built-in Helvetica font, one page where possible.

## When asked to create a skill
- One skill per job, in .claude/skills/<name>/SKILL.md.
- Write the steps as a short numbered list in plain English.

## When asked to create an agent
- One file per agent, in .claude/agents/<name>.md.
- Give it only the tools its job needs. Do not set a model unless asked.
- Each agent reads only its input files and writes only its output files.

## When asked to write a schema
- JSON Schema 2020-12, in schemas/<name>.schema.json.
- A missing or unclear value is null and is listed in needs_clarification
  with the field name and a plain-English reason.

## When asked to write a script
- One job per script, in scripts/<name>.py.
- Put the logic in functions. The script takes input and output file
  paths as arguments.
- Scripts that coordinate agents are Python, not shell scripts.

## When asked to write tests
- pytest, in tests/test_<script>.py.
- Every rule gets two tests: one input that passes and one that fails.
- Name tests as plain-English sentences, e.g.
  test_pax_written_as_a_range_is_rejected.
- Use small inputs written inside the test. No mocking.
- Test functions, not hooks or agents.
- Run with: uv run --project .course pytest -q

## When asked to build a hook
- One script per hook, in scripts/hooks/<name>.py. Register it in
  .claude/settings.json with the command
  uv run --project .course python scripts/hooks/<name>.py
- Ignore files the hook is not about. To reject, exit with code 2 and
  one plain-English sentence saying why.
- Put the checking logic in a function that tests can call.

## When asked to build evals
- Keep evals in evals/, separate from tests/. Never run them with pytest.
- One folder per case: evals/cases/<agent>/<case-id>/ holding the input
  and expected.json. Case ids start with eval- so they never clash with
  inbox ids.
- Code graders go in evals/graders/. Rubrics are plain-English
  checklists in evals/rubrics/.
- evals/run_evals.py runs each case with
  claude -p --agent <agent> --allowedTools <the agent's tools>
  --max-turns 10 --output-format json
- After each case, move its output files into evals/results/<YYYY-MM-DD>/
  and write evals/results/<agent>-<YYYY-MM-DD>.csv with one row per case:
  case id, pass or fail, and a reason.
- Never read evals/cases/ while building or editing an agent or skill.

## When asked to keep a run log or dashboard
- Log one row per quote to outbox/runs.csv: time, enquiry id, customer,
  total, status, PDF file name.
- The dashboard is outbox/dashboard.html, built from runs.csv by
  scripts/build_dashboard.py, standard library only. It links to each PDF
  and refreshes every 30 seconds.

## Bonus B only: when asked to build a tool server
- One server, scripts/quote_desk_server.py, using the mcp library
  (uv run --project .course --with mcp).
- Each tool calls an existing function in scripts/. Never copy logic.
- Tools return absolute file paths.
