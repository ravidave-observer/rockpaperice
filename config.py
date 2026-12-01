import os

# Optional dotenv support (graceful fallback if not installed)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Tally Prime Configuration
TALLY_HOST = os.getenv("TALLY_HOST", "localhost")
TALLY_PORT = int(os.getenv("TALLY_PORT", "9000"))
TALLY_URL = f"http://{TALLY_HOST}:{TALLY_PORT}/"

# Target Company (leave blank to query currently active company in Tally)
TALLY_COMPANY = os.getenv("TALLY_COMPANY", "")

# MongoDB Configuration
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "tally_db")

# Collection Names
CUSTOMERS_COLLECTION = os.getenv("CUSTOMERS_COLLECTION", "customers")
VENDORS_COLLECTION = os.getenv("VENDORS_COLLECTION", "vendors")

# Output Directory for CSV / Excel files
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "output")

