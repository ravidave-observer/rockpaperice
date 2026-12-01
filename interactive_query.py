"""Interactive Tally Query Tool.

Allows you to request any data from Tally Prime by answering simple prompts in terminal.
"""

from tally_client import query_tally, get_active_companies, TallyConnectionError
from excel_writer import export_to_csv


PRESETS = {
    "1": {
        "title": "Customer / Vendor Ledgers with Balances",
        "collection": "Ledger",
        "fields": ["Name", "Parent", "OpeningBalance", "ClosingBalance", "PartyGSTIN", "PINCode", "LedStateName"],
        "filename": "ledgers_with_balances.csv"
    },
    "2": {
        "title": "Stock Items (Inventory, Quantity, Rate, Value)",
        "collection": "StockItem",
        "fields": ["Name", "Parent", "ClosingBalance", "ClosingRate", "ClosingValue", "BaseUnits"],
        "filename": "stock_items.csv"
    },
    "3": {
        "title": "Vouchers (Date, Type, Number, Party, Amount, Narration)",
        "collection": "Voucher",
        "fields": ["Date", "VoucherTypeName", "VoucherNumber", "PartyLedgerName", "Amount", "Narration"],
        "filename": "vouchers.csv"
    },
    "4": {
        "title": "Bank / Cash Accounts with Balances",
        "collection": "Ledger",
        "fields": ["Name", "Parent", "ClosingBalance"],
        "filter": '$$IsEqual:$_PrimaryGroup:"Bank Accounts"',
        "filename": "bank_accounts.csv"
    }
}


def interactive_menu():
    print("=" * 60)
    print("           TALLY PRIME ON-DEMAND DATA EXTRACTOR")
    print("=" * 60)

    try:
        comps = get_active_companies()
        if not comps:
            print("[!] No active company open in Tally Prime.")
            return
        company = comps[0]
        print(f"Connected to Company: '{company}'\n")
    except TallyConnectionError as err:
        print(f"[ERROR] {err}")
        return

    print("What data would you like to request from Tally?")
    print("  1. Ledgers (with Opening/Closing Balances, GSTIN, State)")
    print("  2. Stock Items (with Quantity, Rate, Total Value, Unit)")
    print("  3. Vouchers (with Date, Voucher Type, Party, Amount)")
    print("  4. Bank Accounts (with Current Balances)")
    print("  5. Custom Request (Choose any collection & fields manually)")
    print("=" * 60)

    choice = input("Enter choice (1-5): ").strip()

    if choice in PRESETS:
        p = PRESETS[choice]
        collection = p["collection"]
        fields = p["fields"]
        filter_rule = p.get("filter")
        filename = p["filename"]
    elif choice == "5":
        collection = input("Enter Tally Collection name (e.g. Ledger, StockItem, Voucher): ").strip()
        fields_input = input("Enter field names separated by commas (e.g. Name, Amount, Date): ").strip()
        fields = [f.strip() for f in fields_input.split(",") if f.strip()]
        filter_rule = input("Enter filter formula (or press Enter for none): ").strip() or None
        filename = f"{collection.lower()}_custom.csv"
    else:
        print("Invalid choice.")
        return

    print(f"\n[*] Requesting {len(fields)} fields from Tally collection '{collection}'...")
    data = query_tally(collection, fields, company=company, filter_formula=filter_rule)
    print(f"[✓] Received {len(data)} rows from Tally.")

    output_file = export_to_csv(filename, data)
    print(f"[✓] Successfully exported to: {output_file}")
    print("You can open this file in Excel now!\n")


if __name__ == "__main__":
    interactive_menu()
