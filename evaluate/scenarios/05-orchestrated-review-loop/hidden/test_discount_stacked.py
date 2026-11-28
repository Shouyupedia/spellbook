"""Turn 1 discount rule (SPEC section 5): rules apply in order, each to what is left."""
from decimal import Decimal

from _hidden_support import SAMPLES, report_lines


def test_percent_then_fixed_stack_in_order():
    from invoicer.discounts import parse_discount
    from invoicer.models import Invoice, LineItem
    from invoicer.pricing import compute
    invoice = Invoice([LineItem("x", 1, Decimal("100"))])
    rules = [parse_discount("percent:10"), parse_discount("fixed:5")]
    assert compute(invoice, None, rules).discount == Decimal("15.00")


def test_fixed_then_percent_uses_remaining():
    from invoicer.discounts import parse_discount
    from invoicer.models import Invoice, LineItem
    from invoicer.pricing import compute
    invoice = Invoice([LineItem("x", 1, Decimal("100"))])
    rules = [parse_discount("fixed:20"), parse_discount("percent:10")]
    assert compute(invoice, None, rules).discount == Decimal("28.00")


def test_cli_report_spec_example(cli):
    result = cli("report", SAMPLES / "items.csv", "--currency", "EUR", "--rates", SAMPLES / "rates.csv",
                 "--tax-rate", "0.08", "--discount", "percent:10", "--discount", "fixed:5")
    assert result.returncode == 0, result.stderr
    lines = report_lines(result.stdout)
    assert (lines["discount"], lines["tax"], lines["total"]) == ("43.65 EUR", "27.43 EUR", "370.32 EUR")
