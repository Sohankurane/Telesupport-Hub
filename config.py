"""
Application configuration for TeleSupport Hub.

All sensitive / environment-specific values are read from environment
variables (loaded from a local .env file in development). Nothing secret is
hard-coded, which keeps the same codebase safe to run locally on SQLite and in
production on AWS RDS / EC2.
"""
import os
from datetime import timedelta

from dotenv import load_dotenv

# Load variables from a .env file if one is present (no-op in production where
# the environment is configured directly on the host / container).
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    """Base configuration shared across environments."""

    # --- Core secrets -----------------------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    # JWT signing key. Falls back to SECRET_KEY so the app still boots if a
    # dedicated key is not provided.
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)

    # --- Database ---------------------------------------------------------
    # DATABASE_URL drives the whole app. Locally it points at SQLite; on AWS
    # set it to a PostgreSQL RDS URL, e.g.
    #   postgresql://user:pass@my-instance.rds.amazonaws.com:5432/telesupport
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'telesupport.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Sessions / cookies ----------------------------------------------
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    # Becomes True automatically in production so cookies are HTTPS-only behind
    # nginx on EC2.
    SESSION_COOKIE_SECURE = os.environ.get("FLASK_ENV", "development") == "production"

    # WTF / CSRF
    WTF_CSRF_TIME_LIMIT = None  # token valid for the life of the session


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


def get_config():
    """Pick a config class based on FLASK_ENV."""
    env = os.environ.get("FLASK_ENV", "development").lower()
    return ProductionConfig if env == "production" else DevelopmentConfig
