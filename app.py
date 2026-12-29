from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from flask import Flask, jsonify, render_template, request, session, redirect, url_for
from sqlalchemy import text
import os
import re
import json
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import secrets
import hmac

app = Flask(__name__)
basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "bizledger.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["BUSINESS_NAME"] = os.environ.get("BUSINESS_NAME", "OMAK RESOURCES NIG. CO.")
app.config["BUSINESS_REPRESENTATIVE"] = os.environ.get("BUSINESS_REPRESENTATIVE", "KIGSLEY OKORIE")
app.config["BUSINESS_PHONE"] = os.environ.get("BUSINESS_PHONE", "08033175887")
app.config["BUSINESS_ADDRESS"] = os.environ.get(
    "BUSINESS_ADDRESS",
    "Block C9, Shop 34, Garki Modern Market, Abuja, Nigeria",
)
local_run = __name__ == "__main__"
secret_key = os.environ.get("BIZLEDGER_SECRET_KEY")
if not secret_key:
    if local_run:
        secret_key = secrets.token_hex(32)
        print("WARNING: BIZLEDGER_SECRET_KEY is unset; using an ephemeral local key.")
    else:
        raise RuntimeError(
            "BIZLEDGER_SECRET_KEY is required outside local development. "
            "Set BIZLEDGER_SECRET_KEY before starting Gunicorn/Flask."
        )
app.config["SECRET_KEY"] = secret_key
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("SESSION_COOKIE_SECURE", "").lower() in ("1", "true", "yes")
db = SQLAlchemy(app)


class Company(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    slug = db.Column(db.String(80), nullable=False, unique=True)
    phone = db.Column(db.String(40), nullable=True)
    address = db.Column(db.String(300), nullable=True)
    currency = db.Column(db.String(20), nullable=False, default="NGN")
    locale = db.Column(db.String(20), nullable=False, default="en-NG")
    created_at = db.Column(db.String(30), nullable=False, default=lambda: datetime.now().strftime("%d %b %Y"))


class CompanyResetAudit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False, index=True)
    reset_by = db.Column(db.String(120), nullable=False)
    counts = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.String(30), nullable=False, default=lambda: datetime.now().strftime("%d %b %Y %H:%M"))


@app.after_request
def add_service_worker_headers(response):
    if request.path == "/static/sw.js":
        response.headers["Service-Worker-Allowed"] = "/"
        response.headers["Cache-Control"] = "no-cache"
    return response


class PricebookItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    sku = db.Column(db.String(60), nullable=False, default="_")
    category = db.Column(db.String(80), nullable=False, default="General")
    unit = db.Column(db.String(40), nullable=False, default="piece")
    cost_raw = db.Column(db.Integer, nullable=False, default=0)
    price_raw = db.Column(db.Integer, nullable=False, default=0)
    pack_price_raw = db.Column(db.Integer, nullable=False, default=0)
    dozen_price_raw = db.Column(db.Integer, nullable=False, default=0)
    carton_price_raw = db.Column(db.Integer, nullable=False, default=0)
    updated_at = db.Column(db.String(30), nullable=False, default="09 Dec 2026")

    def __repr__(self):
        return f"<PricebookItem - {self.name} {self.sku}>"


class CreditAccount(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False, index=True)
    customer = db.Column(db.String(120), nullable=False)
    company = db.Column(db.String(160), nullable=False, default="Musa Beauty Store, Monday Market")
    phone = db.Column(db.String(40), nullable=False, default="09068007756")
    taken = db.Column(db.Integer, nullable=False, default=0)
    paid = db.Column(db.Integer, nullable=False, default=0)
    balance = db.Column(db.Integer, nullable=False, default=0)
    due_date = db.Column(db.String(30), nullable=False, default="20 Dec 2026")
    due_label = db.Column(db.String(40), nullable=False, default="current")
    status = db.Column(db.String(20), nullable=False, default="current")
    status_label = db.Column(db.String(20), nullable=False, default="current")

    def __repr__(self):
        return f"<CreditAccount - {self.customer}>"


class CreditPaymentUndo(db.Model):
    account_id = db.Column(db.Integer, db.ForeignKey("credit_account.id"), primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False, index=True)
    paid = db.Column(db.Integer, nullable=False)
    balance = db.Column(db.Integer, nullable=False)
    due_label = db.Column(db.String(40), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    status_label = db.Column(db.String(20), nullable=False)


class ReceiptRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False, index=True)
    number = db.Column(db.String(40), nullable=False, default="RCT-2416")
    date = db.Column(db.String(30), nullable=False, default="07 Dec 2026")
    customer = db.Column(db.String(120), nullable=False, default="Musa Beauty Store")
    items = db.Column(db.Integer, nullable=False, default=1)
    mode = db.Column(db.String(60), nullable=False, default="Cash")
    total = db.Column(db.Integer, nullable=False, default=0)
    paid = db.Column(db.Integer, nullable=False, default=0)
    owing = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(30), nullable=False, default="paid")
    status_label = db.Column(db.String(30), nullable=False, default="paid")
    credit_account_id = db.Column(db.Integer, db.ForeignKey("credit_account.id"), nullable=True)
    customer_account_id = db.Column(db.Integer, db.ForeignKey("customer_account.id"), nullable=True)
    details = db.Column(db.Text, nullable=True)
    gift_metadata = db.Column(db.Text, nullable=True)
    created_by = db.Column(db.String(120), nullable=True)

    def __repr__(self):
        return f"<ReceiptRecord - {self.customer} {self.number}>"


class UserAccount(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), nullable=False)
    phone = db.Column(db.String(40), nullable=True)
    role = db.Column(db.String(60), nullable=False)
    address = db.Column(db.String(300), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)


class CustomerAccount(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(40), nullable=True)
    email = db.Column(db.String(180), nullable=True)
    address = db.Column(db.String(300), nullable=True)
    created_at = db.Column(db.String(30), nullable=False, default="23 Dec 2026")


def parse_non_negative_whole_amount(value):
    try:
        amount = Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not amount.is_finite() or amount < 0 or amount != amount.to_integral_value():
        return None
    return int(amount)


def next_receipt_number(company_id=None):
    highest = 2416
    query = db.session.query(ReceiptRecord.number)
    if company_id is not None:
        query = query.filter(ReceiptRecord.company_id == company_id)
    for (number,) in query.all():
        match = re.fullmatch(r"RCT-(\d+)", (number or "").strip(), re.IGNORECASE)
        if match:
            highest = max(highest, int(match.group(1)))
    return f"RCT-{highest + 1}"


def parse_due_date(value):
    value = (value or "").strip()
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return None


def credit_status_for_due_date(due_date_text):
    try:
        due_date = datetime.strptime(due_date_text, "%d %b %Y").date()
    except (TypeError, ValueError):
        return "current", "Current"

    today = datetime.now().date()
    if due_date < today:
        return "overdue", "Overdue"
    if (due_date - today).days <= 7:
        return "soon", "Due Soon"
    return "current", "Current"


def ensure_receipt_credit_account_column():
    columns = db.session.execute(text("PRAGMA table_info(receipt_record)")).fetchall()
    existing = {row[1] for row in columns} if columns else set()
    for col_name, col_sql in (
        ("credit_account_id", "ALTER TABLE receipt_record ADD COLUMN credit_account_id INTEGER"),
        ("customer_account_id", "ALTER TABLE receipt_record ADD COLUMN customer_account_id INTEGER"),
        ("details", "ALTER TABLE receipt_record ADD COLUMN details TEXT"),
        ("created_by", "ALTER TABLE receipt_record ADD COLUMN created_by VARCHAR(120)"),
        ("gift_metadata", "ALTER TABLE receipt_record ADD COLUMN gift_metadata TEXT"),
    ):
        if existing and col_name not in existing:
            db.session.execute(text(col_sql))
    db.session.commit()


def ensure_pricebook_columns():
    columns = db.session.execute(text("PRAGMA table_info(pricebook_item)")).fetchall()
    if not columns:
        return
    existing = {row[1] for row in columns}
    for column in ("pack_price_raw", "dozen_price_raw", "carton_price_raw"):
        if column not in existing:
            db.session.execute(text(
                f"ALTER TABLE pricebook_item ADD COLUMN {column} INTEGER NOT NULL DEFAULT 0"
            ))
    db.session.commit()


settings_store_path = os.path.join(basedir, "settings_store.json")


def load_company_settings(company_id):
    try:
        with open(settings_store_path, "r", encoding="utf-8") as settings_file:
            store = json.load(settings_file)
        value = store.get(str(company_id), {})
        return value if isinstance(value, dict) else {}
    except (FileNotFoundError, OSError, ValueError, TypeError):
        return {}


def save_company_settings(company_id, values):
    store = {}
    try:
        with open(settings_store_path, "r", encoding="utf-8") as settings_file:
            loaded = json.load(settings_file)
            if isinstance(loaded, dict):
                store = loaded
    except (FileNotFoundError, OSError, ValueError, TypeError):
        store = {}
    store[str(company_id)] = values
    with open(settings_store_path, "w", encoding="utf-8") as settings_file:
        json.dump(store, settings_file, ensure_ascii=False, indent=2)


def ensure_tenant_columns():
    tables = (
        "pricebook_item",
        "credit_account",
        "credit_payment_undo",
        "receipt_record",
        "user_account",
        "customer_account",
    )
    for table in tables:
        columns = db.session.execute(text(f"PRAGMA table_info({table})")).fetchall()
        if not columns:
            continue
        if "company_id" not in {row[1] for row in columns}:
            db.session.execute(text(f'ALTER TABLE "{table}" ADD COLUMN company_id INTEGER'))
    db.session.commit()

    company = Company.query.filter_by(slug="default-company").first()
    if company is None:
        company = Company(name="Default Company", slug="default-company")
        db.session.add(company)
        db.session.flush()
    for table in tables:
        columns = db.session.execute(text(f'PRAGMA table_info("{table}")')).fetchall()
        if not columns:
            continue
        db.session.execute(
            text(f'UPDATE "{table}" SET company_id = :company_id WHERE company_id IS NULL'),
            {"company_id": company.id},
        )
    db.session.commit()


def init_db():
    with app.app_context():
        db.create_all()
        ensure_tenant_columns()
        ensure_receipt_credit_account_column()
        ensure_pricebook_columns()


@app.cli.command("init-db")
def init_db_command():
    """Initialize or update the local database schema."""
    init_db()
    print("Database initialized.")


def current_company_id():
    company_id = session.get("company_id")
    if company_id is None:
        return None
    try:
        return int(company_id)
    except (TypeError, ValueError):
        return None


def get_csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


@app.context_processor
def inject_sidebar_counts():
    user_id = session.get("user_id")
    user = None
    if user_id is not None:
        try:
            user = db.session.get(UserAccount, int(user_id))
        except (TypeError, ValueError):
            user = None
    name = (user.name if user else session.get("user_name") or "").strip() or "Signed-in User"
    role = (user.role if user else session.get("user_role") or "").strip() or "Staff"
    address = (user.address if user else "").strip() if user else ""
    parts = [part for part in name.split() if part]
    initials = "".join(part[0] for part in parts[:2]).upper() or "SU"

    company_id = current_company_id() or (user.company_id if user else None)
    company = db.session.get(Company, company_id) if company_id is not None else None
    credit_count = CreditAccount.query.filter_by(company_id=company_id).count() if company_id is not None else 0
    receipt_count = ReceiptRecord.query.filter_by(company_id=company_id).count() if company_id is not None else 0

    business_name = (company.name if company else app.config["BUSINESS_NAME"])
    business_phone = (company.phone if company and company.phone else app.config["BUSINESS_PHONE"])
    business_address = (company.address if company and company.address else app.config["BUSINESS_ADDRESS"])

    return {
        "sidebar_credit_count": credit_count,
        "sidebar_receipt_count": receipt_count,
        "current_user": user,
        "current_company": company,
        "sidebar_user": {
            "initials": initials,
            "name": name,
            "role": role,
            "location": address or "Location not set",
        },
        "business_info": {
            "name": business_name,
            "representative": app.config["BUSINESS_REPRESENTATIVE"],
            "phone": business_phone,
            "address": business_address,
        },
        "csrf_token": get_csrf_token,
    }


@app.before_request
def require_login():
    public_endpoints = {"login", "signup", "static"}
    if request.endpoint in public_endpoints:
        return None
    if not session.get("user_id"):
        if request.path.startswith("/api") or request.is_json:
            return jsonify({"ok": False, "error": "Authentication required"}), 401
        return redirect(url_for("login"))
    return None


@app.before_request
def validate_csrf():
    if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
        get_csrf_token()
        return None
    expected = session.get("_csrf_token") or ""
    supplied = request.headers.get("X-CSRF-Token")
    if not supplied:
        supplied = request.form.get("_csrf_token")
    if not supplied and request.is_json:
        data = request.get_json(silent=True)
        if isinstance(data, dict):
            supplied = data.get("_csrf_token")
    if not expected or not supplied or not hmac.compare_digest(str(supplied), str(expected)):
        if request.is_json or request.accept_mimetypes.best == "application/json":
            return jsonify({"ok": False, "error": "Invalid or missing CSRF token"}), 403
        return "Invalid or missing CSRF token", 403
    return None


@app.get("/api/csrf")
def api_csrf():
    return jsonify({"ok": True, "csrf_token": get_csrf_token()})


def current_role():
    role = (session.get("user_role") or "").strip().lower().replace("-", "_").replace(" ", "_")
    return {
        "administrator": "admin",
        "account_officer": "account_officer",
        "sales_officer": "sales_officer",
    }.get(role, role)


def tenant_required():
    company_id = current_company_id()
    if not company_id:
        session.clear()
        return jsonify({"ok": False, "error": "Company session required"}), 401
    return None


def require_role(*roles):
    allowed = {role.lower().replace("-", "_").replace(" ", "_") for role in roles}
    if current_role() not in allowed:
        if request.is_json or request.path.startswith("/api"):
            return jsonify({"ok": False, "error": "Permission denied"}), 403
        return redirect(url_for("home"))
    return None


@app.errorhandler(404)
def not_found(error):
    if request.is_json or request.path.startswith("/api") or request.accept_mimetypes.best == "application/json":
        return jsonify({"ok": False, "error": "Requested endpoint was not found"}), 404
    return "Not found", 404


@app.errorhandler(405)
def method_not_allowed(error):
    if request.is_json or request.path.startswith("/api") or request.accept_mimetypes.best == "application/json":
        return jsonify({"ok": False, "error": "Method not allowed"}), 405
    return "Method not allowed", 405


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    if request.is_json or request.accept_mimetypes.best == "application/json":
        return jsonify({"ok": False, "error": "An internal server error occurred"}), 500
    return "Internal server error", 500


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "GET":
        return render_template("signup.html")
    data = request.get_json(silent=True) if request.is_json else request.form
    if not hasattr(data, "get"):
        return jsonify({"ok": False, "error": "Invalid signup data"}), 400
    company_name = (data.get("company_name") or "").strip()
    slug = re.sub(r"[^a-z0-9-]+", "-", (data.get("company_code") or "").strip().lower()).strip("-")
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not company_name or not slug or not name or not email or len(password) < 6:
        return jsonify({"ok": False, "error": "Company, code, name, email and a password of at least 6 characters are required"}), 400
    if Company.query.filter(db.func.lower(Company.slug) == slug).first():
        return jsonify({"ok": False, "error": "Company code already exists"}), 409
    try:
        company = Company(
            name=company_name,
            slug=slug,
            phone=(data.get("phone") or "").strip() or None,
            address=(data.get("address") or "").strip() or None,
            currency=(data.get("currency") or "NGN").strip().upper() or "NGN",
            locale=(data.get("locale") or "en-NG").strip() or "en-NG",
        )
        db.session.add(company)
        db.session.flush()
        admin = UserAccount(
            company_id=company.id,
            name=name,
            email=email,
            phone=(data.get("phone") or "").strip() or None,
            role="admin",
            address=(data.get("address") or "").strip() or None,
            password_hash=generate_password_hash(password),
        )
        db.session.add(admin)
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Signup could not be completed"}), 500
    session.clear()
    session["user_id"] = admin.id
    session["user_name"] = admin.name
    session["user_role"] = admin.role
    session["company_id"] = company.id
    get_csrf_token()
    if request.is_json:
        return jsonify({"ok": True, "company_id": company.id, "company": company.name}), 201
    return redirect(url_for("home"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        data = request.get_json(silent=True) if request.is_json else request.form
        email = (data.get("email") or "").strip().lower()
        password = data.get("password") or ""
        company_code = (data.get("company") or "").strip().lower()
        query = UserAccount.query.filter(db.func.lower(UserAccount.email) == email)
        if company_code:
            query = query.join(Company, UserAccount.company_id == Company.id).filter(
                db.func.lower(Company.slug) == company_code
            )
        accounts = query.all()
        if len(accounts) > 1:
            msg = "Multiple companies use this email; provide company code"
            return (jsonify({"ok": False, "error": msg}), 400) if request.is_json else render_template("login.html", error=msg)
        account = accounts[0] if accounts else None
        if not account or not check_password_hash(account.password_hash, password):
            if request.is_json:
                return jsonify({"ok": False, "error": "Invalid email or password"}), 401
            return render_template("login.html", error="Invalid email or password")
        session.clear()
        session["user_id"] = account.id
        session["user_name"] = account.name
        session["user_role"] = account.role
        session["company_id"] = account.company_id
        get_csrf_token()
        if request.is_json:
            return jsonify({"ok": True, "name": account.name, "role": account.role})
        return redirect(url_for("home"))
    if session.get("user_id"):
        return redirect(url_for("home"))
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    if request.is_json:
        return jsonify({"ok": True})
    return redirect(url_for("login"))


@app.route("/settings", methods=["GET", "POST"])
def settings():
    denied = require_role("admin")
    if denied:
        return denied
    company_id = current_company_id()
    user = db.session.get(UserAccount, session.get("user_id")) if session.get("user_id") else None
    if company_id is None and user is not None:
        company_id = user.company_id
        session["company_id"] = company_id
    company = db.session.get(Company, company_id) if company_id is not None else None
    if company is None:
        session.clear()
        return redirect(url_for("login"))

    if request.method == "POST":
        data = request.get_json(silent=True) if request.is_json else request.form
        if not hasattr(data, "get"):
            return jsonify({"ok": False, "error": "Invalid settings payload"}), 400
        stored_settings = load_company_settings(company.id)
        company.name = (data.get("name") or company.name).strip()
        company.phone = (data.get("phone") or "").strip() or None
        company.address = (data.get("address") or "").strip() or None
        company.currency = (data.get("currency") or "NGN").strip().upper() or "NGN"
        company.locale = (data.get("locale") or "en-NG").strip() or "en-NG"
        stored_settings.update({
            "branch": (data.get("branch") or "").strip(),
            "logo": (data.get("logo") or stored_settings.get("logo") or "").strip(),
            "receipt_header": (data.get("receipt_header") or "").strip(),
            "receipt_footer": (data.get("receipt_footer") or "").strip(),
            "paper_size": (data.get("paper_size") or "80mm").strip(),
            "rawbt": str(data.get("rawbt") or "").lower() in ("1", "true", "on", "yes"),
            "compact_mode": str(data.get("compact_mode") or "").lower() in ("1", "true", "on", "yes"),
            "tax_display": str(data.get("tax_display") or "").lower() in ("1", "true", "on", "yes"),
            "payment_terms": (data.get("payment_terms") or "").strip(),
            "currency_format": (data.get("currency_format") or "symbol").strip(),
        })
        db.session.commit()
        save_company_settings(company.id, stored_settings)
        if request.is_json:
            return jsonify({"ok": True, "company": company.name})
        return redirect(url_for("settings"))

    team = UserAccount.query.filter_by(company_id=company.id).order_by(UserAccount.name.asc()).all()
    audits = CompanyResetAudit.query.filter_by(company_id=company.id).order_by(CompanyResetAudit.id.desc()).limit(20).all()
    app_settings = load_company_settings(company.id)
    return render_template(
        "settings.html",
        company=company,
        team=team,
        audits=audits,
        app_settings=app_settings,
        active_route=request.path,
    )


@app.route("/settings/password", methods=["POST"])
def change_password():
    denied = require_role("admin")
    if denied:
        return denied
    user = db.session.get(UserAccount, session.get("user_id")) if session.get("user_id") else None
    if user is None:
        return jsonify({"ok": False, "error": "Signed-in user required"}), 401
    data = request.get_json(silent=True) if request.is_json else request.form
    if not hasattr(data, "get"):
        return jsonify({"ok": False, "error": "Invalid password payload"}), 400
    current = data.get("current_password") or ""
    new_password = data.get("new_password") or ""
    confirm = data.get("confirm_password") or ""
    if not check_password_hash(user.password_hash, current):
        return jsonify({"ok": False, "error": "Current password is incorrect"}), 400
    if len(new_password) < 6 or new_password != confirm:
        return jsonify({"ok": False, "error": "New passwords must match and contain at least 6 characters"}), 400
    user.password_hash = generate_password_hash(new_password)
    db.session.commit()
    return jsonify({"ok": True})


@app.route("/settings/reset-data", methods=["POST"])
def reset_company_data():
    denied = require_role("admin")
    if denied:
        return denied
    company_id = current_company_id()
    if company_id is None:
        return jsonify({"ok": False, "error": "Company session required"}), 401
    data = request.get_json(silent=True) if request.is_json else request.form
    if not hasattr(data, "get"):
        return jsonify({"ok": False, "error": "Invalid reset payload"}), 400
    acknowledgment = data.get("acknowledged")
    if str(acknowledgment).lower() not in ("1", "true", "on", "yes"):
        return jsonify({"ok": False, "error": "Acknowledgment is required"}), 400
    if (data.get("confirmation") or "").strip().upper() != "RESET":
        return jsonify({"ok": False, "error": "Type RESET to confirm"}), 400
    admin = db.session.get(UserAccount, session.get("user_id")) if session.get("user_id") else None
    password = data.get("password") or ""
    if not admin or admin.company_id != company_id or not check_password_hash(admin.password_hash, password):
        return jsonify({"ok": False, "error": "Current admin password verification failed"}), 403
    try:
        counts = {
            "pricebook": PricebookItem.query.filter_by(company_id=company_id).count(),
            "credit_accounts": CreditAccount.query.filter_by(company_id=company_id).count(),
            "credit_undo": CreditPaymentUndo.query.filter_by(company_id=company_id).count(),
            "receipts": ReceiptRecord.query.filter_by(company_id=company_id).count(),
            "customers": CustomerAccount.query.filter_by(company_id=company_id).count(),
            "staff": UserAccount.query.filter(UserAccount.company_id == company_id, UserAccount.id != admin.id).count(),
        }
        for model in (PricebookItem, CreditPaymentUndo, ReceiptRecord, CreditAccount, CustomerAccount):
            model.query.filter_by(company_id=company_id).delete(synchronize_session=False)
        UserAccount.query.filter(UserAccount.company_id == company_id, UserAccount.id != admin.id).delete(synchronize_session=False)
        db.session.add(CompanyResetAudit(
            company_id=company_id,
            reset_by=admin.email,
            counts=json.dumps(counts, sort_keys=True),
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()
        return jsonify({"ok": False, "error": "Data reset failed and was rolled back"}), 500
    return jsonify({"ok": True, "counts": counts})


@app.route("/")
@app.route("/dashboard")
def home():
    todays_date = datetime.now().strftime("%A, %d %B %Y")
    today = datetime.now().date()
    company_id = current_company_id()
    receipts = ReceiptRecord.query.filter_by(company_id=company_id).all() if company_id is not None else []
    items = PricebookItem.query.filter_by(company_id=company_id).all() if company_id is not None else []
    accounts = CreditAccount.query.filter_by(company_id=company_id).all() if company_id is not None else []

    trend_sales = []
    trend_labels = []
    for offset in range(13, -1, -1):
        day = today - timedelta(days=offset)
        trend_labels.append(day.strftime("%d"))
        day_total = 0
        for receipt in receipts:
            try:
                receipt_date = datetime.strptime(receipt.date, "%d %b %Y").date()
            except (TypeError, ValueError):
                continue
            if receipt_date == day:
                day_total += receipt.total
        trend_sales.append(day_total)

    chart_width = 560
    plot_bottom = 186
    plot_top = 18
    max_sale = max(trend_sales or [0])
    count = len(trend_sales) or 1
    slot_width = chart_width / count
    bar_width = min(26.0, slot_width * 0.58)
    trend_bars = []
    for i, amount in enumerate(trend_sales):
        bar_h = 0 if max_sale == 0 else max(4.0, (amount / max_sale) * (plot_bottom - plot_top))
        trend_bars.append({
            "x": round(i * slot_width + (slot_width - bar_width) / 2, 1),
            "y": round(plot_bottom - bar_h, 1),
            "width": round(bar_width, 1),
            "height": round(bar_h, 1),
            "amount": amount,
        })

    today_sales = sum(receipt.total for receipt in receipts if receipt.status != "pending" and receipt.date == today.strftime("%d %b %Y"))
    pending_count = sum(1 for receipt in receipts if receipt.status == "pending")
    outstanding = sum(account.balance for account in accounts)
    overdue = sum(account.balance for account in accounts if account.status == "overdue")
    cash_received = sum(receipt.total for receipt in receipts if receipt.status == "paid" and receipt.mode in ("Cash", "cash"))
    on_credit = sum(receipt.owing for receipt in receipts if receipt.status in ("credit", "overdue"))

    recent_activities = []
    for receipt in sorted(receipts, key=lambda item: item.id, reverse=True)[:6]:
        recent_activities.append({
            "date": receipt.date,
            "entry": f"Receipt #{receipt.number} · {receipt.customer}",
            "account": receipt.mode,
            "entry_type": "Pending" if receipt.status == "pending" else ("Credit Sale" if receipt.owing > 0 else "Receipt"),
            "amount": f"₦{receipt.total:,.2f}",
            "status": receipt.status,
        })

    debtors = []
    for account in sorted(accounts, key=lambda item: item.balance, reverse=True)[:5]:
        status_type = account.status if account.status in ("overdue", "soon", "current") else "current"
        debtors.append({
            "name": account.customer,
            "amount": f"{account.balance:,.2f}",
            "status": account.status_label,
            "type": status_type,
        })

    return render_template(
        "index.html",
        date=todays_date,
        active_route=request.path,
        total_receipts=f"{today_sales:,.2f}",
        receipts_count=sum(1 for receipt in receipts if receipt.status != "pending" and receipt.date == today.strftime("%d %b %Y")),
        total_credit_payments=f"{outstanding:,.2f}",
        debtors_count=sum(1 for account in accounts if account.balance > 0),
        overdue_credit=f"{overdue:,.2f}",
        total_items=len(items),
        categories_count=len({item.category for item in items}),
        daily_sales_change=pending_count,
        daily_credit_change=len([account for account in accounts if account.status == "overdue"]),
        daily_catalog_change=len(items),
        cash_received=f"{cash_received:,.2f}",
        on_credit=f"{on_credit:,.2f}",
        peak_sale=f"{max_sale:,}.00",
        trend_bars=trend_bars,
        trend_labels=trend_labels,
        debtors=debtors,
        recent_activities=recent_activities,
    )


@app.route("/pricebook")
def pricebook():
    todays_date = datetime.now().strftime("%A, %d %B %Y")
    items = PricebookItem.query.filter_by(company_id=current_company_id()).all()
    pricebook_items = []
    for item in items:
        margin_pct = ((item.price_raw - item.cost_raw) / item.price_raw * 100) if item.price_raw else 0.0
        pricebook_items.append({
            "id": item.id,
            "name": item.name,
            "sku": item.sku,
            "category": item.category,
            "unit": item.unit,
            "cost_raw": item.cost_raw,
            "purchase_cost": f"₦{item.cost_raw:,.2f}",
            "price_raw": item.price_raw,
            "selling_price": f"₦{item.price_raw:,.2f}",
            "pack_price_raw": item.pack_price_raw or 0,
            "pack_price": f"₦{(item.pack_price_raw or 0):,.2f}",
            "dozen_price_raw": item.dozen_price_raw or 0,
            "dozen_price": f"₦{(item.dozen_price_raw or 0):,.2f}",
            "carton_price_raw": item.carton_price_raw or 0,
            "carton_price": f"₦{(item.carton_price_raw or 0):,.2f}",
            "margin": f"{margin_pct:.1f}%",
            "updated_at": item.updated_at,
        })

    return render_template(
        "pricebook.html",
        date=todays_date,
        active_route=request.path,
        pricebook_items=pricebook_items,
        total_items=len(pricebook_items),
        categories_count=len({item["category"] for item in pricebook_items}),
    )


@app.route("/pricebook/<int:item_id>/delete", methods=["POST"])
def delete_pricebook_item(item_id):
    denied = require_role("admin", "manager")
    if denied:
        return denied
    item = PricebookItem.query.filter_by(id=item_id, company_id=current_company_id()).first()
    if item is None:
        return ("", 404)
    db.session.delete(item)
    db.session.commit()
    return ("", 204)


@app.route("/pricebook/<int:item_id>/update", methods=["POST"])
def update_pricebook_item(item_id):
    item = PricebookItem.query.filter_by(id=item_id, company_id=current_company_id()).first_or_404()
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "A JSON object is required"}), 400

    values = {}
    for field, key in (
        ("cost_raw", "cost_raw"),
        ("price_raw", "price_raw"),
        ("pack_price_raw", "pack_price_raw"),
        ("dozen_price_raw", "dozen_price_raw"),
        ("carton_price_raw", "carton_price_raw"),
    ):
        value = parse_non_negative_whole_amount(data.get(key))
        if value is None:
            return jsonify({"ok": False, "error": "All prices must be non-negative whole numbers"}), 400
        values[field] = value

    item.cost_raw = values["cost_raw"]
    item.price_raw = values["price_raw"]
    item.pack_price_raw = values["pack_price_raw"]
    item.dozen_price_raw = values["dozen_price_raw"]
    item.carton_price_raw = values["carton_price_raw"]
    item.updated_at = datetime.now().strftime("%d %b %Y")
    db.session.commit()
    margin = ((item.price_raw - item.cost_raw) / item.price_raw * 100) if item.price_raw else 0.0
    return jsonify({
        "ok": True,
        "id": item.id,
        "cost_raw": item.cost_raw,
        "price_raw": item.price_raw,
        "pack_price_raw": item.pack_price_raw,
        "dozen_price_raw": item.dozen_price_raw,
        "carton_price_raw": item.carton_price_raw,
        "margin": f"{margin:.1f}%",
        "updated_at": item.updated_at,
    })


@app.route("/pricebook/add", methods=["POST"])
def add_pricebook_item():
    if request.is_json:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "A JSON object is required"}), 400
    else:
        data = request.form
    name = (data.get("name") or "").strip()
    sku = (data.get("sku") or "").strip().upper() or "-"
    category = (data.get("category") or "").strip() or "General"
    unit = (data.get("unit") or "").strip() or "piece"
    if not name:
        return jsonify({"ok": False, "error": "Name is required"}), 400
    cost_raw = parse_non_negative_whole_amount(data.get("cost_raw"))
    if cost_raw is None:
        return jsonify({"ok": False, "error": "Purchase cost must be a non-negative whole number"}), 400
    price_raw = parse_non_negative_whole_amount(data.get("price_raw"))
    if price_raw is None:
        return jsonify({"ok": False, "error": "Selling price must be a non-negative whole number"}), 400
    pack_price = parse_non_negative_whole_amount(data.get("pack_price_raw") or 0)
    dozen_price = parse_non_negative_whole_amount(data.get("dozen_price_raw") or 0)
    carton_price = parse_non_negative_whole_amount(data.get("carton_price_raw") or 0)
    if None in (pack_price, dozen_price, carton_price):
        return jsonify({"ok": False, "error": "Pack, dozen and carton prices must be non-negative whole numbers"}), 400

    updated_at = datetime.now().strftime("%d %b %Y")
    new_item = PricebookItem(
        company_id=current_company_id(),
        name=name,
        sku=sku,
        category=category,
        unit=unit,
        cost_raw=cost_raw,
        price_raw=price_raw,
        pack_price_raw=pack_price,
        dozen_price_raw=dozen_price,
        carton_price_raw=carton_price,
        updated_at=updated_at,
    )
    db.session.add(new_item)
    db.session.commit()

    return jsonify({
        "ok": True,
        "id": new_item.id,
        "name": new_item.name,
        "sku": new_item.sku,
        "category": new_item.category,
        "unit": new_item.unit,
        "cost_raw": new_item.cost_raw,
        "price_raw": new_item.price_raw,
        "pack_price_raw": new_item.pack_price_raw,
        "dozen_price_raw": new_item.dozen_price_raw,
        "carton_price_raw": new_item.carton_price_raw,
        "updated_at": new_item.updated_at,
    }), 201


@app.route("/credit")
def credit_book():
    company_id = current_company_id()
    db_accounts = CreditAccount.query.filter_by(company_id=company_id).all()
    undo_account_ids = {
        account_id
        for (account_id,) in CreditPaymentUndo.query.filter_by(company_id=company_id)
        .with_entities(CreditPaymentUndo.account_id)
        .all()
    }
    accounts = []
    for acct in db_accounts:
        account_receipts = (
            ReceiptRecord.query.filter(ReceiptRecord.company_id == company_id)
            .filter(
                (ReceiptRecord.credit_account_id == acct.id)
                | (db.func.lower(ReceiptRecord.customer) == acct.customer.lower())
            )
            .order_by(ReceiptRecord.id.desc())
            .all()
        )
        receipt_rows = []
        for receipt in account_receipts:
            try:
                details = json.loads(receipt.details) if receipt.details else []
            except (TypeError, json.JSONDecodeError):
                details = []
            receipt_rows.append({
                "number": receipt.number,
                "date": receipt.date,
                "total": receipt.total,
                "owing": receipt.owing,
                "details": details,
            })
        accounts.append({
            "id": acct.id,
            "customer": acct.customer,
            "company": acct.company,
            "phone": acct.phone,
            "taken": acct.taken,
            "paid": acct.paid,
            "balance": acct.balance,
            "due_date": acct.due_date,
            "due_label": acct.due_label,
            "status": acct.status,
            "status_label": acct.status_label,
            "can_unpay": acct.id in undo_account_ids,
            "receipts": receipt_rows,
        })

    return render_template(
        "credit.html",
        date=datetime.now().strftime("%A, %d %B %Y"),
        active_route=request.path,
        accounts=accounts,
        total_outstanding=f"{sum(account['balance'] for account in accounts):,.2f}",
        overdue_total=f"{sum(account['balance'] for account in accounts if account['status'] == 'overdue'):,.2f}",
        due_soon_total=f"{sum(account['balance'] for account in accounts if account['status'] == 'soon'):,.2f}",
        current_total=f"{sum(account['balance'] for account in accounts if account['status'] == 'current'):,.2f}",
        overdue_count=sum(1 for account in accounts if account["status"] == "overdue"),
        due_soon_count=sum(1 for account in accounts if account["status"] == "soon"),
        current_count=sum(1 for account in accounts if account["status"] == "current"),
    )


@app.route("/credit/<int:account_id>/payment", methods=["POST"])
def update_credit_payment(account_id):
    denied = require_role("admin", "manager", "account_officer")
    if denied:
        return denied
    company_id = current_company_id()
    acct = CreditAccount.query.filter_by(id=account_id, company_id=company_id).first_or_404()
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "A JSON object is required"}), 400

    action = data.get("action")
    undo = CreditPaymentUndo.query.filter_by(account_id=acct.id, company_id=company_id).first()
    if action == "mark-paid":
        if acct.balance <= 0:
            return jsonify({"ok": False, "error": "This account has no outstanding balance"}), 409
        if undo:
            return jsonify({"ok": False, "error": "This payment is already marked for undo"}), 409
        undo = CreditPaymentUndo(
            account_id=acct.id,
            company_id=company_id,
            paid=acct.paid,
            balance=acct.balance,
            due_label=acct.due_label,
            status=acct.status,
            status_label=acct.status_label,
        )
        db.session.add(undo)
        acct.paid += acct.balance
        acct.balance = 0
        acct.due_label = "Settled"
        acct.status = "paid"
        acct.status_label = "Paid"
    elif action == "unpay":
        if not undo:
            return jsonify({"ok": False, "error": "There is no saved payment to undo"}), 409
        acct.paid = undo.paid
        acct.balance = undo.balance
        acct.due_label = undo.due_label
        acct.status = undo.status
        acct.status_label = undo.status_label
        db.session.delete(undo)
    else:
        return jsonify({"ok": False, "error": "Action must be 'mark-paid' or 'unpay'"}), 400

    linked_receipts = ReceiptRecord.query.filter(
        ReceiptRecord.company_id == company_id,
        ReceiptRecord.credit_account_id == acct.id,
    ).all()

    if not linked_receipts:
        linked_receipts = ReceiptRecord.query.filter(
            ReceiptRecord.company_id == company_id,
            ReceiptRecord.credit_account_id.is_(None),
            db.func.lower(ReceiptRecord.customer) == acct.customer.lower(),
        ).all()

    if action == "mark-paid":
        for receipt in linked_receipts:
            if receipt.owing > 0 and receipt.status in ("credit", "overdue", "pending"):
                receipt.paid = receipt.total
                receipt.owing = 0
                receipt.status = "paid"
                receipt.status_label = "Paid"
    elif action == "unpay":
        for receipt in linked_receipts:
            mode = (receipt.mode or "").strip().lower()
            if receipt.status == "paid" and mode not in ("cash", "bank transfer", "pos"):
                restored_paid = min(undo.paid, receipt.total)
                receipt.paid = restored_paid
                receipt.owing = receipt.total - restored_paid
                receipt.status = "credit"
                receipt.status_label = "Credit"

    db.session.commit()
    return jsonify({
        "ok": True,
        "id": acct.id,
        "paid": acct.paid,
        "balance": acct.balance,
        "status": acct.status,
        "status_label": acct.status_label,
        "due_label": acct.due_label,
        "can_unpay": action == "mark-paid",
    })


@app.route("/create-account")
def create_account():
    company_id = current_company_id()
    customers = CustomerAccount.query.filter_by(company_id=company_id).order_by(CustomerAccount.name.asc()).all()
    customer_rows = []
    for customer in customers:
        receipts = (
            ReceiptRecord.query.filter(ReceiptRecord.company_id == company_id)
            .filter(
                (ReceiptRecord.customer_account_id == customer.id)
                | (db.func.lower(ReceiptRecord.customer) == customer.name.lower())
            )
            .all()
        )
        years = {}
        for receipt in receipts:
            try:
                year = datetime.strptime(receipt.date, "%d %b %Y").year
            except (TypeError, ValueError):
                continue
            years[str(year)] = years.get(str(year), 0) + receipt.total
        customer_rows.append({
            "id": customer.id,
            "name": customer.name,
            "phone": customer.phone,
            "email": customer.email,
            "address": customer.address,
            "years": sorted(years.items(), reverse=True),
        })
    return render_template(
        "create_account.html",
        date=datetime.now().strftime("%A, %d %B %Y"),
        active_route=request.path,
        customers=customer_rows,
    )


@app.route("/customers", methods=["POST"])
def create_customer_account():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "A JSON object is required"}), 400
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"ok": False, "error": "Customer name is required"}), 400
    company_id = current_company_id()
    existing = CustomerAccount.query.filter_by(company_id=company_id).filter(
        db.func.lower(CustomerAccount.name) == name.lower()
    ).first()
    if existing:
        return jsonify({"ok": False, "error": "A customer account with this name already exists"}), 409
    customer = CustomerAccount(
        company_id=company_id,
        name=name,
        phone=(data.get("phone") or "").strip() or None,
        email=(data.get("email") or "").strip() or None,
        address=(data.get("address") or "").strip() or None,
        created_at=datetime.now().strftime("%d %b %Y"),
    )
    db.session.add(customer)
    db.session.commit()
    return jsonify({"ok": True, "id": customer.id, "name": customer.name}), 201


@app.route("/api/customers")
def search_customers():
    query = (request.args.get("q") or "").strip().lower()
    customers = CustomerAccount.query.filter_by(company_id=current_company_id()).order_by(CustomerAccount.name.asc()).all()
    matches = [
        {
            "id": customer.id,
            "name": customer.name,
            "phone": customer.phone or "",
        }
        for customer in customers
        if not query or query in customer.name.lower() or query in (customer.phone or "").lower()
    ]
    return jsonify(matches[:20])


@app.route("/api/staff")
def search_staff():
    query = (request.args.get("q") or "").strip().lower()
    accounts = UserAccount.query.filter_by(company_id=current_company_id()).order_by(UserAccount.name.asc()).all()
    matches = [
        {"id": account.id, "name": account.name, "role": account.role}
        for account in accounts
        if not query or query in account.name.lower() or query in account.role.lower()
    ]
    return jsonify(matches[:30])


@app.route("/customers-directory")
def customers_directory():
    company_id = current_company_id()
    customers = CustomerAccount.query.filter_by(company_id=company_id).order_by(CustomerAccount.name.asc()).all()
    rows = []
    for customer in customers:
        receipts = (
            ReceiptRecord.query.filter(ReceiptRecord.company_id == company_id)
            .filter(
                (ReceiptRecord.customer_account_id == customer.id)
                | (db.func.lower(ReceiptRecord.customer) == customer.name.lower())
            )
            .all()
        )
        items_bought = sum(receipt.items or 0 for receipt in receipts)
        gifts = []
        for receipt in receipts:
            if receipt.gift_metadata:
                try:
                    metadata = json.loads(receipt.gift_metadata)
                    if metadata:
                        gifts.append({
                            "receipt": receipt.number,
                            "recipient": metadata.get("recipient_name") or "",
                            "note": metadata.get("gift_note") or "",
                            "is_gift": bool(metadata.get("is_gift")),
                        })
                except (TypeError, ValueError, json.JSONDecodeError):
                    pass
        rows.append({
            "id": customer.id,
            "name": customer.name,
            "phone": customer.phone or "",
            "email": customer.email or "",
            "receipt_count": len(receipts),
            "items_bought": items_bought,
            "total_spend": sum(receipt.total or 0 for receipt in receipts),
            "gifts": [gift for gift in gifts if gift["is_gift"]],
        })
    return render_template(
        "customers.html",
        date=datetime.now().strftime("%A, %d %B %Y"),
        active_route=request.path,
        customers=rows,
    )


@app.route("/accounts", methods=["POST"])
def create_user_account():
    denied = require_role("admin", "manager")
    if denied:
        return denied
    data = request.get_json(silent=True) if request.is_json else request.form
    if not hasattr(data, "get"):
        return jsonify({"ok": False, "error": "Invalid account data"}), 400
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    role = (data.get("role") or "").strip()
    password = data.get("password") or ""
    if not name or not email or not role or len(password) < 6:
        return jsonify({"ok": False, "error": "Name, email, role and a password of at least 6 characters are required"}), 400
    company_id = current_company_id()
    if UserAccount.query.filter_by(company_id=company_id).filter(db.func.lower(UserAccount.email) == email).first():
        return jsonify({"ok": False, "error": "An account with this email already exists"}), 409
    account = UserAccount(
        company_id=company_id,
        name=name,
        email=email,
        phone=(data.get("phone") or "").strip() or None,
        role=role,
        address=(data.get("address") or "").strip() or None,
        password_hash=generate_password_hash(password),
    )
    db.session.add(account)
    db.session.commit()
    return jsonify({"ok": True, "id": account.id, "name": account.name}), 201


@app.route("/credit/create", methods=["POST"])
def create_credit_account():
    denied = require_role("admin", "manager", "account_officer")
    if denied:
        return denied
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "A JSON object is required"}), 400
    customer = (data.get("customer") or "").strip()
    if not customer:
        return jsonify({"ok": False, "error": "Customer name is required"}), 400
    opening_balance = parse_non_negative_whole_amount(data.get("opening_balance") or 0)
    if opening_balance is None:
        return jsonify({"ok": False, "error": "Opening balance must be a non-negative whole number"}), 400
    due_value = parse_due_date(data.get("due_date"))
    due_date_text = (due_value or datetime.now() + timedelta(days=30)).strftime("%d %b %Y")
    account = CreditAccount(
        company_id=current_company_id(),
        customer=customer,
        company=(data.get("company") or "").strip() or customer,
        phone=(data.get("phone") or "").strip() or "Not provided",
        taken=opening_balance,
        paid=0,
        balance=opening_balance,
        due_date=due_date_text,
    )
    account.status, account.status_label = credit_status_for_due_date(due_date_text)
    account.due_label = account.status_label
    db.session.add(account)
    db.session.commit()
    return jsonify({"ok": True, "id": account.id}), 201


@app.route("/sales-archives")
def sales_archives():
    db_receipt = ReceiptRecord.query.filter_by(company_id=current_company_id()).order_by(ReceiptRecord.id.desc()).all()
    receipts = []
    for receipt in db_receipt:
        try:
            details = json.loads(receipt.details) if receipt.details else []
        except (TypeError, json.JSONDecodeError):
            details = []
        receipts.append({
            "id": receipt.id,
            "customer": receipt.customer,
            "paid": receipt.paid,
            "owing": receipt.owing,
            "number": receipt.number,
            "date": receipt.date,
            "items": receipt.items,
            "mode": receipt.mode,
            "total": receipt.total,
            "status": receipt.status,
            "status_label": receipt.status_label,
            "created_by": receipt.created_by,
            "details": details,
        })

    for receipt in receipts:
        for key in ("total", "paid", "owing"):
            amount = receipt[key]
            receipt[f"{key}_display"] = f"{amount:,.2f}" if amount % 1 else f"{amount:,.0f}"

    return render_template(
        "sales_archives.html",
        date=datetime.now().strftime("%A, %d %B %Y"),
        active_route=request.path,
        receipts=receipts,
        receipt_count=len(receipts),
        paid_count=sum(1 for receipt in receipts if receipt["status"] == "paid"),
        unpaid_count=sum(1 for receipt in receipts if receipt["owing"] > 0),
        overdue_count=sum(1 for receipt in receipts if receipt["status"] == "overdue"),
        pending_count=sum(1 for receipt in receipts if receipt["status"] == "pending"),
        total_sales=f"{sum(receipt['total'] for receipt in receipts):,.2f}",
    )


@app.route("/receipt", methods=["GET", "POST"])
def write_receipt():
    company_id = current_company_id()
    if request.method == "POST":
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"ok": False, "error": "A JSON object is required"}), 400
        customer = (data.get("customer") or "").strip() or "Walk-in Customer"
        mode = (data.get("mode") or "").strip() or "Cash"

        raw_items = data.get("items")
        if raw_items in (None, ""):
            raw_items = 1
        items = parse_non_negative_whole_amount(raw_items)
        if items is None or items < 1:
            return jsonify({"ok": False, "error": "items must be a whole number of at least 1"}), 400

        total = parse_non_negative_whole_amount(data.get("total"))
        if total is None or total <= 0:
            return jsonify({"ok": False, "error": "Total must be a positive whole number"}), 400

        raw_paid = data.get("paid")
        if raw_paid in (None, ""):
            paid = total
        else:
            paid = parse_non_negative_whole_amount(raw_paid)
            if paid is None or paid > total:
                return jsonify({"ok": False, "error": "paid must be a whole number not greater than total"}), 400

        owing = total - paid
        submit_action = (data.get("submit_action") or "").strip()
        if submit_action == "send_for_confirmation":
            status = "pending"
            status_label = "Pending Confirmation"
        elif owing > 0:
            status = "credit"
            status_label = "Credit"
        else:
            status = "paid"
            status_label = "Paid"

        phone = (data.get("phone") or "").strip()
        customer_account = None
        customer_account_id = data.get("customer_account_id")
        if customer_account_id not in (None, ""):
            try:
                customer_account = CustomerAccount.query.filter_by(
                    id=int(customer_account_id), company_id=company_id
                ).first()
            except (TypeError, ValueError):
                customer_account = None
        if customer_account is None:
            customer_account = CustomerAccount.query.filter_by(company_id=company_id).filter(
                db.func.lower(CustomerAccount.name) == customer.lower()
            ).first()
        if customer != "Walk-in Customer" and customer_account is None:
            customer_account = CustomerAccount(
                company_id=company_id,
                name=customer,
                phone=phone or None,
                created_at=datetime.now().strftime("%d %b %Y"),
            )
            db.session.add(customer_account)
            db.session.flush()
        elif customer_account is not None and phone and not customer_account.phone:
            customer_account.phone = phone

        line_items = data.get("line_items")
        if not isinstance(line_items, list):
            line_items = []
        gift_metadata = {
            "is_gift": bool(data.get("is_gift")),
            "recipient_name": (data.get("recipient_name") or "").strip(),
            "gift_note": (data.get("gift_note") or "").strip(),
        }
        receipt_details = json.dumps(line_items, ensure_ascii=False)
        gift_metadata_json = json.dumps(gift_metadata, ensure_ascii=False)
        due_date_value = parse_due_date(data.get("due_date"))
        linked_account_id = None
        if owing > 0 and submit_action != "send_for_confirmation":
            if due_date_value is None:
                due_date_value = datetime.now() + timedelta(days=30)
            due_date_text = due_date_value.strftime("%d %b %Y")

            account = CreditAccount.query.filter_by(company_id=company_id).filter(
                db.func.lower(CreditAccount.customer) == customer.lower()
            ).first()
            if account is None:
                account = CreditAccount(
                    company_id=company_id,
                    customer=customer,
                    company=customer,
                    phone=phone or "Not provided",
                    taken=0,
                    paid=0,
                    balance=0,
                    due_date=due_date_text,
                )
                db.session.add(account)
                db.session.flush()

            account.taken += total
            account.paid += paid
            account.balance += owing
            account.due_date = due_date_text
            account.status, account.status_label = credit_status_for_due_date(due_date_text)
            account.due_label = account.status_label
            if phone:
                account.phone = phone
            linked_account_id = account.id

        next_num = next_receipt_number(company_id=company_id)
        receipt = ReceiptRecord(
            company_id=company_id,
            number=next_num,
            date=datetime.now().strftime("%d %b %Y"),
            items=items,
            mode=mode,
            total=total,
            paid=paid,
            owing=owing,
            status=status,
            status_label=status_label,
            customer=customer,
            credit_account_id=linked_account_id,
            customer_account_id=customer_account.id if customer_account else None,
            details=receipt_details,
            gift_metadata=gift_metadata_json,
            created_by=(data.get("created_by") or "").strip() or session.get("user_name") or None,
        )

        db.session.add(receipt)
        db.session.commit()

        return jsonify({
            "ok": True,
            "id": receipt.id,
            "number": receipt.number,
            "owing": receipt.owing,
            "status": receipt.status,
            "status_label": receipt.status_label,
        }), 201

    now = datetime.now()
    pricebook_items = PricebookItem.query.filter_by(company_id=company_id).order_by(PricebookItem.name.asc()).all()
    return render_template(
        "receipt.html",
        date=now.strftime("%A, %d %B %Y"),
        active_route=request.path,
        receipt_no=next_receipt_number(company_id=company_id),
        iso_date=now.date().isoformat(),
        display_date=now.strftime("%d %b %Y"),
        staff_accounts=UserAccount.query.filter_by(company_id=company_id).order_by(UserAccount.name.asc()).all(),
        customers=CustomerAccount.query.filter_by(company_id=company_id).order_by(CustomerAccount.name.asc()).all(),
        pricebook_items=[{
            "id": item.id,
            "name": item.name,
            "unit": item.unit,
            "price": item.price_raw,
        } for item in pricebook_items],
    )


@app.route("/receipt/<int:receipt_id>/confirmation", methods=["POST"])
def confirm_receipt(receipt_id):
    company_id = current_company_id()
    receipt = ReceiptRecord.query.filter_by(id=receipt_id, company_id=company_id).first_or_404()
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "A JSON object is required"}), 400

    action = (data.get("action") or "").strip()
    if action == "keep_pending":
        receipt.status = "pending"
        receipt.status_label = "Pending Confirmation"
        db.session.commit()
        return jsonify({"ok": True, "id": receipt.id, "status": receipt.status, "status_label": receipt.status_label}), 200

    if action not in ("issue", "paid"):
        return jsonify({"ok": False, "error": "Action must be 'issue', 'paid', or 'keep_pending'"}), 400

    if receipt.status != "pending":
        return jsonify({"ok": False, "error": "Already checked"}), 409
    prior_paid = receipt.paid
    prior_owing = receipt.owing

    if action == "paid":
        requested_paid = parse_non_negative_whole_amount(data.get("paid"))
        receipt.paid = receipt.total if requested_paid is None else min(requested_paid, receipt.total)
        receipt.owing = receipt.total - receipt.paid
        if receipt.paid >= receipt.total:
            receipt.status = "paid"
            receipt.status_label = "Paid"
        else:
            receipt.status = "credit"
            receipt.status_label = "Credit"
    else:
        receipt.status = "credit" if receipt.owing > 0 else "paid"
        receipt.status_label = "Credit" if receipt.owing > 0 else "Paid"

    if (action == "issue" or (action == "paid" and receipt.owing > 0)) and prior_owing > 0:
        account = CreditAccount.query.filter_by(company_id=company_id).filter(
            db.func.lower(CreditAccount.customer) == receipt.customer.lower()
        ).first()
        if account is None:
            due_date_text = (datetime.now() + timedelta(days=30)).strftime("%d %b %Y")
            account = CreditAccount(
                company_id=company_id,
                customer=receipt.customer,
                company=receipt.customer,
                phone="Not provided",
                taken=0,
                paid=0,
                balance=0,
                due_date=due_date_text,
            )
            db.session.add(account)
            db.session.flush()
        receipt.credit_account_id = account.id
        account.taken += receipt.total
        account.paid += max(0, receipt.paid - prior_paid)
        account.balance += receipt.owing
        account.status, account.status_label = credit_status_for_due_date(account.due_date)
        account.due_label = account.status_label

    db.session.commit()
    return jsonify({
        "ok": True,
        "id": receipt.id,
        "status": receipt.status,
        "status_label": receipt.status_label,
        "owing": receipt.owing,
    }), 200


if __name__ == "__main__":
    init_db()
    app.run(debug=os.environ.get("FLASK_DEBUG", "").lower() in ("1", "true", "yes"), use_reloader=False)