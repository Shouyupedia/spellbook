from .models import Invoice, LineItem


def line_total(item: LineItem) -> float:
    return round(item.quantity * item.unit_price, 2)


def subtotal(invoice: Invoice) -> float:
    return round(sum(line_total(item) for item in invoice.items), 2)


def tax(invoice: Invoice) -> float:
    return round(subtotal(invoice) * invoice.tax_rate, 2)


def total(invoice: Invoice) -> float:
    return round(subtotal(invoice) + tax(invoice), 2)
