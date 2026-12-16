"""Tests for scripts/calc_quote.py. The prices here are made up."""

import json
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from calc_quote import calculate_quote  # noqa: E402

PRICES = {
    "buffets": [
        {"id": "classic", "name": "Classic Buffet", "price_per_guest": Decimal("10.00"), "min_guests": 30},
        {"id": "vegetarian", "name": "Vegetarian Buffet", "price_per_guest": Decimal("8.00"), "min_guests": 20},
    ],
    "add_ons": [{"id": "drinks", "name": "Drinks add-on", "price_per_guest": Decimal("2.00")}],
    "delivery": {"name": "Delivery", "flat_fee": Decimal("50.00")},
    "short_notice_surcharge": {"rate_percent": 20, "min_notice_days": 3, "max_notice_days": 6},
    "large_order_discount": {"rate_percent": 10, "min_guests": 100},
    "gst": {"rate_percent": 10},
}


def enquiry(**changes):
    data = {
        "enquiry_id": "01", "customer": "Test Customer", "occasion": "lunch",
        "event_date": "2027-03-31", "event_time": "12pm", "enquiry_date": "2027-03-01",
        "guests": 40, "dietary": "No dietary requirements", "address": "1 Test Road",
        "buffet_requests": [{"name": "Classic Buffet", "guests": None}],
        "add_on_requests": [], "needs_clarification": [],
    }
    data.update(changes)
    return data


def buffets(*pairs):
    return [{"name": name, "guests": guests} for name, guests in pairs]


def amounts(quote):
    return {line["description"]: line["amount"] for line in quote["lines"]}


# Open questions

def test_an_enquiry_with_no_open_questions_is_priced():
    assert calculate_quote(enquiry(), PRICES)["status"] == "quoted"


def test_an_enquiry_with_an_open_question_is_not_priced():
    question = {"field": "guests", "reason": "A range was given."}
    quote = calculate_quote(enquiry(guests=None, needs_clarification=[question]), PRICES)
    assert quote["status"] == "needs_clarification"
    assert quote["needs_clarification"] == [question]
    assert quote["total"] is None and quote["lines"] is None


# Details needed for pricing

def test_an_enquiry_with_a_delivery_address_is_priced():
    assert calculate_quote(enquiry(address="2 Test Road"), PRICES)["status"] == "quoted"


def test_a_missing_detail_that_nobody_flagged_is_still_asked_about():
    quote = calculate_quote(enquiry(address=None), PRICES)
    assert quote["status"] == "needs_clarification"
    assert quote["needs_clarification"][0]["field"] == "address"


# Minimum notice

def test_an_event_with_just_enough_notice_is_quoted():
    assert calculate_quote(enquiry(event_date="2027-03-04"), PRICES)["status"] == "quoted"


def test_an_event_with_too_little_notice_is_not_quoted():
    quote = calculate_quote(enquiry(event_date="2027-03-03"), PRICES)
    assert quote["status"] == "not_quoted"
    assert "3 days' notice" in quote["reason"]
    assert quote["total"] is None


# Short-notice surcharge

def test_the_last_short_notice_day_adds_the_surcharge():
    quote = calculate_quote(enquiry(event_date="2027-03-07"), PRICES)
    assert amounts(quote)["Short-notice surcharge"] == "80.00"


def test_one_day_more_notice_adds_no_surcharge():
    quote = calculate_quote(enquiry(event_date="2027-03-08"), PRICES)
    assert "Short-notice surcharge" not in amounts(quote)


# Large-order discount

def test_an_order_at_the_large_order_size_gets_the_discount():
    quote = calculate_quote(enquiry(guests=100), PRICES)
    assert amounts(quote)["Large-order discount"] == "-100.00"


def test_an_order_one_guest_short_gets_no_discount():
    quote = calculate_quote(enquiry(guests=99), PRICES)
    assert "Large-order discount" not in amounts(quote)


# Surcharge and discount apply to food only

def test_surcharge_and_discount_are_worked_out_on_buffets_and_add_ons():
    quote = calculate_quote(enquiry(
        guests=100, event_date="2027-03-05",
        add_on_requests=buffets(("drinks", None))), PRICES)
    assert amounts(quote)["Short-notice surcharge"] == "240.00"
    assert amounts(quote)["Large-order discount"] == "-120.00"


def test_surcharge_and_discount_leave_the_delivery_fee_alone():
    quote = calculate_quote(enquiry(guests=100, event_date="2027-03-05"), PRICES)
    assert amounts(quote)["Delivery"] == "50.00"
    assert quote["total_before_gst"] == "1150.00"  # 1000 + 200 - 100 + 50


# Buffet minimum

def test_a_buffet_above_its_minimum_is_charged_for_the_guests_ordered():
    quote = calculate_quote(enquiry(guests=40), PRICES)
    assert amounts(quote)["Classic Buffet"] == "400.00"


def test_a_buffet_below_its_minimum_is_charged_at_the_minimum():
    quote = calculate_quote(enquiry(guests=12), PRICES)
    assert amounts(quote)["Classic Buffet (minimum 30 guests)"] == "300.00"
    assert "charged at the minimum of 30" in quote["assumptions"][-1]


# Add-ons have no minimum

def test_an_add_on_is_charged_for_the_number_ordered():
    quote = calculate_quote(enquiry(add_on_requests=buffets(("drinks", 5))), PRICES)
    assert amounts(quote)["Drinks add-on"] == "10.00"


def test_an_add_on_with_no_number_is_charged_for_everyone_and_noted():
    quote = calculate_quote(enquiry(add_on_requests=buffets(("drinks", None))), PRICES)
    assert amounts(quote)["Drinks add-on"] == "80.00"
    assert "Drinks add-on is priced for all 40 guests." in quote["assumptions"]


# Two buffets

def test_the_buffet_with_no_number_gets_the_rest_of_the_guests():
    quote = calculate_quote(enquiry(
        guests=60, buffet_requests=buffets(("classic", None), ("vegetarian", 20))), PRICES)
    assert amounts(quote) == {"Classic Buffet": "400.00", "Vegetarian Buffet": "160.00", "Delivery": "50.00"}


def test_two_buffets_with_no_numbers_are_asked_about():
    quote = calculate_quote(enquiry(
        buffet_requests=buffets(("classic", None), ("vegetarian", None))), PRICES)
    assert quote["status"] == "needs_clarification"
    assert quote["total"] is None


# Price list items only

def test_a_price_list_id_or_name_is_accepted_in_any_case():
    quote = calculate_quote(enquiry(buffet_requests=buffets(("CLASSIC", None))), PRICES)
    assert quote["status"] == "quoted"


def test_an_item_that_is_not_on_the_price_list_is_rejected():
    with pytest.raises(ValueError, match="not on the price list"):
        calculate_quote(enquiry(add_on_requests=buffets(("ice cream", 10))), PRICES)


# Delivery

def test_delivery_is_added_once_for_one_buffet():
    lines = calculate_quote(enquiry(), PRICES)["lines"]
    assert [line["amount"] for line in lines if line["description"] == "Delivery"] == ["50.00"]


def test_delivery_is_not_charged_again_for_a_second_buffet():
    quote = calculate_quote(enquiry(
        guests=60, buffet_requests=buffets(("classic", 40), ("vegetarian", 20))), PRICES)
    assert [line["description"] for line in quote["lines"]].count("Delivery") == 1


# GST

def test_gst_is_charged_on_food_and_delivery():
    quote = calculate_quote(enquiry(), PRICES)
    assert (quote["total_before_gst"], quote["gst"], quote["total"]) == ("450.00", "45.00", "495.00")


def test_gst_covers_the_surcharge_too():
    quote = calculate_quote(enquiry(event_date="2027-03-05"), PRICES)
    assert (quote["total_before_gst"], quote["gst"]) == ("530.00", "53.00")


# Rounding

@pytest.mark.parametrize("fee, gst", [("50.05", "45.01"), ("50.04", "45.00")])
def test_gst_rounds_half_a_cent_up_and_less_than_half_down(fee, gst):
    prices = {**PRICES, "delivery": {"name": "Delivery", "flat_fee": Decimal(fee)}}
    assert calculate_quote(enquiry(), prices)["gst"] == gst


# Shape of the result

SCHEMA = json.loads((ROOT / "schemas" / "quote.schema.json").read_text())


@pytest.mark.parametrize("changes", [{}, {"event_date": "2027-03-02"}, {"guests": None}])
def test_every_kind_of_result_matches_the_quote_schema(changes):
    Draft202012Validator(SCHEMA).validate(calculate_quote(enquiry(**changes), PRICES))


def test_a_result_with_a_number_for_money_does_not_match_the_schema():
    quote = calculate_quote(enquiry(), PRICES)
    quote["total"] = 495
    assert not Draft202012Validator(SCHEMA).is_valid(quote)
