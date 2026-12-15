# Progress

## Current state
- The price list and policies are converted: reference/price-list.json and reference/policies.md.
- The quote skill exists at .claude/skills/quote/SKILL.md and is committed.
- Enquiry 03 has been quoted: outbox/quote-03.pdf, total S$1,153.58 including GST.
- Local main and GitHub main matched at the last check.
- Three agents now exist in .claude/agents/: intake (Read, Write), quote (Read, Write, Bash), output (Read, Write, Bash). The quote skill now runs them in that order. They have now run once, end to end, on enquiry 01.
- Enquiry 01 has been quoted: outbox/quote-01.pdf, total S$1,233.88 including GST.
- The intake agent has also written handoff/enquiry-01.json (again), 02, 06, 08 and 10. None of 02, 06, 08 or 10 has been quoted yet.

## Done
- Converted the price list and policies, and added a Sources section to CLAUDE.md.
- Wrote the quote skill and committed it ("Add quote skill").
- Quoted enquiry 03: Classic Buffet for 35 guests, drinks for 35, 15% short-notice surcharge, S$40 delivery, 9% GST.
- outbox/ is not committed, as the class rules require, so the PDF exists only on this computer.

- Created the intake, quote and output agents and rewrote the quote skill to run them in order. The PDF layout moved from the skill into the output agent unchanged.
- Quoted enquiry 01 with the three agents: Classic Buffet for 40 guests (S$912.00), dessert add-on for 40 (S$180.00), S$40 delivery, 9% GST. No surcharge (18 days' notice) and no large-order discount.

- Ran the intake agent on enquiries 01, 02, 06, 08 and 10 and wrote only their handoff/enquiry-<id>.json files. Fields needing clarification: 01 dietary; 02 buffet_requests (no menu named); 06 guests (customer gave a range, 40 to 50); 08 event_date, event_time, dietary, add_on_requests (dessert guests and type); 10 dietary.

## Decisions and why
- The handoff JSON field names are my own, because schemas/ and scripts/validate.py do not exist yet. Nothing checks those files yet.
- The enquiry date is the date in the email, 11 Jan 2027, not today's date. The skill says to use the message date, and the event is only 3 days after it.
- Exactly 3 days' notice is quoted with the 15% surcharge. The policy says fewer than 3 days is a phone call, and 3 to 6 days is a surcharge.
- The surcharge applies to the buffet and drinks only, not delivery. The policy says discounts and surcharges are worked out before delivery and GST.
- Classic Buffet was chosen because the customer asked for it by name.
- Enquiry 01 was quoted even though dietary needs were missing, because you told me to carry on. The dietary item is still listed in needs_clarification in handoff/quote-01.json.

## Broken or unchecked
- The intake agent overwrote the existing handoff/enquiry-01.json without reading it first. I compared the new file with quote-01.json and the inbox email: customer, dates, 40 guests, address, items and dietary all match. The old file is lost, but nothing differs.
- Intake filled add-on guest counts of 40 (01 dessert, 02 drinks) from "for everyone".
- Enquiry 10 now lists its three blank per-item guest counts in needs_clarification.
- For 02, intake read the date stamp 11/01/27 as 11 Jan 2027 and left event_time "around noon" unflagged. No validator was run on any of the five files.
- I have not opened quote-03.pdf or quote-01.pdf to check how they look. I only checked the numbers the scripts printed.
- Enquiry 01 gave no dietary needs, and the customer has not been asked. The email time (9:12 AM) had no time zone, so intake assumed Singapore time.
- Enquiry 01 is Daniel Koh, Brightwave Logistics, "team lunch", all taken from the email. Earlier notes here gave a different customer and occasion by mistake, and have been removed.
- The email gave no dietary needs, so the quote only says all menus are halal.
- The email is dated Jan 2027 but today's date on this computer is 2026-12-15. The price list takes effect on 2027-01-01. Please confirm the enquiry dates are meant to be in 2027.
- The git commit author was set automatically from the computer's username and hostname, so the name and email on it may not be correct.

## Next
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
