"""
routes/crypto_routes.py – Cryptographic utility endpoints (Hash, Password Hash, HMAC, KeyGen).
"""

from flask import Blueprint, g, jsonify, request

from extensions import db
from models.crypto_operation import CryptoOperation
from routes.auth_decorators import token_required
from services import crypto_service

crypto_bp = Blueprint("crypto", __name__, url_prefix="/api/crypto")


def _log_op(user_id: int, op_type: str, algo: str) -> None:
    db.session.add(
        CryptoOperation(user_id=user_id, operation_type=op_type, algorithm=algo)
    )
    db.session.commit()


@crypto_bp.route("/algorithms", methods=["GET"])
def list_algorithms():
    return jsonify({"success": True, "algorithms": crypto_service.get_supported_algorithms()}), 200


@crypto_bp.route("/hash", methods=["POST"])
@token_required
def hash_text():
    data = request.get_json(silent=True) or {}
    text = data.get("text")
    algorithm = data.get("algorithm", "sha256")
    if text is None or not isinstance(text, str):
        return jsonify({"success": False, "error": "Field 'text' (string) is required."}), 400

    try:
        result = crypto_service.hash_text(text, algorithm)
        _log_op(g.current_user.id, "hash", result["algorithm"])
        return jsonify({"success": True, **result}), 200
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400


@crypto_bp.route("/hash-file", methods=["POST"])
@token_required
def hash_uploaded_file():
    """Generate MD5, SHA-1, and SHA-256 digests of an uploaded file."""
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        return jsonify({"success": False, "error": "No file provided."}), 400

    raw_bytes = uploaded.read()
    if not raw_bytes:
        return jsonify({"success": False, "error": "Uploaded file is empty."}), 400

    digests = crypto_service.compute_all_file_digests(raw_bytes)
    _log_op(g.current_user.id, "hash", "sha256")
    return jsonify({
        "success": True,
        "digests": {
            "sha256": digests["sha256"],
            "md5": digests["md5"],
            "sha1": digests["sha1"],
        },
        "security_note": "SHA-256 is used for security verification; MD5 and SHA-1 are shown for educational comparison.",
    }), 200


@crypto_bp.route("/hash-password", methods=["POST"])
@token_required
def hash_password():
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")
    algorithm = data.get("algorithm", "argon2")
    try:
        result = crypto_service.hash_password(password, algorithm)
        _log_op(g.current_user.id, "hash_password", result["algorithm"])
        return jsonify({"success": True, **result}), 200
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400


@crypto_bp.route("/verify-password", methods=["POST"])
@token_required
def verify_password():
    data = request.get_json(silent=True) or {}
    password = data.get("password", "")
    stored_hash = data.get("hash", "")
    algorithm = data.get("algorithm")
    if not password or not stored_hash:
        return jsonify({"success": False, "error": "Both 'password' and 'hash' are required."}), 400

    result = crypto_service.verify_password(password, stored_hash, algorithm)
    return jsonify({"success": True, **result}), 200


@crypto_bp.route("/hmac", methods=["POST"])
@token_required
def generate_hmac():
    data = request.get_json(silent=True) or {}
    message = data.get("message")
    key = data.get("key")
    if message is None or not isinstance(message, str):
        return jsonify({"success": False, "error": "Field 'message' (string) is required."}), 400

    try:
        result = crypto_service.generate_hmac(message, key)
        _log_op(g.current_user.id, "hmac", "hmac-sha256")
        return jsonify({"success": True, **result}), 200
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400


@crypto_bp.route("/verify-hmac", methods=["POST"])
@token_required
def verify_hmac():
    data = request.get_json(silent=True) or {}
    message = data.get("message")
    key = data.get("key")
    expected_hmac = data.get("hmac")
    if not isinstance(message, str) or not key or not expected_hmac:
        return jsonify({"success": False, "error": "Fields 'message', 'key', and 'hmac' are required."}), 400

    result = crypto_service.verify_hmac(message, key, expected_hmac)
    return jsonify({"success": True, **result}), 200


@crypto_bp.route("/compare-hashes", methods=["POST"])
@token_required
def compare_hashes():
    data = request.get_json(silent=True) or {}
    hash1 = data.get("hash1", "")
    hash2 = data.get("hash2", "")
    if not hash1 or not hash2:
        return jsonify({"success": False, "error": "Both 'hash1' and 'hash2' are required."}), 400

    result = crypto_service.compare_hashes(hash1, hash2)
    return jsonify({"success": True, **result}), 200


@crypto_bp.route("/generate-key", methods=["POST"])
@token_required
def generate_key():
    data = request.get_json(silent=True) or {}
    length = data.get("length", 32)
    fmt = data.get("format", "hex")
    try:
        length_int = int(length)
        result = crypto_service.generate_secure_key(length_int, fmt)
        _log_op(g.current_user.id, "keygen", "secrets")
        return jsonify({"success": True, **result}), 200
    except (ValueError, TypeError) as exc:
        return jsonify({"success": False, "error": str(exc)}), 400
