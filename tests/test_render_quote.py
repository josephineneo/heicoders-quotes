"""Tests for scripts/render_quote.py. The quotes here are made up."""

import csv
import json
import re
import sys
import zlib
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from render_quote import PROVISIONAL, money, notes_text, render_quote  # noqa: E402

ROW_HEIGHT = 19.84  # one table row, in PDF points
BOLD, REGULAR = "F1", "F2"  # the names the PDF gives the two fonts

# Where the fixed parts of the page sit: text, x, y, font, size.
FIXED_PARTS = [
    ("Heicoders Catering", 31.18, 793.97, BOLD, 18),
    ("Quotation - Enquiry 01", 31.18, 744.15, BOLD, 14),
    ("Customer", 31.18, 702.83, BOLD, 10),
    ("Occasion", 31.18, 685.82, BOLD, 10),
    ("Event date", 31.18, 668.81, BOLD, 10),
    ("Guests", 31.18, 651.80, BOLD, 10),
    ("Delivery to", 31.18, 634.80, BOLD, 10),
    ("Item", 31.18, 602.20, BOLD, 10),
    ("Quantity x price", 314.65, 602.20, BOLD, 10),
    ("Amount", 526.33, 602.20, BOLD, 10),
]


def line(description, amount):
    return {"description": description, "quantity_text": "1 x S$1.00", "amount": amount}


def quote(**changes):
    data = {
        "enquiry_id": "01", "status": "quoted", "reason": None,
        "customer": "Test Customer", "occasion": "Lunch", "event_date": "2027-03-31",
        "event_time": "12pm", "enquiry_date": "2027-03-01", "guests": 40,
        "dietary": "No dietary requirements", "address": "1 Test Road",
        "lines": [line("Test Buffet", "1200.00"), line("Delivery", "34.50")],
        "total_before_gst": "1234.50", "gst_rate_percent": "10", "gst": "123.45",
        "total": "1357.95", "assumptions": [], "needs_clarification": [],
    }
    data.update(changes)
    return data


def read_pdf(path):
    """Return every piece of text on the page, in order, with its place and font."""
    data = Path(path).read_bytes()
    page = "".join(zlib.decompress(stream).decode("latin-1") for stream in
                   re.findall(rb"stream\r?\n(.*?)\r?\nendstream", data, re.DOTALL))
    pattern = r"/(F\d+) ([\d.]+) Tf|BT ([\d.]+) ([\d.]+) Td [^()]*?\(((?:\\.|[^\\)])*)\) Tj"
    items, font, size = [], None, None
    for match in re.finditer(pattern, page):
        if match.group(1):
            font, size = match.group(1), float(match.group(2))
        else:
            text = re.sub(r"\\(.)", r"\1", match.group(5))
            items.append((text, float(match.group(3)), float(match.group(4)), font, size))
    return items


def render(tmp_path, data, name="quote-01.pdf"):
    return read_pdf(render_quote(data, tmp_path / name))


def texts(items):
    return [item[0] for item in items]


def text_after(items, label):
    return texts(items)[texts(items).index(label) + 1]


def place(items, text):
    return next(item for item in items if item[0] == text)


# The total on the PDF is the total in the quote file

def total_matches(pdf_path, quote_path):
    in_file = json.loads(quote_path.read_text(), parse_float=Decimal)["total"]
    return text_after(read_pdf(pdf_path), "Total (including GST)") == money(in_file)


def render_from_file(tmp_path, data):
    quote_path = tmp_path / "quote-01.json"
    quote_path.write_text(json.dumps(data))
    loaded = json.loads(quote_path.read_text(), parse_float=Decimal)
    return render_quote(loaded, tmp_path / "quote-01.pdf"), quote_path


# The second total does not add up, to show that the PDF copies and never recalculates.
@pytest.mark.parametrize("total", ["1357.95", "999.99"])
def test_the_total_on_the_pdf_matches_the_total_in_the_quote_file(tmp_path, total):
    pdf_path, quote_path = render_from_file(tmp_path, quote(total=total))
    assert total_matches(pdf_path, quote_path)


def test_a_quote_file_whose_total_differs_from_the_pdf_is_caught(tmp_path):
    pdf_path, quote_path = render_from_file(tmp_path, quote())
    quote_path.write_text(json.dumps(quote(total="1357.96")))
    assert not total_matches(pdf_path, quote_path)


# Money format

def test_money_is_shown_with_a_dollar_sign_commas_and_two_decimals(tmp_path):
    assert "S$1,234.50" in texts(render(tmp_path, quote()))


def test_a_discount_has_its_minus_sign_before_the_dollar_sign(tmp_path):
    data = quote(lines=[line("Large-order discount", "-1200.00")])
    shown = texts(render(tmp_path, data))
    assert "-S$1,200.00" in shown
    assert "S$-1,200.00" not in shown


# The layout is the same every time

def layout_problems(items):
    """List the fixed parts that are not where, or how, they should be."""
    return [part[0] for part in FIXED_PARTS if part not in items]


def test_the_fixed_parts_of_the_page_are_in_their_usual_places(tmp_path):
    assert layout_problems(render(tmp_path, quote())) == []


def test_a_part_that_has_moved_is_reported(tmp_path):
    items = render(tmp_path, quote())
    moved = [(text, x + 1 if text == "Guests" else x, y, font, size)
             for text, x, y, font, size in items]
    assert layout_problems(moved) == ["Guests"]


def test_the_same_quote_always_gives_the_same_page(tmp_path):
    assert render(tmp_path, quote(), "a.pdf") == render(tmp_path, quote(), "b.pdf")


def test_a_changed_quote_does_not_give_the_same_page(tmp_path):
    other = quote(customer="Another Customer")
    assert render(tmp_path, quote(), "a.pdf") != render(tmp_path, other, "b.pdf")


def test_different_quotes_keep_the_same_layout(tmp_path):
    other = quote(
        customer="A Much Longer Customer Name Pte Ltd", occasion=None, event_time=None,
        dietary=None, guests=200, total="98765.40",
        lines=[line(f"Item {n}", "5.00") for n in range(5)])
    small, large = render(tmp_path, quote(), "a.pdf"), render(tmp_path, other, "b.pdf")
    assert layout_problems(large) == []
    # Below the table, everything moves down by the three extra rows and nothing else.
    for label in ["Total before GST", "GST (10%)", "Total (including GST)", PROVISIONAL]:
        _, x, y, font, size = place(small, label)
        _, other_x, other_y, other_font, other_size = place(large, label)
        assert (other_x, other_font, other_size) == (x, font, size)
        assert y - other_y == pytest.approx(3 * ROW_HEIGHT, abs=0.02)


def test_the_sections_come_in_the_set_order(tmp_path):
    shown = texts(render(tmp_path, quote()))
    order = ["Heicoders Catering", "Quotation - Enquiry 01", "Quote date: 2027-03-01",
             "Customer", "Delivery to", "Item", "Test Buffet", "Total before GST",
             "GST (10%)", "Total (including GST)", PROVISIONAL]
    positions = [shown.index(text) for text in order]
    assert positions == sorted(positions)


def test_the_page_is_a_single_a4_page(tmp_path):
    data = render_quote(quote(), tmp_path / "quote-01.pdf").read_bytes()
    assert len(re.findall(rb"/Type /Page\b", data)) == 1
    assert b"/MediaBox [0 0 595.28 841.89]" in data


def test_a_quote_with_too_many_lines_for_one_page_is_refused(tmp_path):
    data = quote(lines=[line(f"Item {n}", "5.00") for n in range(40)])
    with pytest.raises(ValueError, match="one page"):
        render_quote(data, tmp_path / "quote-01.pdf")
    assert list(tmp_path.iterdir()) == []


def test_an_address_that_fits_its_box_is_printed_in_full(tmp_path):
    address = "Level 12, 100 Long Test Avenue, Singapore 000000"
    assert address in texts(render(tmp_path, quote(address=address)))


@pytest.mark.parametrize("changes", [
    {"address": "Level 12, " * 20},
    {"lines": [line("A very long item name " * 6, "5.00")]},
])
def test_text_too_wide_for_its_box_is_refused(tmp_path, changes):
    with pytest.raises(ValueError, match="too long to fit"):
        render_quote(quote(**changes), tmp_path / "quote-01.pdf")
    assert list(tmp_path.iterdir()) == []


# Only finished quotes get a PDF

def test_a_quoted_quote_gets_a_pdf_and_its_path_is_printed(tmp_path, capsys):
    path = render_quote(quote(), tmp_path / "quote-01.pdf")
    assert path.is_file()
    assert capsys.readouterr().out.strip() == str(path)


@pytest.mark.parametrize("status", ["not_quoted", "needs_clarification"])
def test_a_quote_that_is_not_finished_gets_no_pdf_and_no_log_row(tmp_path, status):
    with pytest.raises(ValueError, match="No PDF"):
        render_quote(quote(status=status), tmp_path / "quote-01.pdf")
    assert list(tmp_path.iterdir()) == []


# Required wording

def test_the_pdf_is_marked_as_a_provisional_quote(tmp_path):
    assert ("Provisional quote, confirmed by our team within one business day."
            in texts(render(tmp_path, quote())))


def test_a_pdf_without_the_provisional_line_would_be_noticed(tmp_path):
    items = [item for item in render(tmp_path, quote()) if item[0] != PROVISIONAL]
    assert PROVISIONAL not in texts(items)


POLICIES = "Valid: valid for 7 days. We need a 20% deposit. The balance is due 2 days before."


def test_the_terms_in_the_notes_come_from_the_policies():
    notes = notes_text(POLICIES)
    assert "valid for 7 days" in notes
    assert "a 20% deposit" in notes
    assert "due 2 days before the event" in notes


def test_policies_without_a_deposit_term_are_refused():
    with pytest.raises(ValueError, match="policies.md"):
        notes_text(POLICIES.replace("deposit", "payment"))


# Run log

def runs(tmp_path):
    with (tmp_path / "runs.csv").open(newline="") as log:
        return list(csv.DictReader(log))


def test_each_pdf_adds_one_row_to_the_run_log(tmp_path):
    render_quote(quote(), tmp_path / "quote-01.pdf")
    render_quote(quote(enquiry_id="02", total="10.00"), tmp_path / "quote-02.pdf")
    rows = runs(tmp_path)
    assert [(r["enquiry_id"], r["total"], r["pdf_file"]) for r in rows] == [
        ("01", "1357.95", "quote-01.pdf"), ("02", "10.00", "quote-02.pdf")]
    assert rows[0]["customer"] == "Test Customer" and rows[0]["status"] == "quoted"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", rows[0]["time"])


def test_a_refused_quote_leaves_the_run_log_as_it_was(tmp_path):
    render_quote(quote(), tmp_path / "quote-01.pdf")
    with pytest.raises(ValueError):
        render_quote(quote(status="not_quoted"), tmp_path / "quote-02.pdf")
    assert len(runs(tmp_path)) == 1
