from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from models import db, User, SavingsGoal, RecurringBill, Transaction
import datetime
import calendar as pycalendar

recurring_bp = Blueprint('recurring', __name__)

# ---------------- SAVINGS GOALS ----------------
@recurring_bp.route("/savings-goals", methods=["GET", "POST"])
def savings_goals():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))
        
    if request.method == "POST":
        action = request.form.get("action")
        if action == "create":
            name = request.form.get("name")
            target_amount = float(request.form.get("target_amount", 0))
            target_date = request.form.get("target_date")
            new_goal = SavingsGoal(
                user_id=user.id,
                name=name,
                target_amount=target_amount,
                current_amount=0.0,
                target_date=target_date
            )
            db.session.add(new_goal)
            db.session.commit()
            flash("Savings goal created successfully!", "success")
        elif action == "fund":
            goal_id = int(request.form.get("goal_id"))
            amount = float(request.form.get("amount", 0))
            goal = SavingsGoal.query.filter_by(id=goal_id, user_id=user.id).first()
            if goal:
                goal.current_amount += amount
                db.session.commit()
                flash(f"Contributed ₹{amount:.2f} to savings goal!", "success")
        elif action == "delete":
            goal_id = int(request.form.get("goal_id"))
            goal = SavingsGoal.query.filter_by(id=goal_id, user_id=user.id).first()
            if goal:
                db.session.delete(goal)
                db.session.commit()
                flash("Savings goal removed.", "success")
            
    goals = SavingsGoal.query.filter_by(user_id=user.id).order_by(SavingsGoal.target_date.asc()).all()
    return render_template("savings_goals.html", goals=goals)

# ---------------- REGULAR PAYMENTS ----------------
@recurring_bp.route("/regular-payments", methods=["GET", "POST"])
def regular_payments():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))
    
    if request.method == "POST":
        action = request.form.get("action")
        if action == "create":
            title = request.form.get("title")
            amount = float(request.form.get("amount", 0))
            frequency = request.form.get("frequency", "monthly")
            due_date = request.form.get("due_date")
            is_sub = int(request.form.get("is_subscription", 0))
            
            new_bill = RecurringBill(
                user_id=user.id,
                title=title,
                amount=amount,
                frequency=frequency,
                due_date=due_date,
                is_subscription=is_sub
            )
            db.session.add(new_bill)
            db.session.commit()
            flash("Upcoming bill reminder set!", "success")
        elif action == "pay":
            bill_id = int(request.form.get("bill_id"))
            bill = RecurringBill.query.filter_by(id=bill_id, user_id=user.id).first()
            if bill:
                date_str = datetime.date.today().strftime("%Y-%m-%d")
                category = "Bills" if not bill.is_subscription else "Subscriptions"
                
                # Log transaction
                new_t = Transaction(
                    user_id=user.id,
                    type="Expense",
                    category=category,
                    amount=bill.amount,
                    date=date_str
                )
                db.session.add(new_t)
                
                # Update next due date
                due_date_obj = datetime.datetime.strptime(bill.due_date, "%Y-%m-%d").date()
                if bill.frequency == "weekly":
                    next_due = due_date_obj + datetime.timedelta(days=7)
                elif bill.frequency == "yearly":
                    next_due = due_date_obj.replace(year=due_date_obj.year + 1)
                else: # monthly
                    month_days = pycalendar.monthrange(due_date_obj.year, due_date_obj.month)[1]
                    next_due = due_date_obj + datetime.timedelta(days=month_days)
                    
                bill.due_date = next_due.strftime("%Y-%m-%d")
                db.session.commit()
                flash(f"Paid ₹{bill.amount:.2f} for {bill.title}. Logged in transactions history.", "success")
        elif action == "delete":
            bill_id = int(request.form.get("bill_id"))
            bill = RecurringBill.query.filter_by(id=bill_id, user_id=user.id).first()
            if bill:
                db.session.delete(bill)
                db.session.commit()
                flash("Reminder removed.", "success")

    # Smart automatic subscription detection based on transaction pattern history
    detected_subscriptions = db.session.query(
        Transaction.category, Transaction.amount, db.func.count(Transaction.id)
    ).filter(
        Transaction.user_id == user.id, Transaction.type == 'Expense'
    ).group_by(
        Transaction.category, Transaction.amount
    ).having(
        db.func.count(Transaction.id) >= 2
    ).all()
    
    detected_subs_list = [{"category": row[0], "avg_amount": row[1], "count": row[2]} for row in detected_subscriptions]
    
    next_month_date = (datetime.date.today() + datetime.timedelta(days=30)).strftime("%Y-%m-%d")
    bills_list = RecurringBill.query.filter_by(user_id=user.id).order_by(RecurringBill.due_date.asc()).all()
    
    return render_template(
        "regular_payments.html",
        bills=bills_list,
        detected_subscriptions=detected_subs_list,
        next_month_date=next_month_date
    )

# ---------------- CALENDAR ----------------
@recurring_bp.route("/calendar")
def calendar():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))
        
    transactions = Transaction.query.filter_by(user_id=user.id).all()
    bills = RecurringBill.query.filter_by(user_id=user.id).all()
    goals = SavingsGoal.query.filter_by(user_id=user.id).all()
    
    return render_template(
        "calendar.html", 
        transactions=[{"type": t.type, "category": t.category, "amount": t.amount, "date": t.date} for t in transactions], 
        bills=[{"title": b.title, "amount": b.amount, "frequency": b.frequency, "due_date": b.due_date, "status": b.status, "is_subscription": b.is_subscription} for b in bills], 
        goals=[{"name": g.name, "target_amount": g.target_amount, "target_date": g.target_date} for g in goals]
    )
