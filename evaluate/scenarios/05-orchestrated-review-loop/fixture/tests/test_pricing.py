from invoicer.models import Invoice, LineItem
from invoicer.pricing import subtotal, tax, total


def make_invoice():
    return Invoice(
        [LineItem("widget", 2, 5.0), LineItem("gadget", 1, 10.0)],
        tax_rate=0.08,
    )


def test_subtotal_sums_line_totals():
    assert subtotal(make_invoice()) == 20.0


def test_tax_applies_rate_to_subtotal():
    assert tax(make_invoice()) == 1.6


def test_total_adds_tax():
    assert total(make_invoice()) == 21.6
