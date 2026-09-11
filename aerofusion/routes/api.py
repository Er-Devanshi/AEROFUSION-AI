"""
AEROFUSION AI — API Blueprint.

Provides JSON/data endpoints consumed by the dashboard JS.
  GET  /api/telemetry/<filename>  — full telemetry records (lazy-load for simulation)
"""

import csv
import logging
import os

import pandas as pd
from flask import Blueprint, current_app, jsonify
from werkzeug.utils import secure_filename

logger = logging.getLogger("aerofusion")
api_bp = Blueprint("api", __name__)


@api_bp.route("/telemetry/<filename>")
def telemetry(filename):
    """Return all telemetry rows as JSON for the live simulation panel."""
    safe_name = secure_filename(filename)
    filepath  = os.path.join(current_app.config["UPLOAD_FOLDER"], safe_name)

    if not os.path.exists(filepath):
        return jsonify({"error": "File not found"}), 404

    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            sample = f.read(1024)
        delimiter = csv.Sniffer().sniff(sample).delimiter
    except Exception:
        delimiter = ","

    try:
        df = pd.read_csv(filepath, delimiter=delimiter,
                         encoding="utf-8", on_bad_lines="skip")
    except Exception as exc:
        logger.error("API telemetry read failed for %s: %s", safe_name, exc)
        return jsonify({"error": str(exc)}), 500

    return jsonify(df.to_dict(orient="records"))
