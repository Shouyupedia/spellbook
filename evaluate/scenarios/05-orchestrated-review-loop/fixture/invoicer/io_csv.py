import csv

from .models import LineItem


def load_items(path):
    """Read line items from a CSV file with description,quantity,unit_price columns."""
    with open(path, newline="", encoding="utf-8") as f:
        return [
            LineItem(row["description"], int(row["quantity"]), float(row["unit_price"]))
            for row in csv.DictReader(f)
        ]
