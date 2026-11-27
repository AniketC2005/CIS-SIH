"""
services/auth_service.py – User registration, Argon2 login, JWT & session management.
"""

import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

import jwt
from flask import current_app

from extensions import db
from models.activity_log import ActivityLog
from models.revoked_token import RevokedToken
from models.user import User
from services import crypto_service

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def log_activity(
    user_id: Optional[int],
    action: str,
    details: str,
    status: str = "success",
    algorithm: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> None:
    """Persist an audit trail entry in SQLite."""
    entry = ActivityLog(
        user_id=user_id,
        action=action,
        algorithm=algorithm,
        details=details,
        status=status,
        ip_address=ip_address,
    )
    db.session.add(entry)
    db.session.commit()


def register_user(username: str, email: str, password: str, ip_address: Optional[str] = None) -> Tuple[dict, int]:
    """Validate inputs, hash password with Argon2id, and create a new user."""
    username = (username or "").strip()
    email = (email or "").strip().lower()
    password = password or ""

    if not USERNAME_RE.match(username):
        return {"success": False, "error": "Username must be 3-32 alphanumeric/._- characters."}, 400
    if not EMAIL_RE.match(email) or len(email) > 120:
        return {"success": False, "error": "Please provide a valid email address."}, 400
    if len(password) < 8 or len(password) > 128:
        return {"success": False, "error": "Password must be between 8 and 128 characters."}, 400

    existing = User.query.filter((User.username == username) | (User.email == email)).first()
    if existing:
        return {"success": False, "error": "An account with that username or email already exists."}, 409

    # Hash password using Argon2id
    hashed = crypto_service.hash_password(password, algorithm="argon2")
    user = User(
        username=username,
        email=email,
        password_hash=hashed["hash"],
    )
    db.session.add(user)
    db.session.commit()

    log_activity(
        user_id=user.id,
        action="USER_REGISTER",
        algorithm="argon2",
        details="User account registered with Argon2id password hashing.",
        status="success",
        ip_address=ip_address,
    )

    return {
        "success": True,
        "message": "Account registered successfully.",
        "user": user.to_dict(),
    }, 201


def login_user(identifier: str, password: str, ip_address: Optional[str] = None) -> Tuple[dict, int]:
    """Verify credentials using Argon2id and issue a signed JWT session token."""
    identifier = (identifier or "").strip()
    password = password or ""

    if not identifier or not password:
        return {"success": False, "error": "Username/email and password are required."}, 400

    user = User.query.filter(
        (User.username == identifier) | (User.email == identifier.lower())
    ).first()

    if not user or not user.is_active:
        log_activity(
            user_id=None,
            action="USER_LOGIN",
            details="Failed login attempt for unknown or inactive account.",
            status="failure",
            ip_address=ip_address,
        )
        return {"success": False, "error": "Invalid credentials."}, 401

    verification = crypto_service.verify_password(password, user.password_hash)
    if not verification["valid"]:
        log_activity(
            user_id=user.id,
            action="USER_LOGIN",
            algorithm=verification["algorithm"],
            details="Failed login attempt (invalid password).",
            status="failure",
            ip_address=ip_address,
        )
        return {"success": False, "error": "Invalid credentials."}, 401

    now = datetime.now(timezone.utc)
    user.last_login = now
    db.session.commit()

    expiry_hours = current_app.config.get("JWT_EXPIRY_HOURS", 24)
    jti = uuid.uuid4().hex
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "jti": jti,
        "iat": now,
        "exp": now + timedelta(hours=expiry_hours),
    }
    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm=current_app.config.get("JWT_ALGORITHM", "HS256"),
    )

    log_activity(
        user_id=user.id,
        action="USER_LOGIN",
        algorithm=verification["algorithm"],
        details="User authenticated successfully.",
        status="success",
        ip_address=ip_address,
    )

    return {
        "success": True,
        "token": token,
        "user": user.to_dict(),
    }, 200


def logout_token(jti: str, user_id: int, ip_address: Optional[str] = None) -> Tuple[dict, int]:
    """Revoke the current JWT by adding its jti to the SQLite blocklist."""
    if jti and not RevokedToken.query.filter_by(jti=jti).first():
        db.session.add(RevokedToken(jti=jti))
        db.session.commit()

    log_activity(
        user_id=user_id,
        action="USER_LOGOUT",
        details="User session terminated and token revoked.",
        status="success",
        ip_address=ip_address,
    )
    return {"success": True, "message": "Logged out successfully."}, 200


def decode_and_verify_token(token: str) -> Optional[dict]:
    """Decode a JWT and verify it is neither expired nor revoked."""
    try:
        payload = jwt.decode(
            token,
            current_app.config["JWT_SECRET_KEY"],
            algorithms=[current_app.config.get("JWT_ALGORITHM", "HS256")],
        )
    except jwt.PyJWTError:
        return None

    jti = payload.get("jti")
    if not jti or RevokedToken.query.filter_by(jti=jti).first():
        return None

    return payload
