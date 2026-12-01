"""MongoDB Writer.

Connects to MongoDB and saves customer / vendor records with upsert semantics.
"""

from __future__ import annotations

import datetime
from typing import Any, Dict, List
from pymongo import MongoClient, ASCENDING
from pymongo.errors import ConnectionFailure

from config import MONGO_URI, MONGO_DB_NAME, CUSTOMERS_COLLECTION, VENDORS_COLLECTION


class MongoWriter:
    def __init__(self, uri: str = MONGO_URI, db_name: str = MONGO_DB_NAME):
        self.uri = uri
        self.db_name = db_name
        self.client = None
        self.db = None

    def connect(self):
        """Connects to MongoDB and verifies connection with a ping."""
        try:
            self.client = MongoClient(self.uri, serverSelectionTimeoutMS=4000)
            self.client.admin.command("ping")
            self.db = self.client[self.db_name]
            self._ensure_indexes()
        except ConnectionFailure as err:
            raise RuntimeError(f"Could not connect to MongoDB at {self.uri}. Make sure mongod is running.") from err

    def _ensure_indexes(self):
        """Creates unique indexes on party name for fast lookup and deduplication."""
        self.db[CUSTOMERS_COLLECTION].create_index([("name", ASCENDING)], unique=True)
        self.db[CUSTOMERS_COLLECTION].create_index([("gstin", ASCENDING)])
        self.db[VENDORS_COLLECTION].create_index([("name", ASCENDING)], unique=True)
        self.db[VENDORS_COLLECTION].create_index([("gstin", ASCENDING)])

    def save_records(self, collection_name: str, records: List[Dict[str, Any]]) -> Dict[str, int]:
        """Upserts records into the specified collection.
        
        If a record with the same 'name' already exists, it is updated.
        Otherwise, a new document is inserted.
        """
        if not records:
            return {"inserted": 0, "updated": 0, "total": 0}

        col = self.db[collection_name]
        inserted = 0
        updated = 0
        now = datetime.datetime.now(datetime.timezone.utc)

        for rec in records:
            doc = dict(rec)
            doc["updated_at"] = now

            result = col.update_one(
                {"name": doc["name"]},
                {"$set": doc, "$setOnInsert": {"created_at": now}},
                upsert=True,
            )
            if result.upserted_id:
                inserted += 1
            elif result.modified_count > 0:
                updated += 1

        return {
            "inserted": inserted,
            "updated": updated,
            "total": len(records),
        }

    def save_customers(self, customers: List[Dict[str, Any]]) -> Dict[str, int]:
        return self.save_records(CUSTOMERS_COLLECTION, customers)

    def save_vendors(self, vendors: List[Dict[str, Any]]) -> Dict[str, int]:
        return self.save_records(VENDORS_COLLECTION, vendors)

    def close(self):
        if self.client:
            self.client.close()
