"""
services/file_service.py – Secure file upload, encryption, HMAC authentication,
verification, decryption, and path-traversal-safe storage.

Workflow enforced:
  Upload -> Validate filename & type -> Generate SHA-256 / MD5 / SHA-1 digests
  -> Generate random AES-256 DEK -> Encrypt with AES-256-GCM (unique 96-bit nonce)
  -> Wrap DEK with Master KEK -> Compute HMAC-SHA256 over canonical metadata
  -> Store encrypted file in storage/encrypted/ & metadata in SQLite

Download / Verify:
  Load metadata -> Enforce user ownership -> Verify HMAC-SHA256 (hmac.compare_digest)
  -> Unwrap DEK -> Decrypt AES-256-GCM (verifies auth tag) -> Recalculate SHA-256
  -> Compare original vs recalculated SHA-256 -> Release file only if all checks pass
"""

import base64
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Tuple

from cryptography.exceptions import InvalidTag
from flask import current_app
from werkzeug.utils import secure_filename

from extensions import db
from models.crypto_operation import CryptoOperation
from models.file_record import FileRecord
from services import crypto_service
from services.auth_service import log_activity


def _allowed_file(filename: str) -> bool:
    """Check that filename has a non-empty extension in ALLOWED_EXTENSIONS."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def _safe_encrypted_path(stored_filename: str) -> Path:
    """
    Resolve the encrypted file path and strictly guard against path traversal.
    Raises ValueError if the resolved path escapes ENCRYPTED_DIR.
    """
    base_dir = Path(current_app.config["ENCRYPTED_DIR"]).resolve()
    target = (base_dir / stored_filename).resolve()
    if not str(target).startswith(str(base_dir) + "/") and target.parent != base_dir:
        raise ValueError("Invalid storage path detected.")
    return target


def _record_crypto_op(user_id: int, operation_type: str, algorithm: str) -> None:
    db.session.add(
        CryptoOperation(
            user_id=user_id,
            operation_type=operation_type,
            algorithm=algorithm,
        )
    )


def upload_and_encrypt_file(
    file_storage,
    user_id: int,
    ip_address: Optional[str] = None,
) -> Tuple[dict, int]:
    """
    Validate, hash, AES-256-GCM encrypt, HMAC-sign, and store an uploaded file.
    """
    if file_storage is None or not file_storage.filename:
        return {"success": False, "error": "No file provided."}, 400

    # Sanitize filename to strip directory components & special characters
    clean_name = secure_filename(file_storage.filename)
    if not clean_name or len(clean_name) > 200:
        return {"success": False, "error": "Invalid filename."}, 400

    if not _allowed_file(clean_name):
        return {
            "success": False,
            "error": "File type is not permitted.",
        }, 400

    plaintext = file_storage.read()
    if not plaintext:
        return {"success": False, "error": "Uploaded file is empty."}, 400

    # 1. Practical Assignment 1: Compute SHA-256 (security) + MD5 & SHA-1 (demo)
    digests = crypto_service.compute_all_file_digests(plaintext)

    # 2. Generate a fresh random 256-bit DEK and encrypt with AES-256-GCM
    dek = crypto_service.generate_aes256_key()
    stored_filename = f"{uuid.uuid4().hex}_{clean_name}.enc"
    created_at_iso = datetime.now(timezone.utc).isoformat()

    # Bind user_id and original_filename as AEAD Associated Data (AAD)
    aad = f"{user_id}:{clean_name}".encode("utf-8")
    ciphertext_with_tag, nonce_bytes = crypto_service.encrypt_file_bytes(
        plaintext, dek, associated_data=aad
    )
    nonce_b64 = base64.b64encode(nonce_bytes).decode("ascii")

    # 3. Wrap DEK with Master KEK so plaintext key is NEVER stored in SQLite
    master_key_hex = current_app.config["VAULT_MASTER_KEY_HEX"]
    wrapped_dek_b64, dek_wrap_nonce_b64 = crypto_service.wrap_dek(dek, master_key_hex)

    # 4. Practical Assignment 2: Compute HMAC-SHA256 over canonical metadata
    hmac_key_hex = current_app.config["VAULT_HMAC_KEY_HEX"]
    canonical_meta = crypto_service.canonical_metadata_payload(
        user_id=user_id,
        original_filename=clean_name,
        stored_filename=stored_filename,
        file_size=len(plaintext),
        sha256_hash=digests["sha256"],
        nonce_b64=nonce_b64,
        created_at_iso=created_at_iso,
    )
    metadata_hmac = crypto_service.compute_metadata_hmac(canonical_meta, hmac_key_hex)

    # 5. Write encrypted bytes to dedicated storage directory
    target_path = _safe_encrypted_path(stored_filename)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_bytes(ciphertext_with_tag)

    # 6. Persist metadata in SQLite
    record = FileRecord(
        user_id=user_id,
        stored_filename=stored_filename,
        original_filename=clean_name,
        mime_type=file_storage.mimetype or "application/octet-stream",
        file_size=len(plaintext),
        encrypted_size=len(ciphertext_with_tag),
        algorithm="AES-256-GCM",
        nonce_b64=nonce_b64,
        wrapped_dek_b64=wrapped_dek_b64,
        dek_wrap_nonce_b64=dek_wrap_nonce_b64,
        sha256_hash=digests["sha256"],
        md5_hash=digests["md5"],
        sha1_hash=digests["sha1"],
        metadata_hmac=metadata_hmac,
        created_at_iso=created_at_iso,
    )
    db.session.add(record)
    _record_crypto_op(user_id, "hash", "sha256")
    _record_crypto_op(user_id, "encrypt", "aes-256-gcm")
    _record_crypto_op(user_id, "hmac", "hmac-sha256")
    db.session.commit()

    log_activity(
        user_id=user_id,
        action="FILE_UPLOAD_ENCRYPT",
        algorithm="AES-256-GCM",
        details=f"Encrypted and stored '{clean_name}' ({len(plaintext)} bytes) with HMAC-SHA256 & SHA-256.",
        status="success",
        ip_address=ip_address,
    )

    return {
        "success": True,
        "message": "File encrypted and stored securely.",
        "file": record.to_dict(),
    }, 201


def _verify_and_decrypt_record(
    record: FileRecord,
    user_id: int,
    ip_address: Optional[str] = None,
) -> Tuple[Optional[bytes], dict, int]:
    """
    Shared security pipeline for both file verification and authorized download:
      1. Enforce user ownership
      2. Verify HMAC-SHA256 of canonical metadata (hmac.compare_digest)
      3. Read ciphertext from encrypted storage (path-traversal guarded)
      4. Unwrap DEK & decrypt AES-256-GCM (verifies 128-bit auth tag)
      5. Recalculate SHA-256 (plus MD5/SHA-1) & compare with stored digests
    """
    if record.user_id != user_id:
        return None, {"success": False, "error": "Unauthorized access."}, 403

    # Step 1: Verify HMAC-SHA256 on metadata
    hmac_key_hex = current_app.config["VAULT_HMAC_KEY_HEX"]
    canonical_meta = crypto_service.canonical_metadata_payload(
        user_id=record.user_id,
        original_filename=record.original_filename,
        stored_filename=record.stored_filename,
        file_size=record.file_size,
        sha256_hash=record.sha256_hash,
        nonce_b64=record.nonce_b64,
        created_at_iso=record.created_at_iso,
    )
    hmac_ok = crypto_service.verify_metadata_hmac(
        canonical_meta, record.metadata_hmac, hmac_key_hex
    )
    if not hmac_ok:
        log_activity(
            user_id=user_id,
            action="HMAC_VERIFICATION_FAILED",
            algorithm="HMAC-SHA256",
            details=f"Metadata HMAC mismatch for file ID {record.id}.",
            status="failure",
            ip_address=ip_address,
        )
        return None, {
            "success": False,
            "error": "Metadata authenticity check failed. File metadata may have been tampered with.",
            "hmac_verified": False,
        }, 403

    # Step 2: Load encrypted file safely
    try:
        enc_path = _safe_encrypted_path(record.stored_filename)
        if not enc_path.is_file():
            return None, {"success": False, "error": "Encrypted file not found in storage."}, 404
        ciphertext_with_tag = enc_path.read_bytes()
    except ValueError:
        return None, {"success": False, "error": "Invalid file reference."}, 400

    # Step 3: Unwrap DEK and decrypt AES-256-GCM (tag verified inside decrypt)
    master_key_hex = current_app.config["VAULT_MASTER_KEY_HEX"]
    try:
        dek = crypto_service.unwrap_dek(
            record.wrapped_dek_b64, record.dek_wrap_nonce_b64, master_key_hex
        )
        nonce = base64.b64decode(record.nonce_b64)
        aad = f"{record.user_id}:{record.original_filename}".encode("utf-8")
        plaintext = crypto_service.decrypt_file_bytes(
            ciphertext_with_tag, nonce, dek, associated_data=aad
        )
    except InvalidTag:
        log_activity(
            user_id=user_id,
            action="AES_GCM_TAG_FAILED",
            algorithm="AES-256-GCM",
            details=f"AES-256-GCM authentication tag verification failed for file ID {record.id}.",
            status="failure",
            ip_address=ip_address,
        )
        return None, {
            "success": False,
            "error": "Decryption failed: ciphertext authentication tag is invalid.",
            "hmac_verified": True,
            "gcm_tag_verified": False,
        }, 403

    # Step 4: Recalculate message digests & compare in constant time
    recalculated = crypto_service.compute_all_file_digests(plaintext)
    sha256_match = crypto_service.compare_hashes(record.sha256_hash, recalculated["sha256"])["match"]
    md5_match = crypto_service.compare_hashes(record.md5_hash, recalculated["md5"])["match"]
    sha1_match = crypto_service.compare_hashes(record.sha1_hash, recalculated["sha1"])["match"]

    if not sha256_match:
        log_activity(
            user_id=user_id,
            action="HASH_INTEGRITY_FAILED",
            algorithm="SHA-256",
            details=f"SHA-256 integrity mismatch for file ID {record.id}.",
            status="failure",
            ip_address=ip_address,
        )
        return None, {
            "success": False,
            "error": "File integrity verification failed: SHA-256 hash mismatch.",
            "hmac_verified": True,
            "gcm_tag_verified": True,
            "sha256_verified": False,
        }, 409

    verification_report = {
        "success": True,
        "file_id": record.id,
        "original_name": record.original_filename,
        "file_size": record.file_size,
        "encrypted_details": {
            "stored_filename": record.stored_filename,
            "algorithm": record.algorithm,
            "encrypted_size": record.encrypted_size,
            "nonce_b64": record.nonce_b64,
            "created_at": record.created_at_iso,
        },
        "metadata_hmac": record.metadata_hmac,
        "hmac_verified": True,
        "gcm_tag_verified": True,
        "sha256_verified": sha256_match,
        "digests": {
            "sha256": {
                "original": record.sha256_hash,
                "calculated": recalculated["sha256"],
                "match": sha256_match,
                "security_role": "Primary integrity check",
            },
            "md5": {
                "original": record.md5_hash,
                "calculated": recalculated["md5"],
                "match": md5_match,
                "security_role": "Educational demonstration only",
            },
            "sha1": {
                "original": record.sha1_hash,
                "calculated": recalculated["sha1"],
                "match": sha1_match,
                "security_role": "Educational demonstration only",
            },
        },
    }
    return plaintext, verification_report, 200


def verify_file_integrity(file_id: int, user_id: int, ip_address: Optional[str] = None) -> Tuple[dict, int]:
    """Run full HMAC + AES-GCM tag + SHA-256 integrity verification without returning file bytes."""
    record = FileRecord.query.filter_by(id=file_id).first()
    if not record:
        return {"success": False, "error": "File not found."}, 404

    _, report, status = _verify_and_decrypt_record(record, user_id, ip_address=ip_address)
    if status == 200:
        _record_crypto_op(user_id, "verify", "sha256")
        db.session.commit()
        log_activity(
            user_id=user_id,
            action="FILE_INTEGRITY_VERIFIED",
            algorithm="SHA-256 + HMAC-SHA256",
            details=f"Verified HMAC, AES-GCM tag, and SHA-256 for '{record.original_filename}'.",
            status="success",
            ip_address=ip_address,
        )
    return report, status


def decrypt_for_download(
    file_id: int, user_id: int, ip_address: Optional[str] = None
) -> Tuple[Optional[bytes], Optional[FileRecord], dict, int]:
    """Verify HMAC, decrypt AES-256-GCM, verify SHA-256, and return plaintext bytes for download."""
    record = FileRecord.query.filter_by(id=file_id).first()
    if not record:
        return None, None, {"success": False, "error": "File not found."}, 404

    plaintext, report, status = _verify_and_decrypt_record(record, user_id, ip_address=ip_address)
    if status == 200:
        _record_crypto_op(user_id, "decrypt", "aes-256-gcm")
        db.session.commit()
        log_activity(
            user_id=user_id,
            action="FILE_DOWNLOAD_DECRYPT",
            algorithm="AES-256-GCM",
            details=f"Authorized download of '{record.original_filename}' after HMAC & SHA-256 verification.",
            status="success",
            ip_address=ip_address,
        )
    return plaintext, record, report, status


def list_user_files(user_id: int) -> list:
    """List all encrypted files owned by the authenticated user."""
    records = (
        FileRecord.query.filter_by(user_id=user_id)
        .order_by(FileRecord.created_at.desc())
        .all()
    )
    return [r.to_dict() for r in records]


def delete_user_file(file_id: int, user_id: int, ip_address: Optional[str] = None) -> Tuple[dict, int]:
    """Delete an encrypted file from storage and SQLite after ownership verification."""
    record = FileRecord.query.filter_by(id=file_id).first()
    if not record:
        return {"success": False, "error": "File not found."}, 404
    if record.user_id != user_id:
        return {"success": False, "error": "Unauthorized access."}, 403

    try:
        enc_path = _safe_encrypted_path(record.stored_filename)
        if enc_path.is_file():
            enc_path.unlink()
    except ValueError:
        pass

    filename = record.original_filename
    db.session.delete(record)
    db.session.commit()

    log_activity(
        user_id=user_id,
        action="FILE_DELETED",
        details=f"Deleted encrypted file '{filename}'.",
        status="success",
        ip_address=ip_address,
    )
    return {"success": True, "message": "File deleted successfully."}, 200
