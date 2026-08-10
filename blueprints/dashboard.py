from flask import Blueprint, render_template, redirect, url_for, session, request, flash
from models import db, User, Transaction, Budget, SavingsGoal, RecurringBill
import datetime

dashboard_bp = Blueprint('dashboard', __name__)

def calculate_health_score(income, expenses, budget_dict, category_spending, balance):
    if income == 0 and expenses == 0:
        return 70, "Your wallet is currently initialized. Add transactions to audit your health score!"
        
    score = 0
    if income > 0:
        saving_rate = ((income - expenses) / income) * 100
        if saving_rate >= 20:
            score += 40
        elif saving_rate > 0:
            score += int(saving_rate * 2)
    
    total_budget = sum(budget_dict.values())
    if total_budget > 0:
        overspent = 0
        for cat, limit in budget_dict.items():
            spent = category_spending.get(cat, 0)
            if spent > limit:
                overspent += (spent - limit)
        compliance = max(0, 1 - (overspent / total_budget))
        score += int(compliance * 40)
    else:
        score += 30
        
    if expenses > 0:
        buffer = balance / expenses
        if buffer >= 3:
            score += 20
        elif buffer > 0:
            score += int(buffer * 6.6)
    else:
        score += 15
        
    score = min(100, max(0, score))
    
    if score >= 80:
        advice = "Excellent financial standing! You maintain high liquidity, great budget discipline, and solid saving ratios."
    elif score >= 50:
        advice = "Fair standing. Consider trimming variable expense categories and setting stricter monthly budgets."
    else:
        advice = "Critical alert. Your monthly expenditures exceed safe limits. Review your active budgets and cut down on subscriptions."
        
    return score, advice

@dashboard_bp.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))

    transactions = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.date.desc()).all()
    budgets = Budget.query.filter_by(user_id=user.id).all()
    savings_goals_list = SavingsGoal.query.filter_by(user_id=user.id).order_by(SavingsGoal.target_date.asc()).limit(3).all()
    upcoming_bills_list = RecurringBill.query.filter_by(user_id=user.id, status='unpaid').order_by(RecurringBill.due_date.asc()).limit(3).all()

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

    total_monthly_budget = sum(budget_dict.values())
    total_spent_this_month = sum(amt for cat, amt in category_spending.items())
    
    if total_monthly_budget > 0:
        budget_used_percent = (total_spent_this_month / total_monthly_budget) * 100
    else:
        budget_used_percent = 0

    health_score, health_advice = calculate_health_score(income, expenses, budget_dict, category_spending, balance)

    financial_status = "Healthy"
    financial_message = "Your finances look stable this month. You're well within your budget boundaries!"
    
    if budget_alerts:
        financial_status = "Danger"
        financial_message = f"Attention: You have exceeded your budget in {len(budget_alerts)} key areas. Consider trimming expenses."
    elif budget_used_percent > 85:
        financial_status = "Warning"
        financial_message = f"Warning: You've consumed {budget_used_percent:.0f}% of your monthly budget. Slow down."
    elif balance < 0:
        financial_status = "Danger"
        financial_message = "Critical: Your overall expenses are higher than your income. Adjust your budget."

    timeline_events = []
    for t in transactions[:3]:
        timeline_events.append({
            "icon": "arrow-up-right" if t.type == "Expense" else "arrow-down-left",
            "color": "var(--accent-rose)" if t.type == "Expense" else "var(--accent-emerald)",
            "title": f"Logged {t.type} of ₹{t.amount:.2f}",
            "desc": f"Category: {t.category} | {t.date}"
        })
    for cat, limit in budget_dict.items():
        timeline_events.append({
            "icon": "sliders",
            "color": "var(--accent-primary)",
            "title": f"Established {cat} budget",
            "desc": f"Spending limit set to ₹{limit:.2f}"
        })
    for g in savings_goals_list:
        timeline_events.append({
            "icon": "target",
            "color": "var(--accent-purple)",
            "title": f"Created goal: {g.name}",
            "desc": f"Milestone target of ₹{g.target_amount:.2f} due by {g.target_date}"
        })

    # Calculate current and last month trend metrics
    today = datetime.date.today()
    current_month_str = today.strftime("%Y-%m")
    
    first_day_current_month = today.replace(day=1)
    last_day_last_month = first_day_current_month - datetime.timedelta(days=1)
    last_month_str = last_day_last_month.strftime("%Y-%m")
    
    income_curr = sum(t.amount for t in transactions if t.type == "Income" and t.date.startswith(current_month_str))
    expense_curr = sum(t.amount for t in transactions if t.type == "Expense" and t.date.startswith(current_month_str))
    savings_curr = income_curr - expense_curr
    
    income_last = sum(t.amount for t in transactions if t.type == "Income" and t.date.startswith(last_month_str))
    expense_last = sum(t.amount for t in transactions if t.type == "Expense" and t.date.startswith(last_month_str))
    savings_last = income_last - expense_last
    
    income_growth = ((income_curr - income_last) / income_last * 100) if income_last > 0 else (100.0 if income_curr > 0 else 0.0)
    expense_growth = ((expense_curr - expense_last) / expense_last * 100) if expense_last > 0 else (100.0 if expense_curr > 0 else 0.0)
    savings_growth = ((savings_curr - savings_last) / savings_last * 100) if savings_last > 0 else (100.0 if savings_curr > 0 else 0.0)

    # Render dashboard.html compatibility with SQLAlchemy models
    return render_template(
        "dashboard.html",
        income_curr=income_curr,
        expense_curr=expense_curr,
        savings_curr=savings_curr,
        income_growth=income_growth,
        expense_growth=expense_growth,
        savings_growth=savings_growth,
        balance=balance,
        income=income,
        expenses=expenses,
        transactions=transactions[:5],
        budget_alerts=budget_alerts,
        budgets=budget_dict,
        category_spending=category_spending,
        total_monthly_budget=total_monthly_budget,
        total_spent_this_month=total_spent_this_month,
        budget_used_percent=budget_used_percent,
        financial_status=financial_status,
        financial_message=financial_message,
        health_score=health_score,
        health_advice=health_advice,
        savings_goals=savings_goals_list,
        upcoming_bills=upcoming_bills_list,
        timeline_events=timeline_events[:5]
    )

@dashboard_bp.route("/onboarding", methods=["GET", "POST"])
def onboarding():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if user.has_onboarded:
        return redirect(url_for("dashboard.dashboard"))
        
    if request.method == "POST":
        starting_balance = float(request.form.get("starting_balance", 0))
        
        if starting_balance > 0:
            today = datetime.datetime.now().strftime("%Y-%m-%d")
            starting_transaction = Transaction(
                user_id=user.id,
                type='Income',
                category='Starting Balance',
                amount=starting_balance,
                date=today
            )
            db.session.add(starting_transaction)
            
        for key, value in request.form.items():
            if key.startswith("budget_") and value:
                category = key.replace("budget_", "").capitalize()
                try:
                    amount = float(value)
                    if amount > 0:
                        budget = Budget.query.filter_by(user_id=user.id, category=category).first()
                        if budget:
                            budget.amount = amount
                        else:
                            new_budget = Budget(user_id=user.id, category=category, amount=amount)
                            db.session.add(new_budget)
                except ValueError:
                    pass
                    
        user.has_onboarded = 1
        db.session.commit()
        
        flash("Onboarding completed! Welcome to WealthFlow AI.", "success")
        return redirect(url_for("dashboard.dashboard"))
        
    return render_template("onboarding.html")

@dashboard_bp.route("/set-budget", methods=["POST"])
def set_budget():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))
        
    category = request.form.get("category", "").strip().capitalize()
    try:
        amount = float(request.form.get("amount", 0))
    except ValueError:
        flash("Invalid budget amount.", "error")
        return redirect(url_for("dashboard.dashboard"))
        
    if not category:
        flash("Category is required.", "error")
        return redirect(url_for("dashboard.dashboard"))
        
    if amount < 0:
        flash("Budget amount cannot be negative.", "error")
        return redirect(url_for("dashboard.dashboard"))
        
    budget = Budget.query.filter_by(user_id=user.id, category=category).first()
    if budget:
        budget.amount = amount
        flash(f"Updated budget for {category} to ₹{amount:.2f}.", "success")
    else:
        new_budget = Budget(user_id=user.id, category=category, amount=amount)
        db.session.add(new_budget)
        flash(f"Created budget for {category} of ₹{amount:.2f}.", "success")
        
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        flash("Failed to update budget.", "error")
        
    return redirect(url_for("dashboard.dashboard"))

