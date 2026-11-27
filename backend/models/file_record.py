"""
models/file_record.py – Encrypted file metadata & cryptographic verification fields.

Notice: Plaintext AES-256 encryption keys are NEVER stored in this table.
Each file has a unique 256-bit Data Encryption Key (DEK) that is wrapped
(encrypted) with the server's Master Key-Encryption-Key (KEK) using AES-256-GCM.
"""

from datetime import datetime, timezone
from extensions import db


class FileRecord(db.Model):
    """Metadata and cryptographic verification records for an encrypted file."""

    __tablename__ = "file_records"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # Safe randomized filename on disk (e.g., <uuid>_document.pdf.enc)
    stored_filename = db.Column(db.String(255), unique=True, nullable=False)
    # Sanitized original filename provided by the user
    original_filename = db.Column(db.String(255), nullable=False)
    mime_type = db.Column(db.String(128), nullable=False, default="application/octet-stream")
    file_size = db.Column(db.Integer, nullable=False)
    encrypted_size = db.Column(db.Integer, nullable=False)

    # Encryption metadata (AES-256-GCM)
    algorithm = db.Column(db.String(32), nullable=False, default="AES-256-GCM")
    # Base64-encoded 96-bit nonce used for file encryption
    nonce_b64 = db.Column(db.String(64), nullable=False)
    # Base64-encoded wrapped DEK (never plaintext!) and its wrap nonce
    wrapped_dek_b64 = db.Column(db.String(256), nullable=False)
    dek_wrap_nonce_b64 = db.Column(db.String(64), nullable=False)

    # Practical Assignment 1: Message Digests of the original plaintext file
    sha256_hash = db.Column(db.String(64), nullable=False)
    md5_hash = db.Column(db.String(32), nullable=False)     # Educational demo only
    sha1_hash = db.Column(db.String(40), nullable=False)    # Educational demo only

    # Practical Assignment 2: HMAC-SHA256 over canonical file metadata
    metadata_hmac = db.Column(db.String(64), nullable=False)

    # Deterministic UTC timestamp string used in canonical metadata HMAC
    created_at_iso = db.Column(db.String(64), nullable=False)
    created_at = db.Column(
        db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    owner = db.relationship("User", back_populates="files")

    def to_dict(self) -> dict:
        """Serialize public/authorized file metadata (never exposes wrapped keys)."""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "filename": self.stored_filename,
            "original_name": self.original_filename,
            "mime_type": self.mime_type,
            "file_size": self.file_size,
            "encrypted_size": self.encrypted_size,
            "algorithm": self.algorithm,
            "sha256_hash": self.sha256_hash,
            "md5_hash": self.md5_hash,
            "sha1_hash": self.sha1_hash,
            "metadata_hmac": self.metadata_hmac,
            "created_at": self.created_at_iso,
        }
