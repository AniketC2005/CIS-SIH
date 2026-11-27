"""
routes/file_routes.py – Protected file upload, encryption, verification, download, and deletion.
"""

import io
from flask import Blueprint, g, jsonify, request, send_file

from routes.auth_decorators import token_required
from services import file_service

file_bp = Blueprint("files", __name__, url_prefix="/api/files")


@file_bp.route("/", methods=["GET"])
@token_required
def list_files():
    files = file_service.list_user_files(g.current_user.id)
    return jsonify({"success": True, "files": files}), 200


@file_bp.route("/upload", methods=["POST"])
@file_bp.route("/encrypt", methods=["POST"])
@token_required
def upload_and_encrypt():
    uploaded = request.files.get("file")
    result, status = file_service.upload_and_encrypt_file(
        file_storage=uploaded,
        user_id=g.current_user.id,
        ip_address=request.remote_addr,
    )
    return jsonify(result), status


@file_bp.route("/<int:file_id>/verify", methods=["GET", "POST"])
@token_required
def verify_file(file_id: int):
    result, status = file_service.verify_file_integrity(
        file_id=file_id,
        user_id=g.current_user.id,
        ip_address=request.remote_addr,
    )
    return jsonify(result), status


@file_bp.route("/<int:file_id>/download", methods=["GET", "POST"])
@file_bp.route("/decrypt/<int:file_id>", methods=["POST"])
@token_required
def download_file(file_id: int):
    plaintext, record, report, status = file_service.decrypt_for_download(
        file_id=file_id,
        user_id=g.current_user.id,
        ip_address=request.remote_addr,
    )
    if status != 200 or plaintext is None or record is None:
        return jsonify(report), status

    response = send_file(
        io.BytesIO(plaintext),
        mimetype=record.mime_type or "application/octet-stream",
        as_attachment=True,
        download_name=record.original_filename,
    )
    # Expose verification headers so the frontend can display cryptographic checks
    response.headers["X-SecureVault-HMAC-Verified"] = "true"
    response.headers["X-SecureVault-SHA256-Verified"] = "true"
    response.headers["X-SecureVault-SHA256"] = record.sha256_hash
    return response


@file_bp.route("/<int:file_id>", methods=["DELETE"])
@token_required
def delete_file(file_id: int):
    result, status = file_service.delete_user_file(
        file_id=file_id,
        user_id=g.current_user.id,
        ip_address=request.remote_addr,
    )
    return jsonify(result), status
