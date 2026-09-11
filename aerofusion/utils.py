"""
AEROFUSION AI — shared utility helpers.
"""

import os
import pandas as pd

from aerofusion import ALLOWED_EXTENSIONS, ALLOWED_MIME_TYPES


# ---------------------------------------------------------------------------
# File helpers
# ---------------------------------------------------------------------------

def allowed_file(filename: str, mime: str) -> bool:
    """Validate file extension and MIME type."""
    ext_ok  = "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    mime_ok = mime.split(";")[0].strip().lower() in ALLOWED_MIME_TYPES
    return ext_ok or mime_ok


def fmt_size(n_bytes: int) -> str:
    """Format byte count as a human-readable string."""
    for unit in ("B", "KB", "MB", "GB"):
        if n_bytes < 1024:
            return f"{n_bytes:.1f} {unit}"
        n_bytes /= 1024
    return f"{n_bytes:.1f} TB"


# ---------------------------------------------------------------------------
# DataFrame helpers
# ---------------------------------------------------------------------------

def get_col(df: pd.DataFrame, names: list):
    """Find a DataFrame column matching any of *names* (case-insensitive)."""
    for name in names:
        for col in df.columns:
            if col.lower() == name.lower():
                return col
    return None
