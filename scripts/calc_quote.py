"""Work out the amounts for one quote from an enquiry and the price list."""

import argparse
import json
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

COPIED_FIELDS = (
    "enquiry_id", "customer", "occasion", "event_date", "event_time",
    "enquiry_date", "guests", "dietary", "address",
)
# Details that must be known before anything can be priced.
NEEDED_FIELDS = ("event_date", "enquiry_date", "guests", "address", "buffet_requests")


def to_cents(value):
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def money_label(value):
    return f"S${to_cents(value):,.2f}"


def percent_of(amount, rate_percent):
    return to_cents(amount * Decimal(rate_percent) / 100)


def find_item(name, items):
    """Return the price list item with this name or id."""
    wanted = name.strip().lower()
    for item in items:
        if wanted in (item["id"].lower(), item["name"].lower()):
            return item
    raise ValueError(f'"{name}" is not on the price list.')


def make_line(description, quantity_text, amount):
    return {"description": description, "quantity_text": quantity_text,
            "amount": str(to_cents(amount))}


def buffet_guest_counts(requests, total_guests, assumptions):
    """Fill in the one buffet that has no guest number: it gets everyone left."""
    counts = [request["guests"] for request in requests]
    blanks = [i for i, count in enumerate(counts) if count is None]
    if not blanks:
        return counts
    rest = total_guests - sum(count for count in counts if count is not None)
    if len(blanks) > 1 or rest < 1:
        return None
    counts[blanks[0]] = rest
    if len(requests) > 1:
        assumptions.append(f"{requests[blanks[0]]['name']} is priced for the other {rest} guests.")
    return counts


def calculate_quote(enquiry, price_list):
    """Return the quote as a dict in the shape of quote.schema.json."""
    quote = {field: enquiry[field] for field in COPIED_FIELDS}
    quote.update({
        "status": "needs_clarification", "reason": None, "lines": None,
        "total_before_gst": None, "gst_rate_percent": None, "gst": None,
        "total": None, "assumptions": [],
        "needs_clarification": list(enquiry["needs_clarification"]),
    })
    questions = quote["needs_clarification"]
    assumptions = quote["assumptions"]

    if not questions:
        for field in NEEDED_FIELDS:
            if not enquiry[field]:
                questions.append({"field": field, "reason": "This detail is missing."})
    if questions:
        quote["reason"] = "Some details need to be confirmed with the customer."
        return quote

    surcharge = price_list["short_notice_surcharge"]
    notice = (date.fromisoformat(enquiry["event_date"])
              - date.fromisoformat(enquiry["enquiry_date"])).days
    if notice < surcharge["min_notice_days"]:
        quote["status"] = "not_quoted"
        quote["reason"] = (
            f"The event is {notice} days after the enquiry. We need at least "
            f"{surcharge['min_notice_days']} days' notice to quote, so our team "
            "will call to check what we can do.")
        return quote

    guests = enquiry["guests"]
    requests = enquiry["buffet_requests"]
    counts = buffet_guest_counts(requests, guests, assumptions)
    if counts is None:
        questions.append({"field": "buffet_requests",
                          "reason": "How many guests should each buffet serve?"})
        quote["reason"] = "Some details need to be confirmed with the customer."
        return quote

    lines = []
    food = Decimal("0")  # buffet and add-on charges

    for request, count in zip(requests, counts):
        buffet = find_item(request["name"], price_list["buffets"])
        charged = max(count, buffet["min_guests"])
        description = buffet["name"]
        if charged > count:
            description += f" (minimum {charged} guests)"
            assumptions.append(
                f"{buffet['name']} was ordered for {count} guests and is charged "
                f"at the minimum of {charged}.")
        amount = to_cents(charged * buffet["price_per_guest"])
        food += amount
        lines.append(make_line(
            description, f"{charged} x {money_label(buffet['price_per_guest'])}", amount))

    for request in enquiry["add_on_requests"]:
        add_on = find_item(request["name"], price_list["add_ons"])
        count = request["guests"]
        if count is None:
            count = guests
            assumptions.append(f"{add_on['name']} is priced for all {guests} guests.")
        amount = to_cents(count * add_on["price_per_guest"])
        food += amount
        lines.append(make_line(
            add_on["name"], f"{count} x {money_label(add_on['price_per_guest'])}", amount))

    total_before_gst = food

    if notice <= surcharge["max_notice_days"]:
        amount = percent_of(food, surcharge["rate_percent"])
        total_before_gst += amount
        lines.append(make_line(
            "Short-notice surcharge",
            f"{surcharge['rate_percent']}% of {money_label(food)}", amount))

    discount = price_list["large_order_discount"]
    if guests >= discount["min_guests"]:
        amount = percent_of(food, discount["rate_percent"])
        total_before_gst -= amount
        lines.append(make_line(
            "Large-order discount",
            f"{discount['rate_percent']}% of {money_label(food)}", -amount))

    delivery = price_list["delivery"]
    total_before_gst += delivery["flat_fee"]
    lines.append(make_line(
        delivery["name"], f"1 x {money_label(delivery['flat_fee'])}", delivery["flat_fee"]))

    gst_rate = price_list["gst"]["rate_percent"]
    gst = percent_of(total_before_gst, gst_rate)
    quote.update({
        "status": "quoted",
        "lines": lines,
        "total_before_gst": str(to_cents(total_before_gst)),
        "gst_rate_percent": str(gst_rate),
        "gst": str(gst),
        "total": str(to_cents(total_before_gst + gst)),
    })
    return quote


def parse_choice(text):
    """Turn "classic=35" or "classic" into a request."""
    name, _, count = text.partition("=")
    return {"name": name, "guests": int(count) if count else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("enquiry_path")
    parser.add_argument("price_list_path")
    parser.add_argument("output_path")
    parser.add_argument("--buffet", action="append", default=[], metavar="ID[=GUESTS]")
    parser.add_argument("--add-on", action="append", default=[], metavar="ID[=GUESTS]")
    parser.add_argument("--assumption", action="append", default=[])
    args = parser.parse_args()

    enquiry = json.loads(Path(args.enquiry_path).read_text(), parse_float=Decimal)
    price_list = json.loads(Path(args.price_list_path).read_text(), parse_float=Decimal)
    # Choices on the command line replace both of the customer's lists.
    if args.buffet or args.add_on:
        enquiry["buffet_requests"] = [parse_choice(c) for c in args.buffet]
        enquiry["add_on_requests"] = [parse_choice(c) for c in args.add_on]

    try:
        quote = calculate_quote(enquiry, price_list)
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    quote["assumptions"] += args.assumption

    output = Path(args.output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(quote, indent=2) + "\n"
    output.write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
