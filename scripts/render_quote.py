"""Make the one-page PDF for a quote file and add it to the run log."""

import argparse
import csv
import json
import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from fpdf import FPDF

from calc_quote import money_label

REFERENCE = Path(__file__).resolve().parents[1] / "reference"
BOTTOM_EDGE_MM = 10
RUN_FIELDS = ("time", "enquiry_id", "customer", "total", "status", "pdf_file")
PROVISIONAL = "Provisional quote, confirmed by our team within one business day."


def money(value):
    amount = Decimal(value)
    return ("-" if amount < 0 else "") + money_label(abs(amount))


def policy_number(pattern, policies):
    """Return the number that the policies give for one of the terms."""
    match = re.search(pattern, policies)
    if not match:
        raise ValueError("A term printed in the quote notes could not be found in policies.md.")
    return match.group(1)


def notes_text(policies):
    valid = policy_number(r"valid for (\d+) days", policies)
    deposit = policy_number(r"(\d+)% deposit", policies)
    balance = policy_number(r"balance is due (\d+) days", policies)
    return (
        "Notes: All our menus are halal-certified. The Classic and Premium Buffets include "
        f"two vegetarian dishes. A confirmed quotation is valid for {valid} days. Your order "
        f"is confirmed when we receive a {deposit}% deposit; the balance is due {balance} days "
        "before the event.")


def cell(pdf, width, height, text, **options):
    """Draw one box of text, refusing text that would not fit inside it."""
    room = width or pdf.w - pdf.r_margin - pdf.get_x()
    if pdf.get_string_width(text) + 2 * pdf.c_margin > room:
        raise ValueError(f'"{text}" is too long to fit on the quote.')
    pdf.cell(width, height, text, **options)


def build_pdf(quote):
    """Lay the quote out on one A4 page. No amount is worked out here."""
    if quote["status"] != "quoted":
        raise ValueError(f'No PDF is made for a quote with status "{quote["status"]}".')
    price_list = json.loads((REFERENCE / "price-list.json").read_text(), parse_float=Decimal)
    notes = notes_text((REFERENCE / "policies.md").read_text())
    next_line = {"new_x": "LMARGIN", "new_y": "NEXT"}

    pdf = FPDF(format="A4")
    pdf.add_page()
    pdf.set_auto_page_break(False)
    pdf.set_font("Helvetica", "B", 18)
    cell(pdf, 0, 10, price_list["business"], **next_line)
    pdf.set_font("Helvetica", "", 10)
    cell(pdf, 0, 5, f"{price_list['notes']['email']}  |  {price_list['notes']['phone']}", **next_line)
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 14)
    cell(pdf, 0, 8, f"Quotation - Enquiry {quote['enquiry_id']}", **next_line)
    pdf.set_font("Helvetica", "", 10)
    enquiry_date = date.fromisoformat(quote["enquiry_date"])
    cell(pdf, 0, 5, f"Quote date: {enquiry_date.isoformat()}", **next_line)
    pdf.ln(3)

    event_date = date.fromisoformat(quote["event_date"])
    when = f"{event_date.strftime('%A')} {event_date.isoformat()}"
    if quote["event_time"]:
        when += f", {quote['event_time']}"
    guests = str(quote["guests"])
    if quote["dietary"]:
        guests += f" ({quote['dietary']})"
    for label, value in [("Customer", quote["customer"]), ("Occasion", quote["occasion"] or ""),
                         ("Event date", when), ("Guests", guests), ("Delivery to", quote["address"])]:
        pdf.set_font("Helvetica", "B", 10)
        cell(pdf, 32, 6, label)
        pdf.set_font("Helvetica", "", 10)
        cell(pdf, 0, 6, value, **next_line)
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 10)
    pdf.set_fill_color(230, 230, 230)
    cell(pdf, 100, 7, "Item", border=1, fill=True)
    cell(pdf, 40, 7, "Quantity x price", border=1, fill=True)
    cell(pdf, 0, 7, "Amount", border=1, fill=True, align="R", **next_line)
    pdf.set_font("Helvetica", "", 9)
    for line in quote["lines"]:
        cell(pdf, 100, 7, line["description"], border=1)
        cell(pdf, 40, 7, line["quantity_text"], border=1)
        cell(pdf, 0, 7, money(line["amount"]), border=1, align="R", **next_line)

    for label, amount, style in [
            ("Total before GST", quote["total_before_gst"], ""),
            (f"GST ({quote['gst_rate_percent']}%)", quote["gst"], ""),
            ("Total (including GST)", quote["total"], "B")]:
        pdf.set_font("Helvetica", style, 10)
        cell(pdf, 140, 7, label, align="R")
        cell(pdf, 0, 7, money(amount), align="R", **next_line)

    pdf.ln(6)
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(0, 5, notes)
    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 10)
    pdf.multi_cell(0, 6, PROVISIONAL)

    if pdf.get_y() > pdf.h - BOTTOM_EDGE_MM:
        raise ValueError("This quote has too many lines to fit on one page.")
    return pdf


def add_run(log_path, quote, pdf_path):
    """Add one row to the run log, starting the file if it is new."""
    is_new = not log_path.exists()
    with log_path.open("a", newline="") as log:
        writer = csv.DictWriter(log, fieldnames=RUN_FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow({
            "time": datetime.now(ZoneInfo("Asia/Singapore")).strftime("%Y-%m-%d %H:%M:%S"),
            "enquiry_id": quote["enquiry_id"],
            "customer": quote["customer"],
            "total": quote["total"],
            "status": quote["status"],
            "pdf_file": pdf_path.name,
        })


def render_quote(quote, output_path):
    """Write the PDF, log it in runs.csv beside it, and print the PDF's path."""
    pdf = build_pdf(quote)
    path = Path(output_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(path))
    add_run(path.parent / "runs.csv", quote, path)
    print(path)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quote_path")
    parser.add_argument("output_path")
    args = parser.parse_args()

    quote = json.loads(Path(args.quote_path).read_text(), parse_float=Decimal)
    try:
        render_quote(quote, args.output_path)
    except ValueError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
