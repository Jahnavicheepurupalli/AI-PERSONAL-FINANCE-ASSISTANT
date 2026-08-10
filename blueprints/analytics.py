from flask import Blueprint, render_template, session, redirect, url_for, jsonify
from models import db, Transaction, Budget, User, SavingsGoal
import datetime

analytics_bp = Blueprint('analytics', __name__)

@analytics_bp.route("/analytics")
def analytics():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))

    transactions = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.date.desc()).all()
    budgets = Budget.query.filter_by(user_id=user.id).all()

    budget_dict = {b.category: b.amount for b in budgets}
    current_month = datetime.datetime.now().strftime("%Y-%m")
    
    category_spending = {}
    for t in transactions:
        if t.type == "Expense" and t.date.startswith(current_month):
            category_spending[t.category] = category_spending.get(t.category, 0) + t.amount
            
    budget_alerts = []
    for category, limit in budget_dict.items():
        spent = category_spending.get(category, 0)
        if spent > limit:
            budget_alerts.append({"category": category, "limit": limit, "spent": spent})

    income = sum(t.amount for t in transactions if t.type == "Income")
    expenses = sum(t.amount for t in transactions if t.type == "Expense")
    balance = income - expenses

    # Monthly Summary Logic
    monthly_summary = {}
    for t in transactions:
        month = t.date[:7] # YYYY-MM
        if month not in monthly_summary:
            monthly_summary[month] = {"income": 0, "expense": 0}
        if t.type == "Income":
            monthly_summary[month]["income"] += t.amount
        else:
            monthly_summary[month]["expense"] += t.amount

    for m in monthly_summary:
        monthly_summary[m]["balance"] = monthly_summary[m]["income"] - monthly_summary[m]["expense"]

    sorted_months = sorted(monthly_summary.keys(), reverse=True)
    monthly_data = [{"month": m, **monthly_summary[m]} for m in sorted_months]

    return render_template(
        "analytics.html",
        income=income,
        expenses=expenses,
        balance=balance,
        budget_alerts=budget_alerts,
        monthly_data=monthly_data
    )

# API - Category spending distribution
@analytics_bp.route("/api/chart-data")
def chart_data():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    results = db.session.query(
        Transaction.category, db.func.sum(Transaction.amount)
    ).filter(
        Transaction.user_id == session["user_id"], Transaction.type == 'Expense'
    ).group_by(Transaction.category).all()

    labels = [row[0] for row in results]
    values = [row[1] for row in results]

    return jsonify({"labels": labels, "values": values})

# API - Monthly spending trend
@analytics_bp.route("/api/monthly-chart-data")
def monthly_chart_data():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    results = db.session.query(
        db.func.substr(Transaction.date, 1, 7).label('month'), db.func.sum(Transaction.amount)
    ).filter(
        Transaction.user_id == session["user_id"], Transaction.type == 'Expense'
    ).group_by('month').order_by('month').all()

    labels = [row[0] for row in results]
    values = [row[1] for row in results]

    return jsonify({"labels": labels, "values": values})

# API - Savings Trend data
@analytics_bp.route("/api/savings-trend-data")
def savings_trend_data():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    # Get savings goal accumulations
    goals = SavingsGoal.query.filter_by(user_id=session["user_id"]).all()
    labels = [g.name for g in goals]
    current = [g.current_amount for g in goals]
    target = [g.target_amount for g in goals]
    
    return jsonify({
        "labels": labels,
        "current": current,
        "target": target
    })

# API - Income vs Expense comparison trend
@analytics_bp.route("/api/income-vs-expense-data")
def income_vs_expense_data():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    results = db.session.query(
        db.func.substr(Transaction.date, 1, 7).label('month'),
        db.func.sum(db.case((Transaction.type == 'Income', Transaction.amount), else_=0)).label('income'),
        db.func.sum(db.case((Transaction.type == 'Expense', Transaction.amount), else_=0)).label('expense')
    ).filter(
        Transaction.user_id == session["user_id"]
    ).group_by('month').order_by('month').all()
    
    labels = [row[0] for row in results]
    income = [row[1] for row in results]
    expense = [row[2] for row in results]
    
    return jsonify({
        "labels": labels,
        "income": income,
        "expense": expense
    })
