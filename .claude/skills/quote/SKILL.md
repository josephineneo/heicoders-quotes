---
name: quote
description: Make a provisional PDF quote for one customer enquiry, always in the same layout. Use when asked to quote an enquiry by id, such as "quote enquiry 03".
---

# Quote an enquiry

Input: an enquiry id, for example 03. Output: outbox/quote-<id>.pdf

The work is done by three agents, run one after another. Each reads the
file the one before it wrote.

## Steps

1. Check inbox/enquiry-<id>.txt exists. If it does not, say so and stop.
   Never change anything in inbox/.
2. Run the intake agent for this id. It writes handoff/enquiry-<id>.json.
   If it lists anything in needs_clarification, show me the list and ask
   me before going on.
3. Run the quote agent for this id. It reads that file and reference/
   and writes handoff/quote-<id>.json. If the status is "not_quoted"
   (too little notice, or an address outside mainland Singapore) or
   "needs_clarification", tell me the reason and stop. Do not make a PDF.
4. Run the output agent for this id. It reads handoff/quote-<id>.json
   and writes outbox/quote-<id>.pdf. The layout is fixed inside that
   agent; do not change it.
5. Tell me the total, show the working line by line from the quote
   agent's reply, give the PDF path, and list any assumptions or choices
   I should confirm.
