# Sales Data Machine Test

## Project Overview

This project fetches sales data from the Petpooja API, processes the JSON response, and stores the records in a local SQLite database using Python.

The application successfully fetched and stored **1,287 sales records**.

## Technologies Used

- Python
- REST API
- SQLite
- Requests
- Python-dotenv
- Unittest

## Features

- Fetches real-time API responses for the specified sales date range.
- Processes and maps JSON data into database columns.
- Stores sales records in SQLite.
- Prevents duplicate accumulation when rerunning the script.
- Uses environment variables for secure credential management.
- Implements automatic retries for temporary API failures.
- Handles API and database errors.
- Includes automated unit tests.

## Project Structure

- `main.py` – Main Python application.
- `sales_data.db` – SQLite database.
- `requirements.txt` – Required Python libraries.
- `.env.example` – Environment variable configuration template.
- `.gitignore` – Excludes confidential and unnecessary files.
- `test_main.py` – Automated unit tests.
- `TEST_RESULTS.txt` – Offline test results.
- `README.md` – Project documentation.

## Windows Setup

Open the project folder in Visual Studio Code and execute the following commands in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## API Configuration

Create a `.env` file using `.env.example` as a template and configure the required API credentials.

The application uses the following HTTPS endpoint:

```text
https://api.petpooja.com/V1/orders/get_sales_data/
```

Required environment variables:

- API_URL
- APP_KEY
- APP_SECRET
- ACCESS_TOKEN
- REST_ID
- FROM_DATE
- TO_DATE
- ALLOW_INSECURE_HTTP

API credentials are stored separately from the source code and must not be committed to GitHub.

## Running the Application

Execute:

```powershell
.\.venv\Scripts\python.exe main.py
```

Successful execution result:

```text
Successfully stored 1287 sales records.
```

## SQLite Database

Database name: `sales_data.db`

Table name: `sales_data`

| Column | Data Type |
|---|---|
| id | INTEGER PRIMARY KEY AUTOINCREMENT |
| receipt_number | TEXT |
| sale_date | TEXT |
| transaction_time | TEXT |
| sale_amount | REAL |
| tax_amount | REAL |
| discount_amount | REAL |
| round_off | REAL |
| net_sale | REAL |
| payment_mode | TEXT |
| order_type | TEXT |
| transaction_status | TEXT |

The database contains 1,287 sales records retrieved from the Petpooja API.

A successful execution replaces the previous data snapshot within a database transaction. Missing optional fields are stored as NULL.

## Database Verification

To verify the total number of stored records:

```powershell
.\.venv\Scripts\python.exe -c "import sqlite3; c=sqlite3.connect('sales_data.db'); print(c.execute('SELECT COUNT(*) FROM sales_data').fetchone()[0]); c.close()"
```

Expected result:

```text
1287
```

## Error Handling

The application handles:

- API connection failures.
- HTTP errors.
- Request timeouts.
- Invalid JSON responses.
- Missing required fields.
- Invalid numeric values.
- SQLite database errors.

Database operations use parameterized SQL queries and transactions to maintain data integrity.

## Retry Mechanism

The application implements automatic retries with exponential backoff for temporary API failures, including HTTP status codes 429, 500, 502, 503 and 504.

## Automated Testing

Run the automated tests using:

```powershell
.\.venv\Scripts\python.exe -m unittest -v
```

The test suite includes 10 tests covering data mapping, API error handling, retry configuration, database insertion, transaction rollback and input validation.

## Execution Results

| Component | Result |
|---|---|
| Live API connection | Successful |
| HTTPS connection | Successful |
| API authentication | Successful |
| JSON data processing | Successful |
| SQLite database creation | Successful |
| Sales records inserted | 1,287 |
| Environment variable configuration | Implemented |
| Automatic retry mechanism | Implemented |

## Security

API credentials are managed through environment variables. The `.env` file and `.venv` directory are excluded from version control using `.gitignore`.
