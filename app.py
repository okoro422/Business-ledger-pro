from datetime import datetime
from decimal import Decimal, InvalidOperation
from flask import Flask, jsonify, render_template, request
import os 
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "bizledger.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)
class PricebookItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    sku = db.Column(db.String(60), nullable=False, default="_")
    category = db.Column(db.String(80), nullable=False, default="General")
    unit = db.Column(db.String(40), nullable=False, default="piece")
    cost_raw = db.Column(db.Integer, nullable=False, default=0)
    price_raw = db.Column(db.Integer, nullable=False, default=0)
    updated_at = db.Column(db.String(30), nullable=False, default="09 Dec 2026")
    def __repr__(self):
        return f"<PricebookItem - {self.name} {self.sku}>"

class CreditAccount(db.Model):
    id = db.Column(db.Integer, primary_key=True)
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
    paid = db.Column(db.Integer, nullable=False)
    balance = db.Column(db.Integer, nullable=False)
    due_label = db.Column(db.String(40), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    status_label = db.Column(db.String(20), nullable=False)

class ReceiptRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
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
    def __repr__(self):
        return f"<ReceiptRecord - {self.customer} {self.number}>"

def parse_non_negative_whole_amount(value):
    try:
        amount = Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not amount.is_finite() or amount < 0 or amount != amount.to_integral_value():
        return None
    return int(amount)

def init_db():
    with app.app_context():
        db.create_all()
        if PricebookItem.query.count() == 0:
            item = PricebookItem(name="Vitamin C Brightening Serum (30ml)", 
                             sku="COS-001", 
                             category="Skin Care", 
                             unit="Bottle",
                             cost_raw=7800,
                             price_raw=10500, 
                             updated_at="08 Dec 2026"
                             )

            db.session.add(item)
            db.session.commit()

        if ReceiptRecord.query.count() == 0:
            r1 = ReceiptRecord(
                number="RCT-234",
                date="17 DEC 2026",
                customer="Amed bola",
                items=1,
                mode="cash",
                total=99000,
                paid=85000,
                owing=14000,
                status="overdue",
                status_label="credit",
            )
            db.session.add(r1)
            db.session.commit()  

@app.context_processor
def inject_sidebar_counts():
    return {
        "sidebar_credit_count": CreditAccount.query.count(),
        "sidebar_receipt_count": ReceiptRecord.query.count(),
    }

@app.route("/")
@app.route("/dashboard")
def home():
    todays_date = datetime.now().strftime("%A, %d %B %Y")

    daily_sales = [
        95000,
        120000,
        110000,
        145000,
        160000,
        130000,
        175000,
        155000,
        190000,
        140000,
        210000,
        185000,
        205000,
        225000,
    ]
    trend_labels = ["24", "25", "26", "27", "28", "29", "30", "01", "02", "03", "04", "05", "06", "07"]

    max_sale = max(daily_sales)
    count = len(daily_sales)
    chart_width = 420
    baseline_y = 122
    max_bar_height = 102
    min_bar_height = 10

    slot_width = chart_width / count
    gap = 6
    bar_width = max(6.0, slot_width - gap)

    trend_bars = []
    for i, amount in enumerate(daily_sales):
        if max_sale == 0:
            bar_h = min_bar_height
        else:
            bar_h = max(min_bar_height, (amount / max_sale) * max_bar_height)
        x = i * slot_width + (gap / 2)
        y = baseline_y - bar_h
        trend_bars.append({
            "x": round(x, 1),
            "y": round(y, 1),
            "width": round(bar_width, 1),
            "height": round(bar_h, 1),
        })

    recent_activities = [
        {
            "date": "09 Dec 2026",
            "entry": "Receipt #RCT-1048 · Walk-in Customer",
            "account": "Cash Drawer",
            "entry_type": "Receipt",
            "amount": "₦145,000.00",
            "status": "paid",
        },
        {
            "date": "09 Dec 2026",
            "entry": "Musa Beauty Store · Ref #CR-309",
            "account": "Bank Transfer",
            "entry_type": "Credit Payment",
            "amount": "₦250,000.00",
            "status": "paid",
        },
        {
            "date": "09 Dec 2026",
            "entry": "Receipt #RCT-1047 · Amina Garba",
            "account": "Credit Ledger",
            "entry_type": "Credit Sale",
            "amount": "₦380,000.00",
            "status": "credit",
        },
        {
            "date": "07 Dec 2026",
            "entry": "Bama Beauty Lounge · Due 2 days ago",
            "account": "Account Office",
            "entry_type": "Overdue",
            "amount": "₦520,000.00",
            "status": "overdue",
        },
    ]

    return render_template(
        "index.html",
        date=todays_date,
        active_route=request.path,
        total_receipts="2,257,952.50",
        receipts_count=3,
        total_credit_payments="7,535,600.00",
        debtors_count="7",
        overdue_credit="1,320,000.00",
        total_items=6,
        categories_count="6",
        daily_sales_change="12",
        daily_credit_change="4",
        daily_catalog_change="2",
        cash_received="297,952.00",
        on_credit="1,960,000.00",
        peak_sale=f"{max_sale:,}.00",
        trend_bars=trend_bars,
        trend_labels=trend_labels,
        debtors=[
            {"name": "Musa Beauty Store", "amount": "2,240,000.00", "status": "Overdue", "type": "overdue"},
            {"name": "Lawan Beauty Mart", "amount": "1,550,000.00", "status": "Current", "type": "current"},
            {"name": "Bama Beauty Lounge", "amount": "1,048,600.00", "status": "Due Soon", "type": "soon"},
            {"name": "Zainab Beauty Studio", "amount": "848,000.00", "status": "Due Soon", "type": "soon"},
            {"name": "Gombe Glow Cosmetics", "amount": "809,000.00", "status": "Current", "type": "current"},
        ],
        recent_activities=recent_activities,
    )


@app.route("/pricebook")
def pricebook():
    todays_date = datetime.now().strftime("%A, %d %B %Y")
    items = PricebookItem.query.all()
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
    db.session.delete(PricebookItem.query.get_or_404(item_id))
    db.session.commit()
    return ("", 204)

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

    updated_at = datetime.now().strftime("%d %b %Y")
    new_item = PricebookItem(name=name, sku=sku, category=category, unit=unit, cost_raw=cost_raw, price_raw=price_raw, updated_at=updated_at)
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
        "updated_at": new_item.updated_at,
    }), 201


@app.route("/credit")
def credit_book():
    db_accounts = CreditAccount.query.all()
    undo_account_ids = {
        account_id for (account_id,) in CreditPaymentUndo.query.with_entities(CreditPaymentUndo.account_id).all()
    }
    accounts = []
    for acct in db_accounts:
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
    acct = CreditAccount.query.get_or_404(account_id)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "error": "A JSON object is required"}), 400

    action = data.get("action")
    undo = CreditPaymentUndo.query.get(acct.id)
    if action == "mark-paid":
        if acct.balance <= 0:
            return jsonify({"ok": False, "error": "This account has no outstanding balance"}), 409
        if undo:
            return jsonify({"ok": False, "error": "This payment is already marked for undo"}), 409
        undo = CreditPaymentUndo(
            account_id=acct.id,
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


@app.route("/sales-archives")
def sales_archives():
    db_receipt = ReceiptRecord.query.order_by(ReceiptRecord.id.desc()).all()
    receipts = []
    for receipt in db_receipt:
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
            "status_label": receipt.status_label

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
        total_sales=f"{sum(receipt['total'] for receipt in receipts):,.2f}",
    )


@app.route("/receipt")
def write_receipt():
    now = datetime.now()
    return render_template(
        "receipt.html",
        date=now.strftime("%A, %d %B %Y"),
        active_route=request.path,
        receipt_no="RCT-2417",
        iso_date=now.date().isoformat(),
        display_date=now.strftime("%d %b %Y"),
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True, use_reloader=False)