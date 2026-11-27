"""
app.py – SecureVault Flask application factory & entry point.

Initializes:
  - Environment variables (.env via python-dotenv)
  - Flask app & Config
  - SQLAlchemy ORM (SQLite)
  - Flask-CORS for Next.js frontend integration
  - Auth, Crypto, File, and Dashboard blueprints
  - Storage directories & sanitized JSON error handlers
"""

from pathlib import Path
from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS

# Load .env before importing Config so os.environ is populated
load_dotenv(Path(__file__).parent / ".env")

from config import get_config  # noqa: E402
from extensions import db  # noqa: E402


def create_app(config_name: str = None) -> Flask:
    """Application factory for SecureVault backend."""
    app = Flask(__name__)
    app.config.from_object(get_config(config_name))

    # Ensure dedicated storage directories exist
    Path(app.config["STORAGE_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["ENCRYPTED_DIR"]).mkdir(parents=True, exist_ok=True)

    # Enable CORS for the Next.js frontend and expose verification headers
    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=True,
        expose_headers=[
            "X-SecureVault-HMAC-Verified",
            "X-SecureVault-SHA256-Verified",
            "X-SecureVault-SHA256",
        ],
    )

    # Initialize SQLAlchemy and create tables
    db.init_app(app)
    with app.app_context():
        import models  # noqa: F401  registers all SQLAlchemy models
        db.create_all()

    # Register API blueprints
    from routes.auth_routes import auth_bp
    from routes.crypto_routes import crypto_bp
    from routes.file_routes import file_bp
    from routes.dashboard_routes import dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(crypto_bp)
    app.register_blueprint(file_bp)
    app.register_blueprint(dashboard_bp)

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "SecureVault API", "version": "1.0.0"}), 200

    # Sanitized JSON error handlers (never leak stack traces or internal paths)
    @app.errorhandler(400)
    def bad_request(_err):
        return jsonify({"success": False, "error": "Bad request."}), 400

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"success": False, "error": "Resource not found."}), 404

    @app.errorhandler(413)
    def payload_too_large(_err):
        return jsonify({"success": False, "error": "Uploaded file exceeds the 32 MB size limit."}), 413

    @app.errorhandler(500)
    def internal_error(_err):
        return jsonify({"success": False, "error": "An internal server error occurred."}), 500

    return app


if __name__ == "__main__":
    import os
    application = create_app()
    port = int(os.environ.get("PORT", 5000))
    application.run(host="0.0.0.0", port=port, debug=application.config.get("DEBUG", False))
