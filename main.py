"""Main Runner: Sync Tally Debtors (Customers) and Creditors (Vendors) to MongoDB."""

import sys
import time
from config import TALLY_URL, MONGO_URI, MONGO_DB_NAME, TALLY_COMPANY
from tally_client import get_active_companies, get_customers, get_vendors, TallyConnectionError
from mongo_writer import MongoWriter
from excel_writer import export_to_csv


def run_sync():
    print("=" * 60)
    print("       TALLY PRIME -> PYTHON -> MONGODB & EXCEL TOOL")
    print("=" * 60)

    # 1. Test Tally Connection & Discover Companies
    print(f"\n[1/3] Connecting to Tally Prime at: {TALLY_URL} ...")
    try:
        companies = get_active_companies()
        if not companies:
            print("[!] Connected to Tally, but no open company was detected.")
            print("    Please open your company in Tally Prime and retry.")
            return
        
        print(f"[✓] Tally Prime is ONLINE! Available Companies: {len(companies)}")
        for idx, comp in enumerate(companies, 1):
            print(f"    {idx}. {comp}")
    except TallyConnectionError as err:
        print(f"[ERROR] {err}")
        return

    company_to_sync = TALLY_COMPANY if TALLY_COMPANY else companies[0]
    print(f"\n[*] Selected Company for extraction: '{company_to_sync}'")

    # 2. Connect to MongoDB
    print(f"\n[2/3] Connecting to MongoDB at: {MONGO_URI} (DB: {MONGO_DB_NAME}) ...")
    try:
        writer = MongoWriter()
        writer.connect()
        print(f"[✓] MongoDB Connected successfully!")
    except Exception as err:
        print(f"[ERROR] {err}")
        return

    # 3. Fetch from Tally & Save to MongoDB
    print(f"\n[3/3] Fetching Master Data from Tally...")
    
    # --- Customers (Sundry Debtors) ---
    t0 = time.time()
    print("  -> Fetching Customers (Sundry Debtors: Address, Phone, GSTIN)...")
    customers = get_customers(company=company_to_sync)
    t_fetch_cust = time.time() - t0
    print(f"     Received {len(customers)} customers from Tally in {t_fetch_cust:.2f}s")
    
    stats_cust = writer.save_customers(customers)
    print(f"     [MongoDB] {stats_cust['total']} processed ({stats_cust['inserted']} new, {stats_cust['updated']} updated)")

    # --- Vendors (Sundry Creditors) ---
    t0 = time.time()
    print("  -> Fetching Vendors (Sundry Creditors: Address, Phone, GSTIN)...")
    vendors = get_vendors(company=company_to_sync)
    t_fetch_vend = time.time() - t0
    print(f"     Received {len(vendors)} vendors from Tally in {t_fetch_vend:.2f}s")

    stats_vend = writer.save_vendors(vendors)
    print(f"     [MongoDB] {stats_vend['total']} processed ({stats_vend['inserted']} new, {stats_vend['updated']} updated)")

    writer.close()

    # 4. Export to Excel / CSV
    print(f"\n[4/4] Exporting to Excel files...")
    cust_file = export_to_csv("customers.csv", customers)
    vend_file = export_to_csv("vendors.csv", vendors)
    print(f"  [✓] Saved Customers Excel: {cust_file}")
    print(f"  [✓] Saved Vendors Excel:   {vend_file}")

    # Summary
    print("\n" + "=" * 60)
    print("                      SYNC & EXCEL EXPORT COMPLETED")
    print("=" * 60)
    print(f"Total Customers in MongoDB: {len(customers)}")
    print(f"Total Vendors in MongoDB:   {len(vendors)}")
    print("Fields extracted: Name, Group, Address, State, Pincode, Country,")
    print("                  Phone, Mobile, Email, GSTIN, PAN")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    try:
        run_sync()
    except KeyboardInterrupt:
        print("\nSync aborted by user.")
        sys.exit(0)
