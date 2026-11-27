"""
extensions.py – Shared Flask extensions.

Instantiating SQLAlchemy here prevents circular imports between
app.py, models, services, and route blueprints.
"""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
