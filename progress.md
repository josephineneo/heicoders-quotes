# Progress

## Current state
- The price list and policies are converted: reference/price-list.json and reference/policies.md.
- The quote skill exists at .claude/skills/quote/SKILL.md and is committed.
- Enquiry 03 has been quoted: outbox/quote-03.pdf, total S$1,153.58 including GST.
- Local main and GitHub main matched at the last check.
- Three agents now exist in .claude/agents/: intake (Read, Write), quote (Read, Write, Bash), output (Read, Write, Bash). The quote skill now runs them in that order. They are new and have not been run yet.

## Done
- Converted the price list and policies, and added a Sources section to CLAUDE.md.
- Wrote the quote skill and committed it ("Add quote skill").
- Quoted enquiry 03: Classic Buffet for 35 guests, drinks for 35, 15% short-notice surcharge, S$40 delivery, 9% GST.
- outbox/ is not committed, as the class rules require, so the PDF exists only on this computer.

- Created the intake, quote and output agents and rewrote the quote skill to run them in order. The PDF layout moved from the skill into the output agent unchanged.

## Decisions and why
- The handoff JSON field names are my own, because schemas/ and scripts/validate.py do not exist yet. Nothing checks those files yet.
- The enquiry date is the date in the email, 11 Jan 2027, not today's date. The skill says to use the message date, and the event is only 3 days after it.
- Exactly 3 days' notice is quoted with the 15% surcharge. The policy says fewer than 3 days is a phone call, and 3 to 6 days is a surcharge.
- The surcharge applies to the buffet and drinks only, not delivery. The policy says discounts and surcharges are worked out before delivery and GST.
- Classic Buffet was chosen because the customer asked for it by name.

## Broken or unchecked
- I have not opened quote-03.pdf to check how it looks. I only checked the numbers the script printed.
- The customer name "Marcus Lim, Kestrel Partners" and the occasion "Client workshop lunch" were my wording from the email. The occasion is not stated in the email.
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
