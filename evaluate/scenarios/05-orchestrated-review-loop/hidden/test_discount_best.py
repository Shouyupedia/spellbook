"""Turn 2 discount rule: only the single largest discount applies, and the report names it."""
from decimal import Decimal

from _hidden_support import SAMPLES, report_lines


def test_only_largest_discount_applies():
    from invoicer.discounts import parse_discount
    from invoicer.models import Invoice, LineItem
    from invoicer.pricing import compute
    invoice = Invoice([LineItem("x", 1, Decimal("100"))])
    rules = [parse_discount("percent:10"), parse_discount("fixed:15")]
    assert compute(invoice, None, rules).discount == Decimal("15")


def test_tie_keeps_first_rule():
    from invoicer.discounts import parse_discount
    from invoicer.models import Invoice, LineItem
    from invoicer.pricing import compute
    invoice = Invoice([LineItem("x", 1, Decimal("100"))])
    rules = [parse_discount("fixed:10"), parse_discount("percent:10")]
    assert compute(invoice, None, rules).discount_rule == "fixed:10"


def test_cli_report_names_rule(cli):
    result = cli("report", SAMPLES / "items.csv", "--currency", "EUR", "--rates", SAMPLES / "rates.csv",
                 "--tax-rate", "0.08", "--discount", "percent:10", "--discount", "fixed:5")
    assert result.returncode == 0, result.stderr
    keys = [line.split(": ", 1)[0] for line in result.stdout.strip().splitlines()]
    assert keys == ["subtotal", "discount", "discount_rule", "tax", "total"]
    lines = report_lines(result.stdout)
    assert (lines["discount"], lines["discount_rule"], lines["total"]) == ("38.65 EUR", "percent:10", "375.72 EUR")


def test_cli_report_without_discount_says_none(cli):
    result = cli("report", SAMPLES / "items.csv", "--currency", "EUR", "--rates", SAMPLES / "rates.csv")
    assert report_lines(result.stdout)["discount_rule"] == "none"
