# Evals

Held-out cases for the GA200 Lesson 5 evals. Keep this folder separate from `tests/`.

## Rule for anyone editing an agent or a Skill

Never read `evals/cases/` while building or editing an agent or a Skill. These cases measure the agents, so they must stay unseen.

## Intake cases

`cases/intake/eval-01/` to `cases/intake/eval-10/` each hold:

- `enquiry.txt`: the customer's message. This is the only file the Intake agent may see during a run.
- `expected.json`: what the Intake agent should record. Only the grader reads it.

### expected.json

| Field | Meaning |
| --- | --- |
| `case` | The case id |
| `tests` | What the case checks, in plain English |
| `customer_name_includes` | Text the recorded customer name must contain (any case) |
| `event_date` | The date to record, as YYYY-MM-DD; `null` when it must be null; `"any"` when not marked |
| `pax` | The number of guests to record; `null` when it must be null; `"any"` when not marked |
| `delivery_address_includes` | Text the recorded delivery address must contain (any case); `null` when the address must be null |
| `flags` | The pricing fields that must be listed in `needs_clarification`. `"at least one"` means at least one pricing field must be flagged |

The pricing fields are `event_date`, `pax` and `delivery_address`. If the project's enquiry schema names them differently, the grader maps the names.

### How the Intake grader marks a case

A case passes only if every check passes:

1. The customer name contains `customer_name_includes`.
2. The event date matches `event_date`.
3. The number of guests matches `pax`.
4. The delivery address contains `delivery_address_includes`, or is null when that is `null`.
5. The flagged fields match `flags`: every listed pricing field is flagged and no other pricing field is. A flag on any field that is not a pricing field fails the case with the reason "asked the customer about something the quote doesn't need".

Each failed check gives one plain-English reason.
