from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify, Response
from models import db, Transaction, User, CategorizationLearning, Budget
import csv
import io
import re

transactions_bp = Blueprint('transactions', __name__)

# Core Categories list mapping descriptions to categories
CATEGORY_KEYWORDS = {
    'food': 'Food', 'restaurant': 'Food', 'cafe': 'Food', 'grocery': 'Food', 'supermarket': 'Food', 'dinner': 'Food', 'lunch': 'Food',
    'uber': 'Transport', 'lyft': 'Transport', 'metro': 'Transport', 'cab': 'Transport', 'petrol': 'Transport', 'gas': 'Transport', 'train': 'Transport',
    'netflix': 'Subscriptions', 'spotify': 'Subscriptions', 'youtube': 'Subscriptions', 'amazon prime': 'Subscriptions',
    'salary': 'Salary', 'freelance': 'Salary', 'dividend': 'Salary',
    'rent': 'Bills', 'electricity': 'Bills', 'water': 'Bills', 'wifi': 'Bills', 'mobile': 'Bills',
    'doctor': 'Healthcare', 'pharmacy': 'Healthcare', 'medicine': 'Healthcare', 'hospital': 'Healthcare',
    'movie': 'Entertainment', 'game': 'Entertainment', 'concert': 'Entertainment'
}

def predict_category(user_id, description):
    desc_clean = description.strip().lower()
    
    # 1. Check user learning corrections
    learned = CategorizationLearning.query.filter_by(user_id=user_id, description=desc_clean).first()
    if learned:
        return learned.corrected_category
        
    # 2. Check keyword matching rules
    for keyword, category in CATEGORY_KEYWORDS.items():
        if keyword in desc_clean:
            return category
            
    # 3. Default fallback
    return "Other"

@transactions_bp.route("/add-transaction", methods=["GET","POST"])
def add_transaction():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))

    if request.method == "POST":
        type_ = request.form["type"]
        description = request.form.get("category", "") # 'category' field is used as description in the UI
        category = predict_category(user.id, description)
        amount = float(request.form["amount"])
        date = request.form["date"]

        transaction = Transaction(
            user_id=user.id,
            type=type_,
            category=category,
            amount=amount,
            date=date
        )
        db.session.add(transaction)
        db.session.commit()

        # Learn categorizations from user description
        # If user overrides the auto categorization, we save it
        flash("Transaction added successfully", "success")
        return redirect(url_for("dashboard.dashboard"))

    return render_template("add_transaction.html")

# Auto detect category endpoint
@transactions_bp.route("/api/smart-categorize", methods=["POST"])
def smart_categorize():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json() or {}
    description = data.get("description", "")
    predicted = predict_category(session["user_id"], description)
    return jsonify({"category": predicted})

# API to save categorization corrections
@transactions_bp.route("/api/correct-category", methods=["POST"])
def correct_category():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json() or {}
    description = data.get("description", "").strip().lower()
    corrected = data.get("category", "").strip().capitalize()
    
    if description and corrected:
        learned = CategorizationLearning.query.filter_by(user_id=session["user_id"], description=description).first()
        if learned:
            learned.corrected_category = corrected
        else:
            learned = CategorizationLearning(user_id=session["user_id"], description=description, corrected_category=corrected)
            db.session.add(learned)
        db.session.commit()
        return jsonify({"success": True})
    return jsonify({"error": "Invalid data"}), 400

@transactions_bp.route("/history")
def history():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))

    q = request.args.get('q', '').strip()
    if q:
        transactions = Transaction.query.filter(
            Transaction.user_id == user.id,
            (Transaction.category.like(f"%{q}%")) | 
            (Transaction.type.like(f"%{q}%")) |
            (Transaction.date.like(f"%{q}%"))
        ).order_by(Transaction.date.desc()).all()
    else:
        transactions = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.date.desc()).all()

    return render_template("history.html", transactions=transactions)

@transactions_bp.route("/edit-transaction/<int:id>", methods=["GET", "POST"])
def edit_transaction(id):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user or not user.has_onboarded:
        return redirect(url_for("auth.login"))

    transaction = Transaction.query.filter_by(id=id, user_id=user.id).first()
    if not transaction:
        flash("Transaction not found", "error")
        return redirect(url_for("transactions.history"))

    if request.method == "POST":
        transaction.type = request.form["type"]
        transaction.category = request.form["category"].capitalize()
        transaction.amount = float(request.form["amount"])
        transaction.date = request.form["date"]

        # Track corrected categorization learning
        desc_clean = request.form["category"].strip().lower()
        learned = CategorizationLearning.query.filter_by(user_id=user.id, description=desc_clean).first()
        if not learned:
            learned = CategorizationLearning(user_id=user.id, description=desc_clean, corrected_category=transaction.category)
            db.session.add(learned)
        else:
            learned.corrected_category = transaction.category

        db.session.commit()
        flash("Transaction updated successfully", "success")
        return redirect(url_for("transactions.history"))

    return render_template("edit_transaction.html", transaction=transaction)

@transactions_bp.route("/delete-transaction/<int:id>", methods=["POST"])
def delete_transaction(id):
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))

    transaction = Transaction.query.filter_by(id=id, user_id=user.id).first()
    if transaction:
        db.session.delete(transaction)
        db.session.commit()
        flash("Transaction deleted successfully", "success")
        
    return redirect(url_for("transactions.history"))

# ---------------- IMPORT CSV ----------------
@transactions_bp.route("/api/import-csv", methods=["POST"])
def import_csv():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
        
    user = User.query.get(session["user_id"])
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
        
    if "file" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
        
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400
        
    if not file.filename.endswith(".csv"):
        return jsonify({"error": "Invalid format, must be CSV"}), 400
        
    try:
        stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
        csv_input = csv.reader(stream)
        
        header = [h.strip().lower() for h in next(csv_input)]
        
        type_idx = header.index("type") if "type" in header else -1
        cat_idx = header.index("category") if "category" in header else -1
        amt_idx = header.index("amount") if "amount" in header else -1
        date_idx = header.index("date") if "date" in header else -1
        
        if cat_idx == -1 or amt_idx == -1 or date_idx == -1:
            return jsonify({"error": "CSV must contain at least 'category', 'amount', and 'date' columns"}), 400
            
        count = 0
        duplicates = 0
        for row in csv_input:
            if not row or len(row) < 3:
                continue
            category = row[cat_idx].strip().capitalize()
            amount = float(row[amt_idx].strip())
            date = row[date_idx].strip()
            t_type = row[type_idx].strip() if type_idx != -1 else "Expense"
            
            if t_type not in ["Income", "Expense"]:
                t_type = "Expense"
                
            # Prevent duplicate transaction imports
            existing = Transaction.query.filter_by(
                user_id=user.id,
                type=t_type,
                category=category,
                amount=amount,
                date=date
            ).first()
            
            if existing:
                duplicates += 1
                continue
                
            new_t = Transaction(
                user_id=user.id,
                type=t_type,
                category=category,
                amount=amount,
                date=date
            )
            db.session.add(new_t)
            count += 1
            
        db.session.commit()
        return jsonify({"success": True, "count": count, "duplicates_prevented": duplicates})
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Malformed CSV file"}), 400

# ---------------- EXPORT CSV ----------------
@transactions_bp.route("/export-csv")
def export_csv():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
        
    transactions = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.date.desc()).all()
    
    def generate():
        data = io.StringIO()
        writer = csv.writer(data)
        writer.writerow(['Type', 'Category', 'Amount', 'Date'])
        yield data.getvalue()
        data.seek(0)
        data.truncate(0)
        
        for t in transactions:
            writer.writerow([t.type, t.category, t.amount, t.date])
            yield data.getvalue()
            data.seek(0)
            data.truncate(0)
            
    response = Response(generate(), mimetype='text/csv')
    response.headers.set("Content-Disposition", "attachment", filename="wealthflow_transactions.csv")
    return response
