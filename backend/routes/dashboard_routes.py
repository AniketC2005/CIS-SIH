"""
routes/dashboard_routes.py – Protected analytics & audit log endpoints.
"""

from datetime import datetime, timedelta, timezone
from flask import Blueprint, g, jsonify
from sqlalchemy import func

from extensions import db
from models.activity_log import ActivityLog
from models.crypto_operation import CryptoOperation
from models.file_record import FileRecord
from routes.auth_decorators import token_required

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.route("/stats", methods=["GET"])
@token_required
def stats():
    uid = g.current_user.id
    total_files = FileRecord.query.filter_by(user_id=uid).count()
    total_operations = CryptoOperation.query.filter_by(user_id=uid).count()
    algorithms_used = (
        db.session.query(func.count(func.distinct(CryptoOperation.algorithm)))
        .filter_by(user_id=uid)
        .scalar()
        or 0
    )
    recent_activity_count = ActivityLog.query.filter_by(user_id=uid).count()

    return jsonify({
        "success": True,
        "stats": {
            "total_files": total_files,
            "total_operations": total_operations,
            "algorithms_used": algorithms_used,
            "recent_activity_count": recent_activity_count,
        },
    }), 200


@dashboard_bp.route("/activity", methods=["GET"])
@token_required
def activity():
    uid = g.current_user.id
    logs = (
        ActivityLog.query.filter_by(user_id=uid)
        .order_by(ActivityLog.timestamp.desc())
        .limit(25)
        .all()
    )
    return jsonify({"success": True, "activity": [entry.to_dict() for entry in logs]}), 200


@dashboard_bp.route("/operations-chart", methods=["GET"])
@token_required
def operations_chart():
    uid = g.current_user.id
    today = datetime.now(timezone.utc).date()
    seven_days_ago = datetime.combine(today - timedelta(days=6), datetime.min.time(), tzinfo=timezone.utc)

    ops = (
        CryptoOperation.query.filter(
            CryptoOperation.user_id == uid,
            CryptoOperation.created_at >= seven_days_ago,
        ).all()
    )

    buckets = {}
    for offset in range(7):
        day_str = (today - timedelta(days=6 - offset)).isoformat()
        buckets[day_str] = {"date": day_str, "operations": 0, "encryptions": 0, "hashes": 0}

    for op in ops:
        day_str = op.created_at.date().isoformat()
        if day_str in buckets:
            buckets[day_str]["operations"] += 1
            if op.operation_type in {"encrypt", "decrypt"}:
                buckets[day_str]["encryptions"] += 1
            elif op.operation_type in {"hash", "hash_password", "verify"}:
                buckets[day_str]["hashes"] += 1

    return jsonify({"success": True, "data": list(buckets.values())}), 200


@dashboard_bp.route("/algorithm-distribution", methods=["GET"])
@token_required
def algorithm_distribution():
    uid = g.current_user.id
    rows = (
        db.session.query(CryptoOperation.algorithm, func.count(CryptoOperation.id))
        .filter_by(user_id=uid)
        .group_by(CryptoOperation.algorithm)
        .all()
    )
    distribution = [{"name": algo, "value": count} for algo, count in rows]
    return jsonify({"success": True, "data": distribution}), 200
