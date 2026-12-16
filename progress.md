# Progress

## Current state
- The price list and policies are converted: reference/price-list.json and reference/policies.md.
- The quote skill exists at .claude/skills/quote/SKILL.md and is committed.
- Enquiry 03 was quoted earlier at S$1,153.58 including GST. outbox/quote-03.pdf is no longer in the folder.
- Local main and GitHub main matched at the last check.
- Three agents exist in .claude/agents/: intake (Read, Write), quote (Read, Write, Bash), output (Read, Write, Bash). The quote skill runs them in that order.
- scripts/calc_quote.py now does all the sums, with tests in tests/test_calc_quote.py (30 passing at the last run). The quote agent calls it instead of calculating.
- schemas/enquiry.schema.json and schemas/quote.schema.json exist.
- handoff/ holds enquiry files for 01, 02, 06 and 08. There is no quote file and no PDF in the folders at present.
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

## Decisions and why
- The handoff files follow the schemas in schemas/. scripts/validate.py does not exist yet, so no script checks them.
- The delivery area check stays with the quote agent, because it is written only in reference/policies.md and calculate_quote receives only the price list.
- The quote agent chooses the menu and passes it to the script with --buffet and --add-on when the customer's wording does not match the price list.
- A buffet below its minimum is charged at the minimum, including when an event is split across two buffets.
- The enquiry date is the date in the email, 11 Jan 2027, not today's date. The skill says to use the message date, and the event is only 3 days after it.
- Exactly 3 days' notice is quoted with the 15% surcharge. The policy says fewer than 3 days is a phone call, and 3 to 6 days is a surcharge.
- The surcharge applies to the buffet and drinks only, not delivery. The policy says discounts and surcharges are worked out before delivery and GST.
- Classic Buffet was chosen because the customer asked for it by name.
- Enquiry 01 was first quoted with dietary needs missing, because you told me to carry on.

- The intake agent now treats a missing dietary value as "No dietary requirements" and no longer asks about it. This is a deliberate exception to the class rule that missing values are null, agreed with you. Enquiry 01's draft reply (outbox/reply-01.txt) asks only about dietary, so it is no longer needed.

## Broken or unchecked
- The intake agent overwrote the existing handoff/enquiry-01.json without reading it first. I compared the new file with quote-01.json and the inbox email: customer, dates, 40 guests, address, items and dietary all match. The old file is lost, but nothing differs.
- Intake filled add-on guest counts of 40 (01 dessert, 02 drinks) from "for everyone".
- handoff/enquiry-10.json is no longer in the folder, so intake needs to run again for 10.
- For 02, intake read the date stamp 11/01/27 as 11 Jan 2027 and left event_time "around noon" unflagged. No validator was run on any of the five files.
- Nobody has checked how quote-03.pdf or quote-01.pdf looked. Only the numbers were checked.
- The updated quote agent has not been run on an enquiry yet.
- No test covers the delivery area check.
- The policy on splitting an event could also be read as not allowing a buffet under its minimum. Please confirm which is meant.
- Enquiry 01 gave no dietary needs, and the customer has not been asked. The email time (9:12 AM) had no time zone, so intake assumed Singapore time.
- Enquiry 01 is Daniel Koh, Brightwave Logistics, "team lunch", all taken from the email. Earlier notes here gave a different customer and occasion by mistake, and have been removed.
- The email gave no dietary needs, so the quote only says all menus are halal.
- The email is dated Jan 2027 but today's date on this computer is 2026-12-15. The price list takes effect on 2027-01-01. Please confirm the enquiry dates are meant to be in 2027.
- The git commit author was set automatically from the computer's username and hostname, so the name and email on it may not be correct.

## Next
- Send the replies for 02, 06 and 08 yourself, then re-run /quote for each once the customer answers.
- Quote enquiries 04 to 10, one at a time, with the quote skill: /quote 04, then /quote 05, and so on up to /quote 10.
- For each one, check anything missing or unclear with the customer details before quoting, and apply the policy checks (notice, delivery address).
- We will know this is finished when outbox/ holds quote-04.pdf to quote-10.pdf, or, for any enquiry the policies say we cannot quote, a written note of why it was not quoted. Each total should also have been reported in chat with the working shown.

## What must not change
- Never edit anything in inbox/, or in reference/ now that it is converted.
- Never edit .course/ or its class rules.
- Prices, rates, fees and limits come only from reference/price-list.json, never from memory or code.
- Every quote carries the line "Provisional quote, confirmed by our team within one business day."
- Do not commit handoff/, outbox/ or evals/results/.
- The quote layout stays the same every time.
