"""
AEROFUSION AI — SQLite analysis history.

Stores a lightweight record of every completed dashboard analysis so users
can see past runs on the home page without re-uploading.

Schema (single table):
    id            INTEGER PRIMARY KEY AUTOINCREMENT
    filename      TEXT
    num_rows      INTEGER
    health_score  INTEGER
    system_status TEXT
    anomaly_count INTEGER
    zscore_count  INTEGER
    phase_summary TEXT      (JSON: {"Takeoff": n, "Cruise": n, ...})
    analysed_at   TEXT      (ISO timestamp)
"""

import json
import logging
import os
import sqlite3
import datetime

logger = logging.getLogger("aerofusion")

# DB file lives next to the aerofusion package directory (project root)
_ROOT    = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH  = os.path.join(_ROOT, "aerofusion_history.db")

_CREATE_SQL = """
CREATE TABLE IF NOT EXISTS analysis_history (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    filename      TEXT    NOT NULL,
    num_rows      INTEGER NOT NULL,
    health_score  INTEGER NOT NULL,
    system_status TEXT    NOT NULL,
    anomaly_count INTEGER NOT NULL DEFAULT 0,
    zscore_count  INTEGER NOT NULL DEFAULT 0,
    phase_summary TEXT    NOT NULL DEFAULT '{}',
    analysed_at   TEXT    NOT NULL
);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the history table if it doesn't exist."""
    try:
        with _connect() as conn:
            conn.execute(_CREATE_SQL)
            conn.commit()
        logger.info("History DB ready: %s", DB_PATH)
    except Exception as exc:
        logger.error("History DB init failed: %s", exc)


def record_analysis(report: dict) -> None:
    """
    Insert a row into analysis_history from a compute_telemetry_report() result.
    Silently swallows errors so a DB failure never crashes the dashboard.
    """
    try:
        info         = report["summary_info"]
        phase_counts = report.get("phase_counts", {})
        row = {
            "filename":      info["filename"],
            "num_rows":      info["num_rows"],
            "health_score":  report["health_score"],
            "system_status": report["system_status"],
            "anomaly_count": report["anomaly_count"],
            "zscore_count":  report.get("zscore_count", 0),
            "phase_summary": json.dumps(phase_counts),
            "analysed_at":   datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        with _connect() as conn:
            conn.execute(
                """INSERT INTO analysis_history
                   (filename, num_rows, health_score, system_status,
                    anomaly_count, zscore_count, phase_summary, analysed_at)
                   VALUES
                   (:filename, :num_rows, :health_score, :system_status,
                    :anomaly_count, :zscore_count, :phase_summary, :analysed_at)""",
                row
            )
            conn.commit()
    except Exception as exc:
        logger.warning("Could not record analysis history: %s", exc)


def get_recent(limit: int = 10) -> list:
    """
    Return the most recent *limit* analysis runs as a list of dicts.
    Returns an empty list if the DB is unavailable.
    """
    try:
        with _connect() as conn:
            rows = conn.execute(
                """SELECT id, filename, num_rows, health_score, system_status,
                          anomaly_count, zscore_count, phase_summary, analysed_at
                   FROM analysis_history
                   ORDER BY id DESC
                   LIMIT ?""",
                (limit,)
            ).fetchall()
        result = []
        for row in rows:
            d               = dict(row)
            d["phase_summary"] = json.loads(d.get("phase_summary") or "{}")
            # Health colour for badge
            score = d["health_score"]
            d["badge_class"] = (
                "success"  if score >= 90 else
                "info"     if score >= 80 else
                "warning"  if score >= 60 else
                "danger"
            )
            result.append(d)
        return result
    except Exception as exc:
        logger.warning("Could not fetch history: %s", exc)
        return []


def delete_history_entry(entry_id: int) -> bool:
    """Delete a single history record by id. Returns True on success."""
    try:
        with _connect() as conn:
            conn.execute("DELETE FROM analysis_history WHERE id = ?", (entry_id,))
            conn.commit()
        return True
    except Exception as exc:
        logger.warning("Could not delete history entry %d: %s", entry_id, exc)
        return False
