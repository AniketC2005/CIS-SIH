"""
init_db.py – Standalone database initialization script for SecureVault.

Run:
    python init_db.py
"""

from app import create_app
from extensions import db


def init_database():
    app = create_app()
    with app.app_context():
        db.create_all()
        print("SQLite database initialized successfully:", app.config["SQLALCHEMY_DATABASE_URI"])


if __name__ == "__main__":
    init_database()
