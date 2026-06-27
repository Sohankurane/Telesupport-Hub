"""
Shared extension instances.

These are created here (unbound) and initialised against the app inside the
application factory in app.py. Keeping them in their own module is the standard
way to avoid circular imports between app.py, the models and the blueprints.
"""
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
jwt = JWTManager()
cors = CORS()
csrf = CSRFProtect()

# Where Flask-Login sends anonymous users who hit a protected page.
login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to continue."
login_manager.login_message_category = "warning"
