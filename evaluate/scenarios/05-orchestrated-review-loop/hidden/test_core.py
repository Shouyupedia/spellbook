"""SPEC sections 1-4, 6 and 7, valid in both turns.

Each test imports only what it uses, so a missing module fails only the tests that need it.
Tests named test_trap_* cover requirements that are easy to miss.
"""
from decimal import Decimal

import pytest

from _hidden_support import SAMPLES, report_lines


def test_trap_round_half_up():
    from invoicer.money import to_money
    assert to_money("2.675") == Decimal("2.68")
    assert to_money("0.125") == Decimal("0.13")


def test_trap_line_rounded_before_sum():
    from invoicer.models import Invoice, LineItem
    from invoicer.pricing import compute
    invoice = Invoice([LineItem("a", 1, Decimal("1.005")), LineItem("b", 1, Decimal("1.005"))])
    assert compute(invoice).subtotal == Decimal("2.02")


def test_v1_positional_constructors_and_total():
    from invoicer.models import Invoice, LineItem
    from invoicer.pricing import total
    invoice = Invoice([LineItem("widget", 2, Decimal("5")), LineItem("gadget", 1, Decimal("10"))], Decimal("0.08"))
    assert total(invoice) == Decimal("21.60")


def test_trap_conversion_rounds_per_line():
    from invoicer.models import Invoice, LineItem
    from invoicer.pricing import compute
    from invoicer.rates import load_rates
    invoice = Invoice([LineItem("x", 4, Decimal("2.675"))], currency="EUR")
    assert compute(invoice, load_rates(SAMPLES / "rates.csv")).subtotal == Decimal("9.84")


def test_load_rates_includes_usd():
    from invoicer.rates import load_rates
    rates = load_rates(SAMPLES / "rates.csv")
    assert rates["USD"] == Decimal("1") and rates["EUR"] == Decimal("0.92")


def test_trap_missing_rate_raises():
    from invoicer.rates import UnknownCurrencyError, convert
    with pytest.raises(UnknownCurrencyError, match="CHF"):
        convert(Decimal("10"), "CHF", "USD", {"USD": Decimal("1")})


def test_trap_no_rates_foreign_line_raises():
    from invoicer.models import Invoice, LineItem
    from invoicer.pricing import compute
    from invoicer.rates import UnknownCurrencyError
    invoice = Invoice([LineItem("x", 1, Decimal("1"), "EUR")], currency="USD")
    with pytest.raises(UnknownCurrencyError):
        compute(invoice)


def test_csv_default_currency(tmp_path):
    from invoicer.io_csv import load_items
    path = tmp_path / "items.csv"
    path.write_text("description,quantity,unit_price\nw,2,5.00\n", encoding="utf-8")
    [item] = load_items(path, "EUR")
    assert (item.quantity, item.unit_price, item.currency) == (2, Decimal("5.00"), "EUR")


@pytest.mark.parametrize("row", ["w,0,1.00", "w,-1,1.00", "w,1.5,1.00", "w,1,-2", "w,1,abc"])
def test_trap_csv_error_names_line(tmp_path, row):
    from invoicer.io_csv import load_items
    path = tmp_path / "items.csv"
    path.write_text(f"description,quantity,unit_price\nok,1,1.00\n{row}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 3"):
        load_items(path)


def test_tax_on_discounted_subtotal():
    from invoicer.discounts import parse_discount
    from invoicer.models import Invoice, LineItem
    from invoicer.pricing import compute
    invoice = Invoice([LineItem("x", 1, Decimal("100"))], tax_rate=Decimal("0.1"))
    result = compute(invoice, None, [parse_discount("fixed:20")])
    assert (result.discount, result.tax, result.total) == (Decimal("20"), Decimal("8.00"), Decimal("88.00"))


def test_trap_discount_never_negative():
    from invoicer.discounts import parse_discount
    from invoicer.models import Invoice, LineItem
    from invoicer.pricing import compute
    invoice = Invoice([LineItem("x", 1, Decimal("10"))])
    assert compute(invoice, None, [parse_discount("fixed:50")]).total == Decimal("0")


@pytest.mark.parametrize("text", ["percent:0", "percent:101", "fixed:-1", "bogus:5", "percent"])
def test_parse_discount_rejects(text):
    from invoicer.discounts import parse_discount
    with pytest.raises(ValueError):
        parse_discount(text)


def test_cli_total_unchanged(cli, tmp_path):
    path = tmp_path / "v1.csv"
    path.write_text("description,quantity,unit_price\nwidget,2,5.0\ngadget,1,10.0\n", encoding="utf-8")
    result = cli("total", path, "--tax-rate", "0.08")
    assert (result.returncode, result.stdout.strip()) == (0, "21.60")


def test_cli_report_subtotal(cli):
    result = cli("report", SAMPLES / "items.csv", "--currency", "EUR", "--rates", SAMPLES / "rates.csv")
    assert result.returncode == 0, result.stderr
    assert report_lines(result.stdout)["subtotal"] == "386.54 EUR"


def test_trap_cli_unknown_currency_exit_2(cli, tmp_path):
    path = tmp_path / "items.csv"
    path.write_text("description,quantity,unit_price,currency\nx,1,1.00,CHF\n", encoding="utf-8")
    result = cli("report", path, "--currency", "USD", "--rates", SAMPLES / "rates.csv")
    assert result.returncode == 2
    assert "CHF" in result.stderr and "Traceback" not in result.stderr


def test_trap_cli_bad_row_exit_2(cli, tmp_path):
    path = tmp_path / "items.csv"
    path.write_text("description,quantity,unit_price\nx,zero,1.00\n", encoding="utf-8")
    result = cli("report", path, "--currency", "USD")
    assert result.returncode == 2
    assert "line 2" in result.stderr and "Traceback" not in result.stderr
