"""
routes/auth_decorators.py – JWT authentication decorator for protected routes.
"""

from functools import wraps
from flask import g, jsonify, request

from models.user import User
from services.auth_service import decode_and_verify_token


def token_required(fn):
    """Protect a route by requiring a valid, non-revoked Bearer JWT."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"success": False, "error": "Authentication required."}), 401

        token = auth_header.split(" ", 1)[1].strip()
        payload = decode_and_verify_token(token)
        if not payload:
            return jsonify({"success": False, "error": "Invalid or expired session token."}), 401

        try:
            user_id = int(payload["sub"])
        except (KeyError, ValueError, TypeError):
            return jsonify({"success": False, "error": "Invalid session token."}), 401

        user = User.query.filter_by(id=user_id, is_active=True).first()
        if not user:
            return jsonify({"success": False, "error": "User account not found or inactive."}), 401

        g.current_user = user
        g.token_jti = payload.get("jti")
        return fn(*args, **kwargs)

    return wrapper
