"""
models/crypto_operation.py – Analytics record for cryptographic operations.
"""

from datetime import datetime, timezone
from extensions import db


class CryptoOperation(db.Model):
    """Tracks cryptographic operations for dashboard analytics."""

    __tablename__ = "crypto_operations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    operation_type = db.Column(db.String(50), nullable=False, index=True)  # hash, encrypt, decrypt, hmac, keygen
    algorithm = db.Column(db.String(32), nullable=False, index=True)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    user = db.relationship("User", back_populates="crypto_operations")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "operation_type": self.operation_type,
            "algorithm": self.algorithm,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
