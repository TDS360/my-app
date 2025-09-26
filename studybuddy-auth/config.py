import os
from pathlib import Path

BASE = Path(__file__).resolve().parent

class Config:
    # required: set SECRET_KEY in environment for production
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")

    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE / 'data.db').as_posix()}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # OAuth placeholders
    OAUTH = {
        "google": {
            "client_id": os.getenv("GOOGLE_CLIENT_ID"),
            "client_secret": os.getenv("GOOGLE_CLIENT_SECRET")
        },
        "microsoft": {
            "client_id": os.getenv("MS_CLIENT_ID"),
            "client_secret": os.getenv("MS_CLIENT_SECRET")
        }
    }

    # Session / cookie security
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "False").lower() in ("1", "true", "yes")
    SESSION_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_HTTPONLY = True

    PERMANENT_SESSION_LIFETIME = int(os.getenv("PERMANENT_SESSION_LIFETIME", 60 * 60 * 24 * 7))

    # Debug / environment
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
    ENV = os.getenv("FLASK_ENV", "production")

    PREFERRED_URL_SCHEME = os.getenv("PREFERRED_URL_SCHEME", "https")

    @classmethod
    def is_production(cls):
        return cls.ENV == "production" and cls.SECRET_KEY != "dev-secret-key"