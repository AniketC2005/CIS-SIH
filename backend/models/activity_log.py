"""
models/activity_log.py – Security audit trail for user and cryptographic actions.
"""

from datetime import datetime, timezone
from extensions import db


class ActivityLog(db.Model):
    """Audit log entry recording authentication, file, and crypto events."""

    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    action = db.Column(db.String(100), nullable=False, index=True)
    algorithm = db.Column(db.String(64), nullable=True)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(64), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="success")  # success | failure
    timestamp = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    user = db.relationship("User", back_populates="activity_logs")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "action": self.action,
            "algorithm": self.algorithm,
            "details": self.details,
            "ip_address": self.ip_address,
            "status": self.status,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
