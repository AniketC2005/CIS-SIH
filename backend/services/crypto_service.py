"""
services/crypto_service.py – Core cryptographic engine for SecureVault.

All cryptographic operations run strictly on the Python backend using
vetted, standard/industry-grade libraries:
  - hashlib      : MD5, SHA-1 (educational), SHA-256, SHA-512
  - hmac         : HMAC-SHA256 & timing-safe hmac.compare_digest()
  - cryptography : AES-256-GCM authenticated encryption (AEAD)
  - secrets      : CSPRNG for 256-bit keys and 96-bit nonces
  - argon2-cffi  : Argon2id password hashing (plus bcrypt / Werkzeug support)
"""

import base64
import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple

import bcrypt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from werkzeug.security import check_password_hash, generate_password_hash

# Argon2id PasswordHasher configured with OWASP-recommended parameters
_argon2_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,  # 64 MiB
    parallelism=2,
    hash_len=32,
    salt_len=16,
)

SUPPORTED_HASH_ALGORITHMS = {
    "sha256": {
        "name": "SHA-256",
        "type": "Cryptographic Hash",
        "security": "secure",
        "output_bits": 256,
        "use_case": "File integrity verification, digital signatures, HMAC",
    },
    "sha512": {
        "name": "SHA-512",
        "type": "Cryptographic Hash",
        "security": "secure",
        "output_bits": 512,
        "use_case": "High-security integrity checks and key derivation",
    },
    "md5": {
        "name": "MD5",
        "type": "Legacy Hash (Educational)",
        "security": "vulnerable",
        "output_bits": 128,
        "use_case": "Educational demonstration only — broken against collision attacks",
    },
    "sha1": {
        "name": "SHA-1",
        "type": "Legacy Hash (Educational)",
        "security": "deprecated",
        "output_bits": 160,
        "use_case": "Educational demonstration only — deprecated due to collision attacks",
    },
    "argon2": {
        "name": "Argon2id",
        "type": "Password Hash (KDF)",
        "security": "secure",
        "output_bits": 256,
        "use_case": "Primary user password hashing (memory-hard, GPU-resistant)",
    },
    "bcrypt": {
        "name": "bcrypt",
        "type": "Password Hash (KDF)",
        "security": "secure",
        "output_bits": 192,
        "use_case": "Industry-standard adaptive password hashing",
    },
}


# ---------------------------------------------------------------------------
# Practical Assignment 1: Message Digest (MD5, SHA-1, SHA-256)
# ---------------------------------------------------------------------------

def compute_bytes_digest(data: bytes, algorithm: str = "sha256") -> str:
    """Compute a hex-encoded message digest of raw bytes using hashlib."""
    algo = algorithm.lower().strip()
    if algo == "md5":
        return hashlib.md5(data).hexdigest()
    if algo == "sha1":
        return hashlib.sha1(data).hexdigest()
    if algo == "sha256":
        return hashlib.sha256(data).hexdigest()
    if algo == "sha512":
        return hashlib.sha512(data).hexdigest()
    raise ValueError(f"Unsupported hash algorithm: {algorithm}")


def compute_all_file_digests(file_bytes: bytes) -> Dict[str, str]:
    """
    Generate SHA-256 (for security) plus MD5 and SHA-1 (for educational
    practical demonstration) of an uploaded file's original bytes.
    """
    return {
        "sha256": hashlib.sha256(file_bytes).hexdigest(),
        "md5": hashlib.md5(file_bytes).hexdigest(),
        "sha1": hashlib.sha1(file_bytes).hexdigest(),
    }


def hash_text(text: str, algorithm: str = "sha256") -> dict:
    """Hash UTF-8 text with the requested hashlib algorithm."""
    algo = algorithm.lower().strip()
    if algo not in {"md5", "sha1", "sha256", "sha512"}:
        raise ValueError("Algorithm must be one of: md5, sha1, sha256, sha512")

    digest = compute_bytes_digest(text.encode("utf-8"), algo)
    return {
        "algorithm": algo,
        "hash": digest,
        "hex_digest": digest,
        "length": len(digest),
        "security": SUPPORTED_HASH_ALGORITHMS[algo]["security"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def compare_hashes(hash1: str, hash2: str) -> dict:
    """
    Compare two digests in constant time using hmac.compare_digest()
    to prevent timing side-channel attacks.
    """
    clean1 = hash1.strip().lower()
    clean2 = hash2.strip().lower()
    is_match = hmac.compare_digest(clean1.encode("utf-8"), clean2.encode("utf-8"))
    return {
        "match": is_match,
        "method": "hmac.compare_digest (timing-safe)",
        "message": "Hashes match — integrity verified." if is_match else "Hashes do NOT match — data may be modified.",
    }


# ---------------------------------------------------------------------------
# User Password Hashing (Argon2id primary, bcrypt & Werkzeug supported)
# ---------------------------------------------------------------------------

def hash_password(password: str, algorithm: str = "argon2") -> dict:
    """Hash a plaintext password using Argon2id, bcrypt, or Werkzeug PBKDF2."""
    if not password:
        raise ValueError("Password cannot be empty.")

    algo = algorithm.lower().strip()
    start = time.perf_counter()

    if algo == "argon2":
        hashed = _argon2_hasher.hash(password)
        strength_score = 98
    elif algo == "bcrypt":
        hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")
        strength_score = 90
    elif algo == "pbkdf2":
        hashed = generate_password_hash(password, method="pbkdf2:sha256:260000")
        strength_score = 85
    else:
        raise ValueError("Password algorithm must be one of: argon2, bcrypt, pbkdf2")

    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    return {
        "algorithm": algo,
        "hash": hashed,
        "timing_ms": elapsed_ms,
        "strength_score": strength_score,
    }


def verify_password(password: str, stored_hash: str, algorithm: Optional[str] = None) -> dict:
    """Verify a plaintext password against a stored Argon2, bcrypt, or Werkzeug hash."""
    if not password or not stored_hash:
        return {"valid": False, "algorithm": algorithm or "unknown", "timing_ms": 0.0}

    # Auto-detect hash scheme if not explicitly provided
    detected = (algorithm or "").lower().strip()
    if not detected:
        if stored_hash.startswith("$argon2"):
            detected = "argon2"
        elif stored_hash.startswith("$2"):
            detected = "bcrypt"
        else:
            detected = "pbkdf2"

    start = time.perf_counter()
    valid = False
    try:
        if detected == "argon2":
            valid = _argon2_hasher.verify(stored_hash, password)
        elif detected == "bcrypt":
            valid = bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))
        elif detected == "pbkdf2":
            valid = check_password_hash(stored_hash, password)
    except (VerifyMismatchError, InvalidHashError, ValueError):
        valid = False

    elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
    return {
        "valid": bool(valid),
        "algorithm": detected,
        "timing_ms": elapsed_ms,
    }


# ---------------------------------------------------------------------------
# Practical Assignment 2: HMAC-SHA256
# ---------------------------------------------------------------------------

def _decode_hex_key(key_hex: str, expected_bytes: int = 32, label: str = "key") -> bytes:
    """Validate and decode a hex-encoded cryptographic key."""
    try:
        key_bytes = bytes.fromhex(key_hex.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid hex encoding for {label}.") from exc
    if len(key_bytes) != expected_bytes:
        raise ValueError(f"{label} must be {expected_bytes} bytes ({expected_bytes * 2} hex chars).")
    return key_bytes


def canonical_metadata_payload(
    user_id: int,
    original_filename: str,
    stored_filename: str,
    file_size: int,
    sha256_hash: str,
    nonce_b64: str,
    created_at_iso: str,
) -> bytes:
    """
    Build a deterministic canonical JSON byte string for file metadata.
    Any modification to any of these fields invalidates the HMAC-SHA256 tag.
    """
    payload = {
        "user_id": user_id,
        "original_filename": original_filename,
        "stored_filename": stored_filename,
        "file_size": file_size,
        "sha256_hash": sha256_hash,
        "nonce_b64": nonce_b64,
        "created_at": created_at_iso,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def compute_metadata_hmac(metadata_bytes: bytes, hmac_key_hex: str) -> str:
    """Compute HMAC-SHA256 over canonical file metadata using a dedicated HMAC key."""
    key_bytes = _decode_hex_key(hmac_key_hex, expected_bytes=32, label="HMAC key")
    return hmac.new(key_bytes, metadata_bytes, hashlib.sha256).hexdigest()


def verify_metadata_hmac(metadata_bytes: bytes, expected_hmac_hex: str, hmac_key_hex: str) -> bool:
    """
    Verify file metadata authenticity using hmac.compare_digest() in constant time.
    Returns False if metadata was modified or the HMAC is invalid.
    """
    computed = compute_metadata_hmac(metadata_bytes, hmac_key_hex)
    return hmac.compare_digest(computed.encode("utf-8"), expected_hmac_hex.strip().lower().encode("utf-8"))


def generate_hmac(message: str, key_hex: Optional[str] = None) -> dict:
    """Generate HMAC-SHA256 for an arbitrary message (generates a 256-bit key if omitted)."""
    if key_hex and key_hex.strip():
        try:
            key_bytes = bytes.fromhex(key_hex.strip())
            if len(key_bytes) < 16:
                raise ValueError("Key must be at least 16 bytes (32 hex characters).")
            used_key_hex = key_bytes.hex()
        except ValueError:
            # Allow UTF-8 passphrase keys in the interactive HMAC tool
            key_bytes = key_hex.strip().encode("utf-8")
            used_key_hex = key_bytes.hex()
    else:
        key_bytes = secrets.token_bytes(32)
        used_key_hex = key_bytes.hex()

    mac = hmac.new(key_bytes, message.encode("utf-8"), hashlib.sha256).hexdigest()
    return {
        "hmac_hex": mac,
        "key_hex": used_key_hex,
        "algorithm": "HMAC-SHA256",
        "message_preview": message[:40],
    }


def verify_hmac(message: str, key_hex: str, expected_hmac_hex: str) -> dict:
    """Verify an HMAC-SHA256 tag in constant time."""
    try:
        key_bytes = bytes.fromhex(key_hex.strip())
    except ValueError:
        key_bytes = key_hex.strip().encode("utf-8")

    computed = hmac.new(key_bytes, message.encode("utf-8"), hashlib.sha256).hexdigest()
    is_valid = hmac.compare_digest(
        computed.encode("utf-8"),
        expected_hmac_hex.strip().lower().encode("utf-8"),
    )
    return {
        "valid": is_valid,
        "algorithm": "HMAC-SHA256",
        "message": "HMAC verified — message is authentic and unmodified."
        if is_valid
        else "HMAC verification FAILED — message or key was tampered with.",
    }


# ---------------------------------------------------------------------------
# Additional Feature: AES-256-GCM Authenticated Encryption & Envelope Wrapping
# ---------------------------------------------------------------------------

def generate_aes256_key() -> bytes:
    """Generate a cryptographically secure random 256-bit AES key."""
    return secrets.token_bytes(32)


def encrypt_file_bytes(
    plaintext: bytes,
    dek: bytes,
    associated_data: Optional[bytes] = None,
) -> Tuple[bytes, bytes]:
    """
    Encrypt file bytes with AES-256-GCM using a unique 96-bit nonce.

    Returns:
        (ciphertext_with_tag, nonce_bytes)
        Note: AESGCM.encrypt appends the 16-byte authentication tag to ciphertext.
    """
    if len(dek) != 32:
        raise ValueError("AES-256-GCM requires a 32-byte (256-bit) key.")
    nonce = secrets.token_bytes(12)  # 96-bit unique nonce
    aesgcm = AESGCM(dek)
    ciphertext_with_tag = aesgcm.encrypt(nonce, plaintext, associated_data)
    return ciphertext_with_tag, nonce


def decrypt_file_bytes(
    ciphertext_with_tag: bytes,
    nonce: bytes,
    dek: bytes,
    associated_data: Optional[bytes] = None,
) -> bytes:
    """
    Decrypt AES-256-GCM ciphertext and verify the 128-bit authentication tag
    before returning any plaintext bytes.

    Raises InvalidTag if ciphertext, nonce, or associated_data was tampered with.
    """
    if len(dek) != 32:
        raise ValueError("AES-256-GCM requires a 32-byte (256-bit) key.")
    aesgcm = AESGCM(dek)
    return aesgcm.decrypt(nonce, ciphertext_with_tag, associated_data)


def wrap_dek(dek: bytes, master_key_hex: str) -> Tuple[str, str]:
    """
    Wrap (encrypt) a per-file AES-256 DEK using the server's Master KEK.
    Plaintext DEKs are NEVER stored in SQLite.
    """
    master_key = _decode_hex_key(master_key_hex, expected_bytes=32, label="Master encryption key")
    wrap_nonce = secrets.token_bytes(12)
    wrapped = AESGCM(master_key).encrypt(wrap_nonce, dek, b"securevault-dek-wrap")
    return (
        base64.b64encode(wrapped).decode("ascii"),
        base64.b64encode(wrap_nonce).decode("ascii"),
    )


def unwrap_dek(wrapped_dek_b64: str, wrap_nonce_b64: str, master_key_hex: str) -> bytes:
    """Unwrap a stored DEK using the server's Master KEK (raises InvalidTag on tampering)."""
    master_key = _decode_hex_key(master_key_hex, expected_bytes=32, label="Master encryption key")
    wrapped = base64.b64decode(wrapped_dek_b64)
    wrap_nonce = base64.b64decode(wrap_nonce_b64)
    return AESGCM(master_key).decrypt(wrap_nonce, wrapped, b"securevault-dek-wrap")


# ---------------------------------------------------------------------------
# Secure Random Key Generation (secrets module)
# ---------------------------------------------------------------------------

def generate_secure_key(length: int = 32, fmt: str = "hex") -> dict:
    """Generate a CSPRNG key using Python's secrets module."""
    if length < 16 or length > 512:
        raise ValueError("Key length must be between 16 and 512 bytes.")

    raw = secrets.token_bytes(length)
    fmt_clean = fmt.lower().strip()
    if fmt_clean == "hex":
        encoded = raw.hex()
    elif fmt_clean == "base64":
        encoded = base64.b64encode(raw).decode("ascii")
    elif fmt_clean == "urlsafe":
        encoded = secrets.token_urlsafe(length)
    else:
        raise ValueError("Format must be one of: hex, base64, urlsafe")

    return {
        "key": encoded,
        "format": fmt_clean,
        "length_bytes": length,
        "entropy_bits": length * 8,
    }


def get_supported_algorithms() -> list:
    """Return metadata about all cryptographic algorithms exposed by SecureVault."""
    return [
        {"id": key, **meta} for key, meta in SUPPORTED_HASH_ALGORITHMS.items()
    ] + [
        {
            "id": "aes-256-gcm",
            "name": "AES-256-GCM",
            "type": "Authenticated Encryption (AEAD)",
            "security": "secure",
            "output_bits": 256,
            "use_case": "Confidentiality + integrity for stored files with 96-bit nonces",
        },
        {
            "id": "hmac-sha256",
            "name": "HMAC-SHA256",
            "type": "Message Authentication Code",
            "security": "secure",
            "output_bits": 256,
            "use_case": "Authenticating file metadata and detecting unauthorized edits",
        },
    ]


__all__ = [
    "InvalidTag",
    "canonical_metadata_payload",
    "compare_hashes",
    "compute_all_file_digests",
    "compute_bytes_digest",
    "compute_metadata_hmac",
    "decrypt_file_bytes",
    "encrypt_file_bytes",
    "generate_aes256_key",
    "generate_hmac",
    "generate_secure_key",
    "get_supported_algorithms",
    "hash_password",
    "hash_text",
    "unwrap_dek",
    "verify_hmac",
    "verify_metadata_hmac",
    "verify_password",
    "wrap_dek",
]
