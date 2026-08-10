from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from werkzeug.security import generate_password_hash
from models import db, User
from blueprint_factory import limiter, oauth
import re

auth_bp = Blueprint('auth', __name__)

def validate_password(password):
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[!@#$%^&*()]", password):
        return False, "Password must contain at least one special character."
    return True, ""

# ---------------- HOME ----------------
@auth_bp.route("/")
def index():
    if "user_id" in session:
        user = User.query.get(session["user_id"])
        if user:
            if user.has_onboarded:
                return redirect(url_for("dashboard.dashboard"))
            else:
                return redirect(url_for("dashboard.onboarding"))
    return render_template("landing.html")

# ---------------- LOGIN ----------------
@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("15 per minute")
def login():
    if request.method == "POST":
        login_id = request.form["login_id"]
        password = request.form["password"]

        user = User.query.filter((User.email == login_id) | (User.name == login_id)).first()

        if user and user.check_password(password):
            session["user_id"] = user.id
            session["user_name"] = user.name
            session["language"] = user.language or 'en'
            session["theme"] = user.theme or 'dark'
            if user.has_onboarded:
                return redirect(url_for("dashboard.dashboard"))
            else:
                return redirect(url_for("dashboard.onboarding"))
        else:
            flash("Invalid email or password", "error")

    return render_template("login.html")

# ---------------- SIGNUP ----------------
@auth_bp.route("/signup", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        valid, msg = validate_password(password)
        if not valid:
            flash(msg, "error")
            return render_template("signup.html")

        # Check existing user
        if User.query.filter_by(email=email).first():
            flash("Email already exists", "error")
            return render_template("signup.html")

        user = User(name=name, email=email)
        user.set_password(password)
        
        try:
            db.session.add(user)
            db.session.commit()
            flash("Account created successfully", "success")
            return redirect(url_for("auth.login"))
        except Exception as e:
            db.session.rollback()
            flash("An error occurred during signup", "error")

    return render_template("signup.html")

# ---------------- GOOGLE OAUTH ----------------
@auth_bp.route("/login/google")
def google_login():
    if not current_app.config.get('GOOGLE_OAUTH_ENABLED', False):
        flash("Google OAuth sign-in is currently unconfigured. Please configure GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in the .env file.", "error")
        return redirect(url_for('auth.login'))
        
    redirect_uri = url_for('auth.google_authorize', _external=True)
    print(f"DEBUG REDIRECT_URI: {redirect_uri}", flush=True)
    return oauth.google.authorize_redirect(redirect_uri)

@auth_bp.route("/login/google/authorize")
def google_authorize():
    try:
        token = oauth.google.authorize_access_token()
        user_info = token.get('userinfo')
        if not user_info:
            resp = oauth.google.get('https://www.googleapis.com/oauth2/v3/userinfo')
            user_info = resp.json()
            
        email = user_info.get('email')
        name = user_info.get('name')
        google_id = user_info.get('sub')
        
        user = User.query.filter((User.google_id == google_id) | (User.email == email)).first()
        
        if not user:
            # Register user
            user = User(name=name, email=email, google_id=google_id, has_onboarded=0)
            db.session.add(user)
            db.session.commit()
        else:
            # Link Google ID if email matches but Google ID wasn't set
            if not user.google_id:
                user.google_id = google_id
                db.session.commit()
                
        session["user_id"] = user.id
        session["user_name"] = user.name
        session["language"] = user.language or 'en'
        session["theme"] = user.theme or 'dark'
        
        if user.has_onboarded:
            return redirect(url_for("dashboard.dashboard"))
        else:
            return redirect(url_for("dashboard.onboarding"))
            
    except Exception as e:
        current_app.logger.error(f"Google login failed: {str(e)}")
        flash("Google authentication failed. Please use standard email/password.", "error")
        return redirect(url_for("auth.login"))

# ---------------- FORGOT PASSWORD ----------------
@auth_bp.route("/forgot-password", methods=["GET","POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form["email"]
        user = User.query.filter_by(email=email).first()

        if user:
            session["reset_email"] = email
            return redirect(url_for("auth.reset_password"))
        else:
            flash("Email not found", "error")

    return render_template("forgot_password.html")

# ---------------- RESET PASSWORD ----------------
@auth_bp.route("/reset-password", methods=["GET","POST"])
def reset_password():
    if "reset_email" not in session:
        return redirect(url_for("auth.forgot_password"))

    if request.method == "POST":
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match", "error")
            return render_template("reset_password.html")

        valid, msg = validate_password(password)
        if not valid:
            flash(msg, "error")
            return render_template("reset_password.html")

        email = session["reset_email"]
        user = User.query.filter_by(email=email).first()
        if user:
            user.set_password(password)
            db.session.commit()
            session.pop("reset_email", None)
            flash("Password reset successful", "success")
            return redirect(url_for("auth.login"))
        else:
            flash("User not found", "error")

    return render_template("reset_password.html")

# ---------------- LOGOUT ----------------
@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
