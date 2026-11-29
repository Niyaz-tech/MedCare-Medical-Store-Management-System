# MedCare — Medical Store Management System

A full-stack pharmacy management web application built to match the uploaded MSMS requirements and the supplied dashboard references. It uses **Django + HTML/CSS/JavaScript + Bootstrap 5**, with MySQL support and SQLite for quick local setup.

## Included roles

- **Administrator:** add medicines and batches, manage suppliers, create staff/customer accounts, review inventory and access reports.
- **Store Manager:** revenue and GST overview, recent sales, low-stock and expired-batch monitoring, sales reports.
- **Pharmacist:** search medicine inventory, inspect expiry/stock, create GST invoices, process sales returns and update stock.
- **Customer:** register/sign in, search live availability and prices, view linked purchase history and create refill reminders.

Supplier records are managed by the administrator; suppliers are not one of the four authenticated dashboard roles in the use-case model.

## Requirements

- Python 3.10+
- pip
- MySQL 8+ (optional for local development; SQLite is the default)

## Run locally (fastest: SQLite)

```bash
# 1. Extract the ZIP and open the project folder in VS Code
python -m venv .venv

# Windows PowerShell
.venv\Scripts\Activate.ps1

# Windows CMD
.venv\Scripts\activate.bat

# macOS/Linux
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create your local environment file
# Windows PowerShell: Copy-Item .env.example .env
# macOS/Linux: cp .env.example .env

# 4. Create tables and demo records
python manage.py migrate --run-syncdb
python manage.py seed_demo

# 5. Start the server
python manage.py runserver
```

Open **http://127.0.0.1:8000/**.

## Demo logins

| Role | Username | Password |
|---|---|---|
| Administrator | `admin` | `Admin@12345` |
| Store Manager | `manager` | `Manager@12345` |
| Pharmacist | `pharmacist` | `Pharma@12345` |
| Customer | `customer` | `Customer@12345` |

Change demo passwords before using this outside a local demonstration. Create additional staff from the Administrator dashboard.

## Use MySQL instead of SQLite

1. Create a database, for example `msms_db`, using MySQL.
2. Copy `.env.example` to `.env` and set:

```env
SECRET_KEY=your-long-random-secret
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
DB_ENGINE=mysql
DB_NAME=msms_db
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=127.0.0.1
DB_PORT=3306
```

3. PyMySQL is included as the MySQL driver, so a separate native MySQL client build is not normally required. Then run:

```bash
pip install -r requirements.txt
python manage.py migrate --run-syncdb
python manage.py seed_demo
python manage.py runserver
```

## Deploy

This is a standard Django WSGI application (`config.wsgi:application`). For a cloud host:

1. Provision MySQL and a Python web service.
2. Set environment variables: `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS`, and `DB_*` values.
3. Install requirements and run `python manage.py migrate --run-syncdb`.
4. Run `python manage.py collectstatic --noinput`.
5. Start with `gunicorn config.wsgi:application`.
6. Configure HTTPS, database backups and a restricted production admin account.

Do not deploy with the demo passwords or the development secret key. The Bootstrap stylesheet and icons are loaded from public CDNs, so the UI needs an internet connection unless those assets are self-hosted.

## Main workflows

- A pharmacist can create a bill from available, unexpired batches. The backend re-checks stock and expiry inside a database transaction, calculates GST per medicine, saves invoice items and decrements stock.
- Expired batches are excluded from the POS selector and rejected again on the server.
- Sales returns validate the remaining returnable quantity and restore stock.
- Customer bill history is linked when the pharmacist enters the registered customer's username during checkout.
- The manager dashboard calculates monthly revenue/GST and monitors low-stock and expired batches.

## Notes / scope

The implementation covers the initial-version scope in the supplied specification: medicine, supplier, customer and inventory management; billing/sales; returns; expiry and low-stock alerts; role-based access; and reports. It does not include online ordering/delivery, payment-gateway integration, barcode scanning or insurance claims. Refill reminders are stored in-app; automated email/SMS delivery requires a messaging provider integration.

This is an educational project starter, not a certified pharmacy/clinical system. Validate local tax, prescription, data-protection and pharmacy regulations before real-world use.
