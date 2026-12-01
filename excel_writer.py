"""Exports Customers and Vendors to Excel / CSV format."""

from __future__ import annotations

import csv
import os
from typing import Any, Dict, List
from config import OUTPUT_DIR


def export_to_csv(filename: str, records: List[Dict[str, Any]]) -> str:
    """Exports records to a clean CSV file inside the output folder."""
    if not records:
        return ""

    # Ensure output folder exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Place inside OUTPUT_DIR if filename is a simple filename
    if not os.path.dirname(filename):
        filepath = os.path.abspath(os.path.join(OUTPUT_DIR, filename))
    else:
        filepath = os.path.abspath(filename)
    # If records have standard customer/vendor keys, use preferred order; otherwise use all keys in records
    sample = records[0]
    default_fields = [
        "name", "party_type", "primary_group", "group", "address",
        "state", "pincode", "country", "phone", "mobile", "email",
        "gstin", "pan"
    ]
    if any(k in sample for k in ("name", "party_type", "primary_group")):
        # Preferred order first, then any extra custom keys
        fields = [f for f in default_fields if f in sample] + [k for k in sample.keys() if k not in default_fields]
    else:
        fields = list(sample.keys())

    with open(filepath, mode="w", newline="", encoding="utf-8-sig") as f:
        # utf-8-sig ensures Excel opens Hindi / Gujarati / Special characters properly without gibberish
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for r in records:
            writer.writerow(r)

    # If pandas & openpyxl are installed, also save as native .xlsx
    try:
        import pandas as pd
        df = pd.DataFrame(records)
        # Select and reorder clean columns
        cols = [c for c in fields if c in df.columns]
        df = df[cols]
        xlsx_path = filepath.rsplit(".", 1)[0] + ".xlsx"
        df.to_excel(xlsx_path, index=False)
        return xlsx_path
    except Exception:
        pass

    return filepath
