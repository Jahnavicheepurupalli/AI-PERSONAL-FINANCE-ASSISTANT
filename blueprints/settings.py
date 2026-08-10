from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from models import db, User, Transaction, Budget, SavingsGoal, RecurringBill, Notification

settings_bp = Blueprint('settings', __name__)

@settings_bp.route("/settings", methods=["GET", "POST"])
def settings():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
        
    user = User.query.get(session["user_id"])
    if not user:
        return redirect(url_for("auth.login"))
    if not user.has_onboarded:
        return redirect(url_for("dashboard.onboarding"))
        
    if request.method == "POST":
        action = request.form.get("action")
        
        if action == "update_profile":
            name = request.form.get("name")
            new_password = request.form.get("new_password")
            
            if name:
                user.name = name
                session["user_name"] = name
                
            if new_password:
                from blueprints.auth import validate_password
                valid, msg = validate_password(new_password)
                if not valid:
                    flash(msg, "error")
                    return redirect(url_for("settings.settings"))
                user.set_password(new_password)
                
            db.session.commit()
            flash("Profile updated successfully", "success")
            
        elif action == "reset_data":
            # Reset all user database tables
            Transaction.query.filter_by(user_id=user.id).delete()
            Budget.query.filter_by(user_id=user.id).delete()
            SavingsGoal.query.filter_by(user_id=user.id).delete()
            RecurringBill.query.filter_by(user_id=user.id).delete()
            Notification.query.filter_by(user_id=user.id).delete()
            
            user.has_onboarded = 0
            db.session.commit()
            
            session.pop("reset_email", None)
            flash("All data reset. Please complete onboarding again.", "success")
            return redirect(url_for("dashboard.onboarding"))
            
        elif action == "delete_account":
            db.session.delete(user)
            db.session.commit()
            session.clear()
            flash("Account deleted successfully. We are sad to see you go!", "success")
            return redirect(url_for("auth.login"))
            
        return redirect(url_for("settings.settings"))
        
    return render_template("settings.html", user=user)

@settings_bp.route("/help")
def help_center():
    if "user_id" not in session:
        return redirect(url_for("auth.login"))
    user = User.query.get(session["user_id"])
    if not user or not user.has_onboarded:
         return redirect(url_for("auth.login"))
    return render_template("help_center.html")

# ---------------- THEME & LANGUAGE API ----------------
@settings_bp.route("/api/update-theme", methods=["POST"])
def update_theme():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    user = User.query.get(session["user_id"])
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.get_json() or {}
    new_theme = data.get("theme", "dark")
    if new_theme not in ["light", "dark"]:
        return jsonify({"error": "Invalid theme"}), 400
    
    user.theme = new_theme
    db.session.commit()
    
    session["theme"] = new_theme
    return jsonify({"success": True, "theme": new_theme})

@settings_bp.route("/api/update-language", methods=["POST"])
def update_language():
    if "user_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401
    user = User.query.get(session["user_id"])
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
        
    data = request.get_json() or {}
    new_lang = data.get("language", "en")
    if new_lang not in ["en", "te", "hi"]:
        return jsonify({"error": "Invalid language"}), 400
    
    user.language = new_lang
    db.session.commit()
    
    session["language"] = new_lang
    return jsonify({"success": True, "language": new_lang})
