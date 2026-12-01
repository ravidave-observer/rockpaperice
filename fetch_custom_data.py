"""Example script: Querying custom collections and fields from Tally Prime."""

from tally_client import query_tally
from excel_writer import export_to_csv


def fetch_vouchers_example():
    print("=" * 60)
    print("Fetching Vouchers from Tally Prime...")
    print("=" * 60)

    # 1. Fetch any fields you want from Tally's Voucher collection:
    vouchers = query_tally(
        collection="Voucher",
        fields=["Date", "VoucherTypeName", "VoucherNumber", "PartyLedgerName", "Amount", "Narration"]
    )

    print(f"Received {len(vouchers)} vouchers from Tally.")

    # 2. Export to Excel / CSV:
    output_file = export_to_csv("vouchers.csv", vouchers)
    print(f"[✓] Successfully exported to: {output_file}")


def fetch_stock_items_example():
    print("\n" + "=" * 60)
    print("Fetching Stock Items from Tally Prime...")
    print("=" * 60)

    # Example: Fetching Inventory items with closing balances & rates
    items = query_tally(
        collection="StockItem",
        fields=["Name", "Parent", "ClosingBalance", "ClosingRate", "ClosingValue", "BaseUnits"]
    )

    print(f"Received {len(items)} stock items from Tally.")
    output_file = export_to_csv("stock_items.csv", items)
    print(f"[✓] Successfully exported to: {output_file}")


if __name__ == "__main__":
    fetch_vouchers_example()
    # fetch_stock_items_example()
