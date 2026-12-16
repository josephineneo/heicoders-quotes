# Progress

## Current state
- The price list and policies are converted: reference/price-list.json and reference/policies.md.
- The quote skill exists at .claude/skills/quote/SKILL.md and is committed.
- Enquiry 03 was quoted earlier at S$1,153.58 including GST. outbox/quote-03.pdf is no longer in the folder.
- The hooks, PDF script, validation and intake evals were committed and pushed to GitHub main on 2026-12-16 (74a83f1).
- Four agents exist in .claude/agents/: intake (Read, Write), quote (Read, Write, Bash), checker (Read, Write), output (Read, Bash). The quote skill runs them in that order. The checker and the updated skill were committed and pushed to GitHub main on 2026-12-16 (8365541).
- scripts/calc_quote.py now does all the sums, with tests in tests/test_calc_quote.py (30 passing at the last run). The quote agent calls it instead of calculating.
- scripts/render_quote.py now makes the PDF and adds a row to outbox/runs.csv, with tests in tests/test_render_quote.py. The output agent calls it, so the layout is no longer inside the agent. All 55 tests passed at the last run.
- schemas/enquiry.schema.json and schemas/quote.schema.json exist.
- scripts/validate.py checks handoff data against those schemas. A hook, scripts/hooks/check_handoff.py, registered in .claude/settings.json, runs it after a write to handoff/ and rejects a bad file with one sentence. All current handoff files pass.
- A second hook, scripts/hooks/block_intake_reference.py, also in .claude/settings.json, stops the intake agent from reading or searching reference/.
- evals/graders/intake.py marks one handoff file against one expected.json. The quote grader is not built.
- evals/run_evals.py runs the intake cases, five at a time, each in a temporary copy of the project that holds the enquiry but not expected.json. Results go to evals/results/.
- Enquiry 09 has been quoted: outbox/quote-09.pdf, total S$1,382.67 including GST. Nothing has been sent.
- handoff/ holds enquiry files for 01, 02, 06, 08 and 09, and a quote file for 09. It also holds quote-07.json and review-07.json from a checker test.
- Enquiry 01 was quoted once at S$1,233.88. It was then run again, stopped on missing dietary needs, and left a draft reply, outbox/reply-01.txt. Nothing has been sent.
- Enquiries 02, 06 and 08 were run through the quote skill and each needs clarification, so no quote or PDF was made. Draft replies to the customers are in outbox/reply-02.txt, reply-06.txt and reply-08.txt. They have not been sent.

## Done
- Converted the price list and policies, and added a Sources section to CLAUDE.md.
- Wrote the quote skill and committed it ("Add quote skill").
- Quoted enquiry 03: Classic Buffet for 35 guests, drinks for 35, 15% short-notice surcharge, S$40 delivery, 9% GST.
- outbox/ is not committed, as the class rules require, so the PDF exists only on this computer.

- Created the intake, quote and output agents and rewrote the quote skill to run them in order. The PDF layout moved from the skill into the output agent unchanged.
- Quoted enquiry 01 with the three agents: Classic Buffet for 40 guests (S$912.00), dessert add-on for 40 (S$180.00), S$40 delivery, 9% GST. No surcharge (18 days' notice) and no large-order discount.

- Ran the intake agent on enquiries 01, 02, 06, 08 and 10 and wrote only their handoff/enquiry-<id>.json files. Fields needing clarification: 01 dietary; 02 buffet_requests (no menu named); 06 guests (customer gave a range, 40 to 50); 08 event_date, event_time, dietary, add_on_requests (dessert guests and type); 10 dietary.
- Built scripts/calc_quote.py and its tests, and updated .claude/agents/quote.md to use it. A trial run with enquiry 03's figures gave S$1,153.58, the same as before.
- Quoted enquiry 09: Classic Buffet and dessert add-on for 45, S$40 delivery, 9% GST. This was the first run of the quote agent with calc_quote.py.
- Built scripts/render_quote.py and its tests, and updated .claude/agents/output.md to use it (tools now Read, Bash). A trial PDF for enquiry 09, made outside the project, looked the same as outbox/quote-09.pdf.
- Built scripts/validate.py and the handoff hook, and tried the hook on good and bad copies of handoff files. The 55 existing tests passed.
- Built the hook that keeps intake out of reference/. Run by hand on sample requests, it blocked intake and allowed the quote agent and the main session. A live intake run was then refused reference/policies.md and could still read its schema.
- Built the intake grader and tried it on made-up sample files. It was later run on the eval cases by evals/run_evals.py.
- Created the checker agent and updated the quote skill to run it between quote and output. It writes handoff/review-<id>.json, and a flag stops the run with a summary for staff and no PDF.

## Decisions and why
- The handoff files follow the schemas in schemas/, checked by scripts/validate.py.
- The hook also runs after terminal commands that name a handoff/ file, because calc_quote.py writes the quote files that way.
- progress.md is updated after every piece of work without asking, even when a request limits which other files may change. You asked for this.
- The delivery area check stays with the quote agent, because it is written only in reference/policies.md and calculate_quote receives only the price list.
- The quote agent chooses the menu and passes it to the script with --buffet and --add-on when the customer's wording does not match the price list.
- A buffet below its minimum is charged at the minimum, including when an event is split across two buffets.
- The enquiry date is the date in the email, 11 Jan 2027, not today's date. The skill says to use the message date, and the event is only 3 days after it.
- Exactly 3 days' notice is quoted with the 15% surcharge. The policy says fewer than 3 days is a phone call, and 3 to 6 days is a surcharge.
- The surcharge applies to the buffet and drinks only, not delivery. The policy says discounts and surcharges are worked out before delivery and GST.
- Classic Buffet was chosen because the customer asked for it by name.
- Enquiry 01 was first quoted with dietary needs missing, because you told me to carry on.
- render_quote.py refuses, with no PDF, a quote that would not fit on one page or has text too wide for its box, instead of cutting it off.
- The 14 days, 50% deposit and 3 days in the PDF notes are now read from reference/policies.md.

- The intake agent now treats a missing dietary value as "No dietary requirements" and no longer asks about it. This is a deliberate exception to the class rule that missing values are null, agreed with you. Enquiry 01's draft reply (outbox/reply-01.txt) asks only about dietary, so it is no longer needed.
- The reference/ block applies only to the intake agent, recognised by its name. Other agents and the main session need reference/.
- The intake grader follows evals/README.md strictly: a flag on anything other than event_date, guests or address fails the case.
- The checker flags a request the policies do not allow (such as enquiry 09's 50% off) even when the quote rightly refused it, so staff can tell the customer first. You chose this.

## Broken or unchecked
- The intake agent overwrote the existing handoff/enquiry-01.json without reading it first. I compared the new file with quote-01.json and the inbox email: customer, dates, 40 guests, address, items and dietary all match. The old file is lost, but nothing differs.
- Intake filled add-on guest counts of 40 (01 dessert, 02 drinks) from "for everyone".
- handoff/enquiry-10.json is no longer in the folder, so intake needs to run again for 10.
- For 02, intake read the date stamp 11/01/27 as 11 Jan 2027 and left event_time "around noon" unflagged. The files pass the schema check, which does not catch either point.
- Nobody has checked how quote-03.pdf or quote-01.pdf looked. Only the numbers were checked.
- Enquiry 09's email asked for 50% off, saying a manager had agreed it. It was not applied, as the policies do not allow it. The customer still needs to be told.
- No test covers the delivery area check.
- The output agent has not been run since it was changed to use the script.
- .claude/skills/quote/SKILL.md still says the PDF layout is fixed inside the output agent; it is now in scripts/render_quote.py.
- The policy on splitting an event could also be read as not allowing a buffet under its minimum. Please confirm which is meant.
- Enquiry 01 gave no dietary needs, and the customer has not been asked. The email time (9:12 AM) had no time zone, so intake assumed Singapore time.
- Enquiry 01 is Daniel Koh, Brightwave Logistics, "team lunch", all taken from the email. Earlier notes here gave a different customer and occasion by mistake, and have been removed.
- The email gave no dietary needs, so the quote only says all menus are halal.
- The email is dated Jan 2027 but today's date on this computer is 2026-12-15. The price list takes effect on 2027-01-01. Please confirm the enquiry dates are meant to be in 2027.
- The git commit author was set automatically from the computer's username and hostname, so the name and email on it may not be correct.

- The hook has not been seen to fire in a live Claude Code session, only when run by hand. Start a new session before relying on it.
- A script that writes to handoff/ without the file name appearing in the command is not checked.
- validate.py has no tests yet (tests/test_validate.py).
- The intake agent also flags things such as an unnamed menu (buffet_requests) or event_time. The grader will fail those, so this is why four eval cases failed.
- Intake eval run on 2026-12-16: 6 of 10 passed, about US$0.35 in all. 02, 04, 07 and 10 failed only for extra questions (dietary, event_time, occasion, add_on_requests); their names, dates, guest numbers and addresses passed. The intake agent has not been changed since.
- handoff/quote-07.json is a deliberately wrong test file: it charges 22 guests for the Premium Buffet, not the 30 minimum (S$830.14 instead of S$1,116.16). Replace it by quoting 07 properly; do not make a PDF from it.
- The checker's one run, on that test file, flagged the minimum and gave S$1,116.16. It also flagged that handoff/enquiry-07.json is missing, so it did not check the quote against an enquiry file.
- handoff/review-<id>.json has no schema, so the handoff hook does not check it.

## Next
- Send the replies for 02, 06 and 08 yourself, then re-run /quote for each once the customer answers.
- Quote enquiries 04, 05, 07 and 10, one at a time, with the quote skill: /quote 04, and so on.
- For each one, check anything missing or unclear with the customer details before quoting, and apply the policy checks (notice, delivery address).
- We will know this is finished when outbox/ holds quote-04.pdf, 05, 07, 09 and 10, and quotes for 06 and 08 once answered, or, for any enquiry the policies say we cannot quote, a written note of why it was not quoted. Each total should also have been reported in chat with the working shown.

## What must not change
- Never edit anything in inbox/, or in reference/ now that it is converted.
- Never edit .course/ or its class rules.
- Prices, rates, fees and limits come only from reference/price-list.json, never from memory or code.
- Every quote carries the line "Provisional quote, confirmed by our team within one business day."
- Do not commit handoff/, outbox/ or evals/results/.
- The quote layout stays the same every time.
