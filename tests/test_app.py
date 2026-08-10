import os
import pytest
from app import app
from models import db, User, Transaction

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False # Disable CSRF during automated unit tests
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.session.remove()
            db.drop_all()

def test_home_page(client):
    # Test index route response code
    rv = client.get('/')
    assert rv.status_code == 200
    assert b"WealthFlow" in rv.data

def test_signup_auth(client):
    # Register test user
    rv = client.post('/signup', data=dict(
        name="Tester",
        email="tester@example.com",
        password="Password123!"
    ), follow_redirects=True)
    assert b"Account created successfully" in rv.data

def test_invalid_login(client):
    # Validate login feedback
    rv = client.post('/login', data=dict(
        login_id="tester@example.com",
        password="WrongPassword!"
    ), follow_redirects=True)
    assert b"Invalid email or password" in rv.data
