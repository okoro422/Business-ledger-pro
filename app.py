from datetime import datetime
from flask import Flask, render_template, request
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


@app.route("/credit")
def credit_book():
    accounts = [
        {
            "customer": "Musa Beauty Store",
            "company": "Musa Beauty Store, Monday Market",
            "phone": "0803 412 7788",
            "taken": 2940000,
            "paid": 700000,
            "balance": 2240000,
            "due_date": "01 Dec 2026",
            "due_label": "6 days overdue",
            "status": "overdue",
            "status_label": "Overdue",
        },
        {
            "customer": "Aisha Glow Cosmetics",
            "company": "Aisha Glow Cosmetics",
            "phone": "0807 250 1183",
            "taken": 738000,
            "paid": 0,
            "balance": 738000,
            "due_date": "23 Nov 2026",
            "due_label": "14 days overdue",
            "status": "overdue",
            "status_label": "Overdue",
        },
        {
            "customer": "Mairi Beauty Supplies",
            "company": "Mairi Beauty Supplies, Customs",
            "phone": "0815 338 6640",
            "taken": 602000,
            "paid": 300000,
            "balance": 302000,
            "due_date": "06 Dec 2026",
            "due_label": "1 day overdue",
            "status": "overdue",
            "status_label": "Overdue",
        },
        {
            "customer": "Bama Beauty Lounge",
            "company": "Bama Beauty Lounge",
            "phone": "0809 774 3302",
            "taken": 1048600,
            "paid": 0,
            "balance": 1048600,
            "due_date": "12 Dec 2026",
            "due_label": "in 5 days",
            "status": "soon",
            "status_label": "Due Soon",
        },
        {
            "customer": "Zainab Beauty Studio",
            "company": "Zainab Beauty Studio, Gwange",
            "phone": "0806 120 4491",
            "taken": 1128000,
            "paid": 280000,
            "balance": 848000,
            "due_date": "12 Dec 2026",
            "due_label": "in 5 days",
            "status": "soon",
            "status_label": "Due Soon",
        },
        {
            "customer": "Lawan Beauty Mart",
            "company": "Lawan Beauty Mart",
            "phone": "0802 566 9017",
            "taken": 2200000,
            "paid": 650000,
            "balance": 1550000,
            "due_date": "16 Dec 2026",
            "due_label": "in 9 days",
            "status": "current",
            "status_label": "Current",
        },
        {
            "customer": "Gombe Glow Cosmetics",
            "company": "Gombe Glow Cosmetics",
            "phone": "0812 903 5521",
            "taken": 1818000,
            "paid": 1009000,
            "balance": 809000,
            "due_date": "20 Dec 2026",
            "due_label": "in 13 days",
            "status": "current",
            "status_label": "Current",
        },
    ]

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


@app.route("/sales-archives")
def sales_archives():
    receipts = [
        {"number": "RCT-2416", "date": "07 Dec 2026", "customer": "Musa Beauty Store", "items": 2, "mode": "Credit / On Account", "total": 1960000, "paid": 0, "owing": 1960000, "status": "credit", "status_label": "Credit"},
        {"number": "RCT-2415", "date": "07 Dec 2026", "customer": "Mairi Beauty Supplies", "items": 2, "mode": "Bank Transfer", "total": 189952.5, "paid": 189952.5, "owing": 0, "status": "paid", "status_label": "Paid"},
        {"number": "RCT-2414", "date": "07 Dec 2026", "customer": "Walk-in Customer", "items": 2, "mode": "Cash", "total": 108000, "paid": 108000, "owing": 0, "status": "paid", "status_label": "Paid"},
        {"number": "RCT-2413", "date": "06 Dec 2026", "customer": "Gombe Glow Cosmetics", "items": 2, "mode": "Credit / On Account", "total": 1818000, "paid": 1009000, "owing": 809000, "status": "part-paid", "status_label": "Part-paid"},
        {"number": "RCT-2412", "date": "06 Dec 2026", "customer": "Walk-in Customer", "items": 2, "mode": "POS", "total": 78200, "paid": 78200, "owing": 0, "status": "paid", "status_label": "Paid"},
        {"number": "RCT-2411", "date": "05 Dec 2026", "customer": "Bama Beauty Lounge", "items": 3, "mode": "Credit / On Account", "total": 1048600, "paid": 0, "owing": 1048600, "status": "credit", "status_label": "Credit"},
        {"number": "RCT-2410", "date": "04 Dec 2026", "customer": "Walk-in Customer", "items": 2, "mode": "Cash", "total": 123000, "paid": 123000, "owing": 0, "status": "paid", "status_label": "Paid"},
        {"number": "RCT-2409", "date": "02 Dec 2026", "customer": "Zainab Beauty Studio", "items": 2, "mode": "Credit / On Account", "total": 1128000, "paid": 280000, "owing": 848000, "status": "part-paid", "status_label": "Part-paid"},
        {"number": "RCT-2408", "date": "01 Dec 2026", "customer": "Walk-in Customer", "items": 2, "mode": "Cash", "total": 73600, "paid": 73600, "owing": 0, "status": "paid", "status_label": "Paid"},
        {"number": "RCT-2407", "date": "29 Nov 2026", "customer": "Gombe Glow Cosmetics", "items": 1, "mode": "Bank Transfer", "total": 253700, "paid": 253700, "owing": 0, "status": "paid", "status_label": "Paid"},
        {"number": "RCT-2406", "date": "28 Nov 2026", "customer": "Zainab Beauty Studio", "items": 1, "mode": "POS", "total": 21600, "paid": 21600, "owing": 0, "status": "paid", "status_label": "Paid"},
        {"number": "RCT-2405", "date": "25 Nov 2026", "customer": "Lawan Beauty Mart", "items": 3, "mode": "Credit / On Account", "total": 2200000, "paid": 650000, "owing": 1550000, "status": "part-paid", "status_label": "Part-paid"},
        {"number": "RCT-2404", "date": "22 Nov 2026", "customer": "Mairi Beauty Supplies", "items": 1, "mode": "Credit / On Account", "total": 602000, "paid": 300000, "owing": 302000, "status": "overdue", "status_label": "Overdue"},
        {"number": "RCT-2403", "date": "17 Nov 2026", "customer": "Musa Beauty Store", "items": 1, "mode": "Credit / On Account", "total": 980000, "paid": 700000, "owing": 280000, "status": "overdue", "status_label": "Overdue"},
        {"number": "RCT-2402", "date": "09 Nov 2026", "customer": "Aisha Glow Cosmetics", "items": 2, "mode": "Credit / On Account", "total": 738000, "paid": 0, "owing": 738000, "status": "overdue", "status_label": "Overdue"},
        {"number": "RCT-2401", "date": "07 Nov 2026", "customer": "Walk-in Customer", "items": 2, "mode": "Cash", "total": 46800, "paid": 46800, "owing": 0, "status": "paid", "status_label": "Paid"},
    ]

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