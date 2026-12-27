"""Safe SQLite tenant migration/backfill for Business-ledger-pro.

Run on PythonAnywhere from the project directory:
  python migrate_tenants.py
"""
import os
import sqlite3
from datetime import datetime


DB_PATH = os.environ.get("BIZLEDGER_DB", os.path.join(os.path.dirname(__file__), "bizledger.db"))


def columns(con, table):
    return [row[1] for row in con.execute(f'PRAGMA table_info("{table}")')]


con = sqlite3.connect(DB_PATH)
con.execute("PRAGMA foreign_keys=OFF")
con.execute("""
CREATE TABLE IF NOT EXISTS company (
    id INTEGER PRIMARY KEY,
    name VARCHAR(160) NOT NULL,
    slug VARCHAR(80) NOT NULL UNIQUE,
    phone VARCHAR(40),
    address VARCHAR(300),
    currency VARCHAR(20) NOT NULL DEFAULT 'NGN',
    locale VARCHAR(20) NOT NULL DEFAULT 'en-NG',
    created_at VARCHAR(30) NOT NULL DEFAULT ''
)
""")

tables = ("pricebook_item", "credit_account", "credit_payment_undo", "receipt_record", "user_account", "customer_account")
existing_tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
for table in tables:
    if table not in existing_tables:
        continue
    all_columns = set(columns(con, table))
    if "company_id" not in all_columns:
        con.execute(f'ALTER TABLE "{table}" ADD COLUMN company_id INTEGER')

default = con.execute("SELECT id FROM company WHERE slug=?", ("default-company",)).fetchone()
if default is None:
    con.execute(
        "INSERT INTO company (name, slug, currency, locale, created_at) VALUES (?, ?, 'NGN', 'en-NG', ?)",
        ("Default Company", "default-company", datetime.now().strftime("%d %b %Y")),
    )
    default = con.execute("SELECT id FROM company WHERE slug=?", ("default-company",)).fetchone()
company_id = default[0]

for table in tables:
    if table in existing_tables:
        con.execute(f'UPDATE "{table}" SET company_id=? WHERE company_id IS NULL', (company_id,))

target_user = con.execute("SELECT id FROM user_account WHERE lower(email)=? LIMIT 1", ("chiderao335@gmail.com",)).fetchone()
if target_user:
    con.execute("UPDATE user_account SET company_id=? WHERE id=?", (company_id, target_user[0]))
elif con.execute("SELECT id FROM user_account").fetchone():
    con.execute("UPDATE user_account SET company_id=? WHERE company_id IS NULL", (company_id,))

# Remove global unique email constraint so email uniqueness can be enforced per company.
if "user_account" in existing_tables:
    ua_cols = columns(con, "user_account")
    required = ("id", "name", "email", "phone", "role", "address", "password_hash", "company_id")
    if all(c in ua_cols for c in required):
        con.execute("ALTER TABLE user_account RENAME TO user_account_pre_tenant")
        con.execute("""
        CREATE TABLE user_account (
            id INTEGER PRIMARY KEY,
            company_id INTEGER NOT NULL,
            name VARCHAR(120) NOT NULL,
            email VARCHAR(180) NOT NULL,
            phone VARCHAR(40),
            role VARCHAR(60) NOT NULL,
            address VARCHAR(300),
            password_hash VARCHAR(255) NOT NULL
        )
        """)
        con.execute("""
        INSERT INTO user_account (id, company_id, name, email, phone, role, address, password_hash)
        SELECT id, coalesce(company_id, ?), name, email, phone, role, address, password_hash
        FROM user_account_pre_tenant
        """, (company_id,))
        con.execute("DROP TABLE user_account_pre_tenant")
        con.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_user_account_company_email ON user_account (company_id, lower(email))")

con.execute("""
CREATE TABLE IF NOT EXISTS company_reset_audit (
    id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    reset_by VARCHAR(120) NOT NULL,
    counts TEXT NOT NULL,
    created_at VARCHAR(30) NOT NULL
)
""")
con.commit()
con.close()
print(f"Tenant migration complete. Database: {DB_PATH}; default company id: {company_id}")
