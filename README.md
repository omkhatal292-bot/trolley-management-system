# Trolley Management System

A Python application for tracking trolley dispatches and returns using QR codes, barcodes or manual input. Includes a Flask web interface, an optional pywebview desktop window, SQL Server schema, and USB/OAK camera integration.

## Features

- User registration and session-based login
- Customer and truck master records
- Trolley OUT/IN movements and history
- Notifications for overdue returns
- Camera decoding with scan-region and duplicate-scan suppression
- Manual entry without a camera

The complete source folders present in the uploaded ZIP are retained, including templates, CSS, JavaScript, database helpers and vision code. No database records, customer datasets, camera images or model binaries were in this archive.

## Setup (Windows)

Requires Python 3.10+, SQL Server and Microsoft ODBC Driver 18 for SQL Server. This release has been syntax-checked with Python 3.12; full device/database integration is not verified.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
Copy-Item config.example.ini config.ini
```

Open db/schema.sql in SQL Server Management Studio and execute it using an authorized account. It creates the generic TrolleyManagement database, tables and views. Configure your SQL Server instance in config.ini; use a dedicated application login with appropriate database permissions.

The default uses Windows integrated authentication. For SQL authentication, configure uid and pwd only in private config.ini, or use TMS_DB_UID and TMS_DB_PWD environment variables. TMS_DB_SERVER, TMS_DB_DATABASE, TMS_DB_DRIVER, TMS_DB_ENCRYPT and TMS_DB_TRUST_SERVER_CERTIFICATE override corresponding settings too. Keep encryption enabled and configure a trusted server certificate. Certificate trust is not bypassed by default.

Generate a new session secret for the current PowerShell session and start:

```powershell
$env:FLASK_SECRET_KEY = (& .\.venv\Scripts\python -c "import secrets; print(secrets.token_hex(32))")
.\.venv\Scripts\python app.py --browser
```

Open http://127.0.0.1:8060/login, select Register, create your local account, then sign in. The first registered user becomes Admin. No default application account or password is included.

For the desktop window use python app.py from the activated virtual environment, or invoke .venv\Scripts\python app.py directly. Set FLASK_SECRET_KEY in that same environment. A new secret invalidates older sessions; keep a persistent secret in your private deployment environment if needed.

## Camera configuration

| Mode | Behavior |
|---|---|
| off | Manual entry; public default |
| webcam | USB/laptop camera at webcam_index |
| oak | DepthAI 2.x USB/PoE camera; oak_ip blank for discovery |

The OAK implementation uses the DepthAI 2.x API, so its dependency is restricted below 3. This is not an OAK4/DepthAI 3 implementation. QR/barcode backends are zxing-cpp, pyzbar and OpenCV QR fallback.

## Workflow

Add customers and trucks, select dispatch or return, then scan or enter the trolley number. Dispatch requires customer, truck, operator and supervisor fields. The UI attempts to save after configured delays. A return closes the open movement. Review the status message to confirm the database accepted each operation.

## Privacy and cleanup

- Removed embedded database credentials and fixed session-secret fallback.
- Removed organization/customer names, text logos and private installation paths.
- Replaced the original config with a public template; local config is ignored by Git.
- Database error responses and camera errors no longer expose raw exception details.
- Removed external Google Fonts requests; local font fallbacks remain.
- Replaced the database name with a generic example.
- Corrected inserted-ID retrieval so INSERT and SCOPE_IDENTITY run in the same SQL batch.

If the database password in the original files is still active, rotate it. Removing it from this package does not change the password on your SQL Server.

## Validation and limitations

Included tests verify configuration escaping, absence of credential fallbacks, inserted-ID batch construction, and syntax without connecting to hardware or SQL Server. Run:

```text
python -m unittest discover -s tests -v
```

No live SQL Server, webcam/OAK, desktop rendering or end-to-end workflow test has been performed. Existing open registration, role enforcement, CSRF protection, concurrency and deployment behavior require further review before exposing the application outside localhost. Do not use the Flask development server as an internet-facing production server.

No executable is included; EXE packaging was not validated. No project license has been assigned—confirm publication rights before licensing the code.

## GitHub

Suggested repository name: trolley-management-system.
Upload the extracted folder contents, including .gitignore and config.example.ini. Never upload the original ZIP, private config.ini, database backups or real operational records.

