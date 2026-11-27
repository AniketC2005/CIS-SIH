"""
models/revoked_token.py – JWT revocation blocklist for secure logout.
"""

from datetime import datetime, timezone
from extensions import db


class RevokedToken(db.Model):
    """Stores revoked JWT IDs (jti) so logout immediately invalidates tokens."""

    __tablename__ = "revoked_tokens"

    id = db.Column(db.Integer, primary_key=True)
    jti = db.Column(db.String(64), unique=True, nullable=False, index=True)
    revoked_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
