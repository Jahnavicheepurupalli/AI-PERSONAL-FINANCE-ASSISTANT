from blueprint_factory import create_app
from flask import redirect, url_for, session, request, render_template
from models import Transaction, User
from blueprint_factory import db

app = create_app()

@app.route("/reports")
def reports():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))
        
    type_filter = request.args.get("type", "")
    category_filter = request.args.get("category", "")
    start_date = request.args.get("start_date", "")
    end_date = request.args.get("end_date", "")
    
    query = Transaction.query.filter_by(user_id=user.id)
    
    if type_filter:
        query = query.filter_by(type=type_filter)
    if category_filter:
        query = query.filter_by(category=category_filter)
    if start_date:
        query = query.filter(Transaction.date >= start_date)
    if end_date:
        query = query.filter(Transaction.date <= end_date)
        
    transactions = query.order_by(Transaction.date.desc()).all()
    
    # Get distinct categories
    categories_raw = db.session.query(Transaction.category).filter_by(user_id=user.id).distinct().all()
    categories = [c[0] for c in categories_raw]
    
    return render_template(
        "reports.html",
        transactions=transactions,
        categories=categories,
        type_filter=type_filter,
        category_filter=category_filter,
        start_date=start_date,
        end_date=end_date
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True, reloader_type='stat')
