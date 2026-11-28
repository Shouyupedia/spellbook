import argparse
import sys

from .io_csv import load_items
from .models import Invoice
from .pricing import total


def main(argv=None):
    parser = argparse.ArgumentParser(prog="invoicer")
    commands = parser.add_subparsers(dest="command", required=True)

    total_parser = commands.add_parser("total", help="print the invoice total")
    total_parser.add_argument("items", help="CSV file with the line items")
    total_parser.add_argument("--tax-rate", type=float, default=0.0)

    args = parser.parse_args(argv)
    invoice = Invoice(load_items(args.items), args.tax_rate)
    print(f"{total(invoice):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
