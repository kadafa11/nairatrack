from flask import Flask, render_template, request, redirect, url_for
import csv
import os
import json

app = Flask(__name__)

DATA_FILE = "transactions.csv"
BUDGET_FILE = "budgets.json"

def save_transaction(date, description, category, amount, trans_type):
    file_exists = os.path.exists(DATA_FILE)
    with open(DATA_FILE, "a", newline="", encoding="utf-8") as f:
        fieldnames = ["date", "description", "category", "amount", "type"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow({
            "date": date,
            "description": description,
            "category": category,
            "amount": amount,
            "type": trans_type
        })

def load_transactions():
    if not os.path.exists(DATA_FILE):
        return []
    transactions = []
    with open(DATA_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["amount"] = float(row["amount"])
            transactions.append(row)
    return transactions

def get_summary(transactions):
    from collections import defaultdict
    total_income = sum(t["amount"] for t in transactions if t["type"] == "income")
    total_expense = sum(t["amount"] for t in transactions if t["type"] == "expense")
    balance = total_income - total_expense

    monthly = defaultdict(lambda: {"income": 0, "expense": 0})
    for t in transactions:
        month = t["date"][:7]
        monthly[month][t["type"]] += t["amount"]

    sorted_months = sorted(monthly.keys())[-6:]
    monthly_chart = {m: monthly[m] for m in sorted_months}

    return {
        "total_income": total_income,
        "total_expense": total_expense,
        "balance": balance,
        "monthly_chart": monthly_chart
    }

def load_budgets():
    if not os.path.exists(BUDGET_FILE):
        return {}
    with open(BUDGET_FILE) as f:
        return json.load(f)

def save_budgets(budgets):
    with open(BUDGET_FILE, "w") as f:
        json.dump(budgets, f)

def get_budget_status(transactions, budgets):
    from datetime import datetime
    now = datetime.now()
    current_month = f"{now.year}-{now.month:02d}"
    spent_by_cat = {}
    for t in transactions:
        if t["type"] == "expense" and t["date"].startswith(current_month):
            cat = t["category"]
            spent_by_cat[cat] = spent_by_cat.get(cat, 0) + t["amount"]
    status = {}
    for cat, limit in budgets.items():
        spent = spent_by_cat.get(cat, 0)
        pct = round((spent / limit * 100), 1) if limit > 0 else 0
        status[cat] = {"limit": limit, "spent": spent, "pct": pct}
    return status

@app.route("/")
def index():
    transactions = load_transactions()
    summary = get_summary(transactions)
    budgets = load_budgets()
    budget_status = get_budget_status(transactions, budgets)
    return render_template("index.html",
                           transactions=transactions,
                           summary=summary,
                           budget_status=budget_status)

@app.route("/add", methods=["POST"])
def add():
    date = request.form.get("date")
    description = request.form.get("description")
    category = request.form.get("category")
    amount = request.form.get("amount")
    trans_type = request.form.get("type")
    save_transaction(date, description, category, amount, trans_type)
    return redirect(url_for("index"))

@app.route("/set-budget", methods=["POST"])
def set_budget():
    budgets = load_budgets()
    category = request.form.get("category")
    amount = float(request.form.get("amount", 0))
    if category and amount > 0:
        budgets[category] = amount
    save_budgets(budgets)
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)