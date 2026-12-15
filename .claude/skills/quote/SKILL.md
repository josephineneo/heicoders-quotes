---
name: quote
description: Make a provisional PDF quote for one customer enquiry, always in the same layout. Use when asked to quote an enquiry by id, such as "quote enquiry 03".
---

# Quote an enquiry

Input: an enquiry id, for example 03. Output: outbox/quote-<id>.pdf

## Steps

1. Read inbox/enquiry-<id>.txt. If it does not exist, say so and stop.
   Never change anything in inbox/.
2. Read reference/price-list.json and reference/policies.md. Use nothing
   else for prices or rules. Never type a price, rate, fee or limit from
   memory; the template below reads them from the price list.
3. Pull out the customer name, occasion, event date, guest count, dietary
   needs, delivery address, and any add-ons asked for. The chat's message
   date is the enquiry date (day/month/year, Singapore time).
4. Check the policies before pricing:
   - Fewer than 3 days' notice: do not quote. Say the team must call.
   - Address outside mainland Singapore (Sentosa, Jurong Island, offshore
     islands): do not quote. Say the team must follow up.
   - Anything missing or unclear (guest count, date, address): list it
     and ask me before quoting.
5. Choose the buffet(s) from the price list. All menus are halal. Classic
   and Premium already include two vegetarian dishes; use the Vegetarian
   Buffet only for a fully vegetarian group. If the choice is a judgement
   call, pick the simplest and say what the alternative would cost.
6. Fill in the DETAILS block of the template below and nothing else. Do
   not change the layout, wording, fonts or calculations. Save it as a
   temporary script outside the project (for example the scratchpad) and
   run it from the project folder with:
   uv run --project .course python <script>
7. Tell me the total, show the working line by line (the script prints
   the amounts), and list any assumptions or choices I should confirm.

## Template (same layout every time)

Page: A4, Helvetica, one page. Order of sections: business name and
contact line, title "Quotation - Enquiry <id>", quote date, customer and
event details, items table, total before GST, GST, total, notes, and the
provisional line. Money is shown as S$1,234.50.

```python
import json, os
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from fpdf import FPDF

# ---- DETAILS: the only part to change for each enquiry ----
ENQUIRY_ID = "00"                     # e.g. "03"
CUSTOMER = ""                         # name from the enquiry
OCCASION = ""                         # e.g. "Office lunch"
EVENT_DATE = date(2000, 1, 1)         # event date
EVENT_TIME = ""                       # e.g. "around 12:00 noon"; "" if not given
ENQUIRY_DATE = date(2000, 1, 1)       # date the enquiry was received
GUESTS = 0                            # total guests
DIETARY = ""                          # e.g. "about half vegetarian; all halal"
ADDRESS = ""                          # delivery address
BUFFETS = [("classic", 0)]            # (buffet id from price list, guests)
ADD_ONS = []                          # (add-on id from price list, guests)
# ------------------------------------------------------------

ROOT = os.getcwd()
with open(f"{ROOT}/reference/price-list.json") as f:
    pl = json.load(f, parse_float=Decimal)

def r2(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def money(x):
    return f"S${r2(x):,.2f}"

notice = (EVENT_DATE - ENQUIRY_DATE).days
rows, base = [], Decimal(0)
for bid, n in BUFFETS:
    b = next(x for x in pl["buffets"] if x["id"] == bid)
    charged = max(n, b["min_guests"])
    amt = r2(charged * b["price_per_guest"])
    rows.append((f"{b['name']} ({b['description']})", f"{charged} x {money(b['price_per_guest'])}", amt))
    base += amt
for aid, n in ADD_ONS:
    a = next(x for x in pl["add_ons"] if x["id"] == aid)
    amt = r2(n * a["price_per_guest"])
    rows.append((f"{a['name']} ({a['description']})", f"{n} x {money(a['price_per_guest'])}", amt))
    base += amt

sur, disc = pl["short_notice_surcharge"], pl["large_order_discount"]
surcharge = r2(base * sur["rate_percent"] / 100) if sur["min_notice_days"] <= notice <= sur["max_notice_days"] else Decimal(0)
discount = r2(base * disc["rate_percent"] / 100) if GUESTS >= disc["min_guests"] else Decimal(0)
delivery = r2(pl["delivery"]["flat_fee"])
rows.append((pl["delivery"]["name"] + " (set-up included)", "1 address", delivery))
if surcharge:
    rows.append((f"Short-notice surcharge ({sur['rate_percent']}%)", "", surcharge))
if discount:
    rows.append((f"Large-order discount ({disc['rate_percent']}%)", "", -discount))
pre_gst = base + surcharge - discount + delivery
gst = r2(pre_gst * pl["gst"]["rate_percent"] / 100)
total = pre_gst + gst

pdf = FPDF(format="A4")
pdf.add_page()
pdf.set_auto_page_break(False)
pdf.set_font("Helvetica", "B", 18)
pdf.cell(0, 10, pl["business"], new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", "", 10)
pdf.cell(0, 5, f"{pl['notes']['email']}  |  {pl['notes']['phone']}", new_x="LMARGIN", new_y="NEXT")
pdf.ln(4)
pdf.set_font("Helvetica", "B", 14)
pdf.cell(0, 8, f"Quotation - Enquiry {ENQUIRY_ID}", new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", "", 10)
pdf.cell(0, 5, f"Quote date: {ENQUIRY_DATE.isoformat()}", new_x="LMARGIN", new_y="NEXT")
pdf.ln(3)
when = f"{EVENT_DATE.strftime('%A')} {EVENT_DATE.isoformat()}" + (f", {EVENT_TIME}" if EVENT_TIME else "")
for label, val in [("Customer", CUSTOMER), ("Occasion", OCCASION), ("Event date", when),
                   ("Guests", f"{GUESTS} ({DIETARY})" if DIETARY else str(GUESTS)),
                   ("Delivery to", ADDRESS)]:
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(32, 6, label)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, val, new_x="LMARGIN", new_y="NEXT")
pdf.ln(5)

pdf.set_font("Helvetica", "B", 10)
pdf.set_fill_color(230, 230, 230)
pdf.cell(100, 7, "Item", border=1, fill=True)
pdf.cell(40, 7, "Quantity x price", border=1, fill=True)
pdf.cell(0, 7, "Amount", border=1, fill=True, align="R", new_x="LMARGIN", new_y="NEXT")
pdf.set_font("Helvetica", "", 9)
for name, qty, amt in rows:
    pdf.cell(100, 7, name[:62], border=1)
    pdf.cell(40, 7, qty, border=1)
    pdf.cell(0, 7, money(amt) if amt >= 0 else "-" + money(-amt), border=1, align="R", new_x="LMARGIN", new_y="NEXT")

def line(label, amt, bold=False):
    pdf.set_font("Helvetica", "B" if bold else "", 10)
    pdf.cell(140, 7, label, align="R")
    pdf.cell(0, 7, money(amt), align="R", new_x="LMARGIN", new_y="NEXT")
line("Total before GST", pre_gst)
line(f"GST ({pl['gst']['rate_percent']}%)", gst)
line("Total (including GST)", total, bold=True)

pdf.ln(6)
pdf.set_font("Helvetica", "", 9)
pdf.multi_cell(0, 5, "Notes: All our menus are halal-certified. The Classic and Premium Buffets include "
    "two vegetarian dishes. A confirmed quotation is valid for 14 days. Your order is confirmed when we "
    "receive a 50% deposit; the balance is due 3 days before the event.")
pdf.ln(4)
pdf.set_font("Helvetica", "B", 10)
pdf.multi_cell(0, 6, "Provisional quote, confirmed by our team within one business day.")

out = f"{ROOT}/outbox/quote-{ENQUIRY_ID}.pdf"
pdf.output(out)
for name, qty, amt in rows:
    print(f"{name}: {qty} = {money(amt)}")
print(f"Before GST {money(pre_gst)}; GST {money(gst)}; TOTAL {money(total)}")
print(out)
```
