"""
models/user.py – User ORM model for SecureVault authentication.
"""

from datetime import datetime, timezone
from extensions import db


class User(db.Model):
    """Represents a registered SecureVault user."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    # Stores the Argon2id (or bcrypt) password hash — never plaintext
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
    last_login = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    # Relationships
    files = db.relationship(
        "FileRecord", back_populates="owner", lazy="dynamic", cascade="all, delete-orphan"
    )
    activity_logs = db.relationship(
        "ActivityLog", back_populates="user", lazy="dynamic", cascade="all, delete-orphan"
    )
    crypto_operations = db.relationship(
        "CryptoOperation", back_populates="user", lazy="dynamic", cascade="all, delete-orphan"
    )

    def to_dict(self) -> dict:
        """Return safe, non-sensitive user representation."""
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "is_active": self.is_active,
        }
