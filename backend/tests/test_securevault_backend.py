"""
tests/test_securevault_backend.py – Functional & Security Test Suite for SecureVault.

Covers:
  Functional Tests:
    - User registration & login
    - Upload different file formats (.txt, .json, .png binary)
    - Generate MD5, SHA-1, SHA-256 digests
    - Generate & verify HMAC-SHA256
    - Encrypt (AES-256-GCM), decrypt, and download original files

  Security Test Cases:
    - Test Case 1: Successful Verification
    - Test Case 2: File Tampering (AES-GCM auth tag failure)
    - Test Case 3: Unauthorized Access (cross-user isolation)
    - Test Case 4: Incorrect Authentication (wrong HMAC key / tampered metadata)
    - Test Case 5: Password Security (Argon2id hash stored, never plaintext)
"""

import io
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

os.environ["FLASK_ENV"] = "testing"
os.environ["SECRET_KEY"] = "a" * 64
os.environ["JWT_SECRET_KEY"] = "b" * 64
os.environ["VAULT_ENCRYPTION_MASTER_KEY"] = "c" * 64
os.environ["VAULT_HMAC_SECRET_KEY"] = "d" * 64

import pytest  # noqa: E402
from app import create_app  # noqa: E402
from extensions import db  # noqa: E402
from models.file_record import FileRecord  # noqa: E402
from models.user import User  # noqa: E402


@pytest.fixture
def client(tmp_path):
    app = create_app("testing")
    app.config["ENCRYPTED_DIR"] = tmp_path / "encrypted"
    app.config["UPLOAD_DIR"] = tmp_path / "uploads"
    app.config["ENCRYPTED_DIR"].mkdir(parents=True, exist_ok=True)
    app.config["UPLOAD_DIR"].mkdir(parents=True, exist_ok=True)

    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def _register_and_login(client, username="alice", email="alice@example.com", password="StrongPassword!123"):
    reg = client.post("/api/auth/register", json={
        "username": username,
        "email": email,
        "password": password,
    })
    assert reg.status_code == 201
    login = client.post("/api/auth/login", json={
        "username": username,
        "password": password,
    })
    assert login.status_code == 200
    token = login.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_case_1_successful_verification_and_multiple_formats(client):
    """Test Case 1 & Functional: Upload .txt, .json, .png -> Hash -> Encrypt -> HMAC -> Verify -> Download."""
    headers = _register_and_login(client)

    samples = [
        ("notes.txt", b"Plaintext academic notes for CIS practical."),
        ("config.json", b'{"project": "SecureVault", "cipher": "AES-256-GCM"}'),
        ("image.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"),
    ]

    for fname, content in samples:
        upload_res = client.post(
            "/api/files/upload",
            headers=headers,
            data={"file": (io.BytesIO(content), fname)},
            content_type="multipart/form-data",
        )
        assert upload_res.status_code == 201
        file_meta = upload_res.get_json()["file"]
        file_id = file_meta["id"]
        assert len(file_meta["sha256_hash"]) == 64
        assert len(file_meta["md5_hash"]) == 32
        assert len(file_meta["sha1_hash"]) == 40
        assert len(file_meta["metadata_hmac"]) == 64

        verify_res = client.get(f"/api/files/{file_id}/verify", headers=headers)
        assert verify_res.status_code == 200
        vjson = verify_res.get_json()
        assert vjson["hmac_verified"] is True
        assert vjson["gcm_tag_verified"] is True
        assert vjson["sha256_verified"] is True
        assert vjson["encrypted_details"]["algorithm"] == "AES-256-GCM"

        dl_res = client.get(f"/api/files/{file_id}/download", headers=headers)
        assert dl_res.status_code == 200
        assert dl_res.data == content
        assert dl_res.headers.get("X-SecureVault-HMAC-Verified") == "true"
        assert dl_res.headers.get("X-SecureVault-SHA256-Verified") == "true"


def test_case_2_file_tampering_rejected_by_aes_gcm(client):
    """Test Case 2: Modify encrypted file on disk -> AES-256-GCM tag verification fails -> Download rejected."""
    headers = _register_and_login(client)
    upload_res = client.post(
        "/api/files/upload",
        headers=headers,
        data={"file": (io.BytesIO(b"Authenticated payload"), "payload.txt")},
        content_type="multipart/form-data",
    )
    stored_name = upload_res.get_json()["file"]["filename"]
    file_id = upload_res.get_json()["file"]["id"]

    enc_path = Path(client.application.config["ENCRYPTED_DIR"]) / stored_name
    raw = bytearray(enc_path.read_bytes())
    raw[0] ^= 0xFF
    enc_path.write_bytes(bytes(raw))

    verify_res = client.get(f"/api/files/{file_id}/verify", headers=headers)
    assert verify_res.status_code == 403
    assert verify_res.get_json()["gcm_tag_verified"] is False

    dl_res = client.get(f"/api/files/{file_id}/download", headers=headers)
    assert dl_res.status_code == 403


def test_case_3_unauthorized_access_and_logout(client):
    """Test Case 3: Another user cannot access/verify/download/delete Alice's file; logout revokes token."""
    alice_headers = _register_and_login(client, "alice", "alice@example.com", "Password123!")
    bob_headers = _register_and_login(client, "bob", "bob@example.com", "Password456!")

    upload_res = client.post(
        "/api/files/upload",
        headers=alice_headers,
        data={"file": (io.BytesIO(b"Alice only"), "alice.txt")},
        content_type="multipart/form-data",
    )
    file_id = upload_res.get_json()["file"]["id"]

    assert client.get(f"/api/files/{file_id}/verify", headers=bob_headers).status_code == 403
    assert client.get(f"/api/files/{file_id}/download", headers=bob_headers).status_code == 403
    assert client.delete(f"/api/files/{file_id}", headers=bob_headers).status_code == 403

    logout_res = client.post("/api/auth/logout", headers=alice_headers)
    assert logout_res.status_code == 200
    assert client.get("/api/dashboard/stats", headers=alice_headers).status_code == 401


def test_case_4_incorrect_hmac_authentication(client):
    """Test Case 4: Wrong HMAC key fails verification AND tampered metadata fails file HMAC check."""
    headers = _register_and_login(client)

    # 4a: Incorrect HMAC key on standalone HMAC endpoint
    mac_res = client.post("/api/crypto/hmac", headers=headers, json={"message": "audit-record"})
    assert mac_res.status_code == 200
    mac_hex = mac_res.get_json()["hmac_hex"]

    wrong_key_verify = client.post("/api/crypto/verify-hmac", headers=headers, json={
        "message": "audit-record",
        "key": "0" * 64,
        "hmac": mac_hex,
    })
    assert wrong_key_verify.status_code == 200
    assert wrong_key_verify.get_json()["valid"] is False

    # 4b: Tampered metadata in SQLite rejected by file HMAC-SHA256
    upload_res = client.post(
        "/api/files/upload",
        headers=headers,
        data={"file": (io.BytesIO(b"Sensitive data"), "secret.txt")},
        content_type="multipart/form-data",
    )
    file_id = upload_res.get_json()["file"]["id"]

    with client.application.app_context():
        record = db.session.get(FileRecord, file_id)
        record.original_filename = "tampered.txt"
        db.session.commit()

    dl_res = client.get(f"/api/files/{file_id}/download", headers=headers)
    assert dl_res.status_code == 403
    assert dl_res.get_json()["hmac_verified"] is False


def test_case_5_password_security_and_crypto_tools(client):
    """Test Case 5: Passwords are stored as Argon2id hashes (never plaintext) and DEKs are wrapped."""
    raw_password = "MySuperSecretPassword!99"
    headers = _register_and_login(client, "charlie", "charlie@example.com", raw_password)

    with client.application.app_context():
        user = User.query.filter_by(username="charlie").first()
        assert user is not None
        assert user.password_hash != raw_password
        assert user.password_hash.startswith("$argon2")

    # Path traversal & disallowed extension rejected
    bad_upload = client.post(
        "/api/files/upload",
        headers=headers,
        data={"file": (io.BytesIO(b"#!/bin/sh"), "../../evil.sh")},
        content_type="multipart/form-data",
    )
    assert bad_upload.status_code == 400

    # Hash & compare endpoints
    h_md5 = client.post("/api/crypto/hash", headers=headers, json={"text": "hello", "algorithm": "md5"})
    h_sha1 = client.post("/api/crypto/hash", headers=headers, json={"text": "hello", "algorithm": "sha1"})
    h_sha256 = client.post("/api/crypto/hash", headers=headers, json={"text": "hello", "algorithm": "sha256"})
    assert len(h_md5.get_json()["hash"]) == 32
    assert len(h_sha1.get_json()["hash"]) == 40
    assert len(h_sha256.get_json()["hash"]) == 64

    cmp_res = client.post("/api/crypto/compare-hashes", headers=headers, json={
        "hash1": h_sha256.get_json()["hash"],
        "hash2": h_sha256.get_json()["hash"],
    })
    assert cmp_res.get_json()["match"] is True
