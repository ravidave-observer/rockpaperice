# Tally Prime to MongoDB Connector

A clean, standalone Python tool to extract **Customers** (`Sundry Debtors`) and **Vendors** (`Sundry Creditors`) from **Tally Prime** with full contact details (**Address, Phone, Mobile, State, Pincode, GSTIN, PAN**) and save them directly into **MongoDB**.

---

## 📁 Folder Structure

```text
tally-mongo-connector/
│
├── config.py           # Configuration (Tally IP/Port, MongoDB URI, DB name)
├── tally_client.py     # Tally HTTP XML client (builds TDL XML, queries Tally, parses response)
├── mongo_writer.py     # MongoDB upsert logic (prevents duplicates, adds timestamps)
├── main.py             # CLI runner with progress display
├── requirements.txt    # Minimal dependencies (requests, pymongo, python-dotenv)
├── run.bat             # One-click Windows runner
└── README.md           # Documentation
```

---

## ⚙️ Prerequisites

1. **Tally Prime**:
   - Ensure Tally Prime is running.
   - Enable XML Server:
     - In Tally Prime, press **F1: Help** &rarr; **Settings** &rarr; **Connectivity**.
     - Set **TallyPrime acts as**: `Both` (or `Server`).
     - Set **Port**: `9000`.
   - Keep your company opened in Tally.

2. **MongoDB**:
   - Ensure MongoDB is running locally on port `27017` (or set `MONGO_URI` in `config.py`).

3. **Python**:
   - Python 3.8+ installed.

---

## 🚀 How to Run

### Method 1: One-Click (Windows)
Double-click `run.bat`. It will automatically install the requirements and run the sync!

### Method 2: Command Line
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the sync
python main.py
```

---

## 💡 How Python Talks to Tally

Tally Prime runs an internal HTTP XML server on port 9000.

1. **Protocol**: HTTP POST to `http://localhost:9000/`.
2. **Encoding**: Tally requires `Content-Type: text/xml;charset=utf-16` and payload encoded in `utf-16-le`.
3. **Query Language**: TDL (Tally Definition Language) wrapped inside an XML `<ENVELOPE>`.
4. **Data Returned**: Tally returns a clean UTF-16 XML document with `<ROW>` tags containing the requested fields:
   - `NAME`
   - `PARENT` (Subgroup)
   - `ADDRESS`
   - `STATE`
   - `PINCODE`
   - `COUNTRY`
   - `PHONE`
   - `MOBILE`
   - `EMAIL`
   - `GSTIN`
   - `PAN`

---

## 📊 Extracted Data in MongoDB

The data is saved into two separate collections in `tally_db`:

### `customers` Collection Sample:
```json
{
  "_id": "67469a9b...",
  "name": "ABC INFOTECH PVT LTD",
  "party_type": "Customer",
  "primary_group": "Sundry Debtors",
  "group": "Sundry Debtors",
  "address": "402 Titanium City Center, 100 Feet Anand Nagar Rd",
  "state": "Gujarat",
  "pincode": "380015",
  "country": "India",
  "phone": "079-40001234",
  "mobile": "9825012345",
  "email": "accounts@abcinfotech.com",
  "gstin": "24AABCA1234A1Z5",
  "pan": "AABCA1234A",
  "created_at": "2026-11-27T07:38:00Z",
  "updated_at": "2026-11-27T07:38:00Z"
}
```

### `vendors` Collection Sample:
```json
{
  "_id": "67469a9c...",
  "name": "XYZ SPARES & LOGISTICS",
  "party_type": "Vendor",
  "primary_group": "Sundry Creditors",
  "group": "Sundry Creditors",
  "address": "Plot No 14, GIDC Industrial Estate",
  "state": "Gujarat",
  "pincode": "360002",
  "country": "India",
  "phone": "0281-223344",
  "mobile": "9909012345",
  "email": "sales@xyzspares.com",
  "gstin": "24AAACX5678B1Z2",
  "pan": "AAACX5678B",
  "created_at": "2026-11-27T07:38:00Z",
  "updated_at": "2026-11-27T07:38:00Z"
}
```
