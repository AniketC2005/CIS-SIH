"""
routes/auth_routes.py – User registration, login, logout, and session endpoints.
"""

from flask import Blueprint, g, jsonify, request

from models.user import User
from routes.auth_decorators import token_required
from services import auth_service

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

DEMO_USERNAME = "demo"
DEMO_EMAIL = "demo@securevault.local"
DEMO_PASSWORD = "DemoVault@123"


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    result, status = auth_service.register_user(
        username=data.get("username", ""),
        email=data.get("email", ""),
        password=data.get("password", ""),
        ip_address=request.remote_addr,
    )
    return jsonify(result), status


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    identifier = data.get("username") or data.get("email") or data.get("identifier") or ""
    result, status = auth_service.login_user(
        identifier=identifier,
        password=data.get("password", ""),
        ip_address=request.remote_addr,
    )
    return jsonify(result), status


@auth_bp.route("/logout", methods=["POST"])
@token_required
def logout():
    result, status = auth_service.logout_token(
        jti=g.token_jti,
        user_id=g.current_user.id,
        ip_address=request.remote_addr,
    )
    return jsonify(result), status


@auth_bp.route("/me", methods=["GET"])
@token_required
def me():
    return jsonify({"success": True, "user": g.current_user.to_dict()}), 200


@auth_bp.route("/demo-login", methods=["POST"])
def demo_login():
    """Ensure the seeded demo account exists (Argon2id-hashed) and issue a real JWT."""
    if not User.query.filter_by(username=DEMO_USERNAME).first():
        auth_service.register_user(
            username=DEMO_USERNAME,
            email=DEMO_EMAIL,
            password=DEMO_PASSWORD,
            ip_address=request.remote_addr,
        )

    result, status = auth_service.login_user(
        identifier=DEMO_USERNAME,
        password=DEMO_PASSWORD,
        ip_address=request.remote_addr,
    )
    return jsonify(result), status
