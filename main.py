import os
import math
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit
import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")
SCHEMA = """CREATE TABLE IF NOT EXISTS sales_data (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 receipt_number TEXT,
 sale_date TEXT,
 transaction_time TEXT,
 sale_amount REAL,
 tax_amount REAL,
 discount_amount REAL,
 round_off REAL,
 net_sale REAL,
 payment_mode TEXT,
 order_type TEXT,
 transaction_status TEXT
);"""
FIELDS = {
    "receipt_number": ("receipt_number", "receipt_no", "transaction_id"),
    "sale_date": ("receipt_date", "sale_date"),
    "transaction_time": ("transaction_time", "receipt_time"),
    "sale_amount": ("invoice_amount", "sale_amount"),
    "tax_amount": ("tax_amount",),
    "discount_amount": ("discount_amount",),
    "round_off": ("round_off", "roundoff"),
    "net_sale": ("net_sale", "final_sale_amount"),
    "payment_mode": ("payment_mode",),
    "order_type": ("order_type",),
    "transaction_status": ("transaction_status", "sale_type"),
}
NUMERIC = {"sale_amount", "tax_amount", "discount_amount", "round_off", "net_sale"}

def fetch_sales():
    url = os.getenv("API_URL", "")
    params = {key: os.getenv(var) for key, var in {
        "app_key": "APP_KEY", "app_secret": "APP_SECRET",
        "access_token": "ACCESS_TOKEN", "restID": "REST_ID",
        "from_date": "FROM_DATE", "to_date": "TO_DATE"
    }.items()}
    if not url or not all(params.values()):
        raise ValueError("Missing API configuration in .env.")
    if urlsplit(url).scheme != "https" and os.getenv("ALLOW_INSECURE_HTTP", "").lower() != "true":
        raise ValueError("Confirm HTTPS with the recruiter before sending credentials. See README.")
    retry = Retry(total=3, backoff_factor=1,
                  status_forcelist=[429, 500, 502, 503, 504],
                  allowed_methods=["GET"])
    with requests.Session() as session:
        session.mount("https://", HTTPAdapter(max_retries=retry))
        session.mount("http://", HTTPAdapter(max_retries=retry))
        response = session.get(url, params=params, timeout=30, allow_redirects=False)
        if 300 <= response.status_code < 400:
            raise ValueError("Unexpected redirect. Confirm the endpoint.")
        response.raise_for_status()
        return response.json()

def normalize(key):
    key = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(key))
    return re.sub(r"[^a-z0-9]+", "_", key.lower()).strip("_")

def extract_records(payload):
    # Support common JSON wrappers without assuming the live response shape.
    if isinstance(payload, list):
        if all(isinstance(row, dict) for row in payload):
            return payload
    if isinstance(payload, dict):
        keys = {normalize(k): v for k, v in payload.items()}
        if any(str(keys.get(k, "")).lower() in {"false", "error", "failed", "failure"}
               for k in ("success", "status")):
            raise ValueError("API reported failure.")
        if any(k in keys for k in FIELDS["receipt_number"]):
            return [payload]
        for key in ("data", "sales_data", "sales", "orders", "records", "result", "response"):
            if key in keys:
                return extract_records(keys[key])
    raise ValueError("Unrecognized JSON structure. Inspect field names and update mapping.")

def map_record(record):
    normalized = {normalize(k): v for k, v in record.items()}
    row = []
    for field, aliases in FIELDS.items():
        value = next((normalized[k] for k in aliases if k in normalized), None)
        if value is not None and value != "":
            if field in NUMERIC:
                value = float(str(value).replace(",", ""))
                if not math.isfinite(value):
                    raise ValueError("Invalid numeric field")
            else:
                value = str(value)
        else:
            value = None
        row.append(value)
    for required in ("receipt_number", "sale_date", "sale_amount"):
        if row[list(FIELDS).index(required)] is None:
            raise ValueError("Missing required field: " + required)
    return tuple(row)

def store_sales(rows, db_path=None):
    columns = ", ".join(FIELDS)
    placeholders = ", ".join("?" for _ in FIELDS)
    connection = sqlite3.connect(db_path or BASE / "sales_data.db")
    try:
        with connection:
            connection.execute(SCHEMA)
            # Replace the previous snapshot only after successful fetching and mapping.
            connection.execute("DELETE FROM sales_data")
            connection.executemany(
                f"INSERT INTO sales_data ({columns}) VALUES ({placeholders})", rows)
        return connection.execute("SELECT COUNT(*) FROM sales_data").fetchone()[0]
    finally:
        connection.close()

def main():
    try:
        records = extract_records(fetch_sales())
        rows = [map_record(record) for record in records]
        print(f"Successfully stored {store_sales(rows)} sales records.")
        return 0
    except requests.RequestException as exc:
        # Avoid printing URLs that may contain credentials.
        print("API request failed:", type(exc).__name__)
    except sqlite3.Error as exc:
        print("Database error:", type(exc).__name__)
    except ValueError as exc:
        print("Configuration or data error:", str(exc) if type(exc) is ValueError and str(exc).startswith(("Missing", "Confirm", "Unexpected", "API reported", "Unrecognized")) else "Invalid response or field value.")
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
