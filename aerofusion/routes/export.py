"""
AEROFUSION AI — export Blueprint.

Handles all file-download routes:
  POST /download_report    — PDF intelligence report
  POST /export_anomalies   — CSV of Isolation Forest anomaly rows
  GET  /download/<filename> — raw file download (legacy)
"""

import csv
import logging
import os

import pandas as pd
from flask import (Blueprint, abort, current_app, make_response,
                   render_template, request)
from sklearn.ensemble import IsolationForest
from werkzeug.utils import secure_filename

from aerofusion.ml_engine import compute_telemetry_report
from aerofusion.pdf_report import generate_pdf
from aerofusion.security   import validate_csrf
from aerofusion.utils      import fmt_size

logger    = logging.getLogger("aerofusion")
export_bp = Blueprint("export", __name__)


def _filepath(filename: str) -> str:
    return os.path.join(current_app.config["UPLOAD_FOLDER"], filename)


# ---------------------------------------------------------------------------
# PDF report
# ---------------------------------------------------------------------------

@export_bp.route("/download_report", methods=["POST"])
def download_report():
    if not validate_csrf(request.form.get("csrf_token", "")):
        abort(400)

    filename      = request.form.get("filename", "")
    relationships = request.form.getlist("relationships")
    if not filename:
        abort(400)

    safe_name = secure_filename(filename)
    filepath  = _filepath(safe_name)
    if not os.path.exists(filepath):
        return render_template("error.html", code=404, message="Source file not found."), 404

    try:
        contamination = max(0.01, min(float(request.form.get("contamination", 0.02)), 0.20))
    except (ValueError, TypeError):
        contamination = 0.02

    report   = compute_telemetry_report(filepath, relationships, contamination)
    pdf_data = generate_pdf(report, safe_name, contamination)

    response = make_response(pdf_data)
    response.headers["Content-Type"] = "application/pdf"
    response.headers["Content-Disposition"] = (
        f"attachment; filename=Aerofusion_Report_{safe_name}.pdf"
    )
    logger.info("PDF report generated: %s", safe_name)
    return response


# ---------------------------------------------------------------------------
# CSV anomaly export
# ---------------------------------------------------------------------------

@export_bp.route("/export_anomalies", methods=["POST"])
def export_anomalies():
    if not validate_csrf(request.form.get("csrf_token", "")):
        abort(400)

    filename = request.form.get("filename", "")
    if not filename:
        abort(400)

    safe_name = secure_filename(filename)
    filepath  = _filepath(safe_name)
    if not os.path.exists(filepath):
        return render_template("error.html", code=404, message="Source file not found."), 404

    try:
        contamination = max(0.01, min(float(request.form.get("contamination", 0.02)), 0.20))
    except (ValueError, TypeError):
        contamination = 0.02

    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            sample = f.read(1024)
        delimiter = csv.Sniffer().sniff(sample).delimiter
    except Exception:
        delimiter = ","

    df         = pd.read_csv(filepath, delimiter=delimiter,
                              encoding="utf-8", on_bad_lines="skip")
    numeric_df = df.select_dtypes(include=["number"])

    if len(numeric_df.columns) < 2:
        return render_template(
            "error.html", code=400,
            message="Not enough numeric columns for anomaly detection."
        ), 400

    model         = IsolationForest(contamination=contamination, random_state=42)
    df["Anomaly"] = model.fit_predict(numeric_df)
    anomaly_df    = df[df["Anomaly"] == -1].drop(columns=["Anomaly"])

    from io import BytesIO
    buf = BytesIO()
    anomaly_df.to_csv(buf, index=True, encoding="utf-8")
    buf.seek(0)

    response = make_response(buf.getvalue())
    response.headers["Content-Type"] = "text/csv"
    response.headers["Content-Disposition"] = f"attachment; filename=anomalies_{safe_name}"
    logger.info("Exported %d anomaly rows from %s", len(anomaly_df), safe_name)
    return response


# ---------------------------------------------------------------------------
# Legacy raw file download
# ---------------------------------------------------------------------------

@export_bp.route("/download/<filename>")
def download_converted(filename):
    safe_name = secure_filename(filename)
    filepath  = _filepath(safe_name)
    if not os.path.exists(filepath):
        return render_template("error.html", code=404, message="File not found."), 404
    with open(filepath, "rb") as f:
        data = f.read()
    response = make_response(data)
    response.headers["Content-Type"] = "text/csv"
    response.headers["Content-Disposition"] = f"attachment; filename={safe_name}"
    return response
