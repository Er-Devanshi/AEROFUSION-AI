"""
AEROFUSION AI — application package.

Registers all blueprints and shared configuration.
"""

import os
import secrets
import logging

from flask import Flask

# Load .env file if present (does nothing if file is missing)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv not installed; rely on real environment variables

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")
ALLOWED_EXTENSIONS = {"csv", "txt"}
ALLOWED_MIME_TYPES = {
    "text/csv", "text/plain", "application/csv",
    "application/vnd.ms-excel", "text/comma-separated-values",
}


def create_app() -> Flask:
    """Application factory — returns a fully configured Flask app."""
    _root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app = Flask(__name__,
                template_folder=os.path.join(_root, "templates"),
                static_folder=os.path.join(_root, "static"))
    app.secret_key = os.environ.get("AEROFUSION_SECRET", secrets.token_hex(32))
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024
    app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)

    # --- Register blueprints ---
    from aerofusion.routes.main    import main_bp
    from aerofusion.routes.api     import api_bp
    from aerofusion.routes.export  import export_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(api_bp,    url_prefix="/api")
    app.register_blueprint(export_bp)

    # --- Error handlers ---
    from aerofusion.errors import register_error_handlers
    register_error_handlers(app)

    # --- Template globals ---
    from aerofusion.security import generate_csrf_token
    app.jinja_env.globals["csrf_token"] = generate_csrf_token

    return app
