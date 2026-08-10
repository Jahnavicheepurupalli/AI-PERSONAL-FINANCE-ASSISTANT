import os
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'
from flask import Flask, session, request, redirect, url_for, flash
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate
from authlib.integrations.flask_client import OAuth
from config import Config
from models import db, User, Notification
from translations import TRANSLATIONS
import datetime

# Extension instances
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address, default_limits=["200 per day", "50 per hour"])
migrate = Migrate()
oauth = OAuth()

def create_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config.from_object(Config)
    
    # Initialize extensions
    db.init_app(app)
    with app.app_context():
        db.create_all()
    csrf.init_app(app)
    limiter.init_app(app)
    migrate.init_app(app, db)
    oauth.init_app(app)
    
    # Configure Google OAuth if credentials exist
    google_client_id = app.config.get('GOOGLE_CLIENT_ID', '').strip()
    google_client_secret = app.config.get('GOOGLE_CLIENT_SECRET', '').strip()
    
    app.config['GOOGLE_OAUTH_ENABLED'] = bool(google_client_id and google_client_secret)
    
    if app.config['GOOGLE_OAUTH_ENABLED']:
        oauth.register(
            name='google',
            client_id=google_client_id,
            client_secret=google_client_secret,
            server_metadata_url=app.config['GOOGLE_DISCOVERY_URL'],
            client_kwargs={'scope': 'openid email profile'}
        )
        
    @app.context_processor
    def inject_google_oauth_status():
        return dict(google_oauth_enabled=app.config.get('GOOGLE_OAUTH_ENABLED', False))
    
    # Global i18n & Notification Context Processor
    @app.context_processor
    def inject_context():
        lang = session.get('language', 'en')
        def translate(key):
            lang_dict = TRANSLATIONS.get(lang, TRANSLATIONS['en'])
            return lang_dict.get(key, key)
            
        notifications = []
        user_id = session.get('user_id')
        if user_id:
            try:
                today = datetime.date.today()
                # Use SQL expressions to fetch upcoming bill warnings
                from models import RecurringBill, Transaction, Budget
                upcoming = RecurringBill.query.filter_by(user_id=user_id, status='unpaid').all()
                for bill in upcoming:
                    due_date_obj = datetime.datetime.strptime(bill.due_date, "%Y-%m-%d").date()
                    days_left = (due_date_obj - today).days
                    if 0 <= days_left <= 3:
                        notifications.append({
                            "type": "warning",
                            "date": today.strftime("%d %b %Y"),
                            "time": "09:00 AM",
                            "category": "Regular Payments",
                            "related": bill.title,
                            "text": f"Payment alert: {bill.title} is due in {days_left} days!"
                        })
                
                # Check budgets warnings
                current_month = today.strftime("%Y-%m")
                transactions = Transaction.query.filter(
                    Transaction.user_id == user_id,
                    Transaction.date.like(f"{current_month}%")
                ).all()
                budgets = Budget.query.filter_by(user_id=user_id).all()
                
                spending = {}
                for t in transactions:
                    if t.type == "Expense":
                        spending[t.category] = spending.get(t.category, 0.0) + t.amount
                        
                for b in budgets:
                    limit = b.amount
                    spent = spending.get(b.category, 0.0)
                    if spent > limit:
                        notifications.append({
                            "type": "error",
                            "date": today.strftime("%d %b %Y"),
                            "time": "12:00 PM",
                            "category": "Budget",
                            "related": b.category,
                            "text": f"Exceeded {b.category} budget by ₹{spent - limit:.2f}!"
                        })
                    elif spent > 0.8 * limit:
                        notifications.append({
                            "type": "warning",
                            "date": today.strftime("%d %b %Y"),
                            "time": "12:00 PM",
                            "category": "Budget",
                            "related": b.category,
                            "text": f"Approaching {b.category} limit: {spent/limit*100:.0f}% used."
                        })
                
                # Check Savings Goals achievements
                goals = SavingsGoal.query.filter_by(user_id=user_id).all()
                for goal in goals:
                    if goal.target_amount > 0 and goal.current_amount >= goal.target_amount:
                        notifications.append({
                            "type": "success",
                            "date": today.strftime("%d %b %Y"),
                            "time": "08:00 AM",
                            "category": "Savings Goal",
                            "related": goal.name,
                            "text": f"Monthly savings target achieved."
                        })
            except Exception as e:
                app.logger.error(f"Error in context processor notifications: {str(e)}")
                
        return dict(t=translate, current_lang=lang, global_notifications=notifications)
    
    # CSRF failure handler
    @app.errorhandler(429)
    def ratelimit_handler(e):
        return render_template("help_center.html", error="Too many requests. Please slow down."), 429

    # Register blueprints
    from blueprints.auth import auth_bp
    from blueprints.dashboard import dashboard_bp
    from blueprints.transactions import transactions_bp
    from blueprints.analytics import analytics_bp
    from blueprints.ai import ai_bp
    from blueprints.settings import settings_bp
    from blueprints.recurring import recurring_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(settings_bp)
    app.register_blueprint(recurring_bp)
    
    return app
