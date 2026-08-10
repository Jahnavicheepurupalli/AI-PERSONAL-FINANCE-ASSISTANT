import os
from app import app
from models import db

def setup_db():
    with app.app_context():
        db.create_all()
        print("SQLAlchemy database schema tables initialized successfully.")

if __name__ == "__main__":
    setup_db()
