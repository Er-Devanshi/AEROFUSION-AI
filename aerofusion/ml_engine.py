"""
AEROFUSION AI — core ML / analytics engine.

All telemetry computation lives here, isolated from Flask routing.

New in wave 2:
  - Rolling Z-score anomaly detection alongside Isolation Forest
  - Per-anomaly feature contribution (which column deviated most)
  - Short-term linear regression forecast (altitude / velocity)
  - Spearman correlation alongside Pearson
"""

import csv
import math
import os
import datetime
import logging

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from scipy.stats import spearmanr

from aerofusion.utils import get_col, fmt_size

logger = logging.getLogger("aerofusion")


# ---------------------------------------------------------------------------
# Flight phase classification
# ---------------------------------------------------------------------------

def classify_flight_phases(df: pd.DataFrame) -> list:
    """
    Classify each row into Takeoff · Cruise · Descent · Anomaly.
    Uses numpy gradient on the altitude column.
    """
    alt_col = get_col(df, ["altitude", "alt", "height"])
    if alt_col is None or len(df) < 3:
        return ["Unknown"] * len(df)

    alts        = df[alt_col].ffill().values
    grad        = np.gradient(alts)
    phases      = []
    has_anomaly = "Anomaly" in df.columns

    for i in range(len(df)):
        if has_anomaly and df.iloc[i]["Anomaly"] == -1:
            phases.append("Anomaly")
        elif grad[i] > 0.5:
            phases.append("Takeoff")
        elif grad[i] < -0.5:
            phases.append("Descent")
        else:
            phases.append("Cruise")

    return phases


# ---------------------------------------------------------------------------
# Rolling Z-score anomaly detection
# ---------------------------------------------------------------------------

def rolling_zscore_anomalies(df: pd.DataFrame,
                              window: int = 20,
                              threshold: float = 3.0) -> pd.Series:
    """
    Flag rows where any numeric column's rolling Z-score exceeds *threshold*.
    Returns a boolean Series (True = anomaly) aligned with df.index.

    Uses a rolling mean/std with min_periods=3 so short datasets still work.
    """
    numeric_df = df.select_dtypes(include=["number"])
    flagged    = pd.Series(False, index=df.index)

    for col in numeric_df.columns:
        if col in ("Anomaly",):          # skip our own labels
            continue
        series    = numeric_df[col]
        roll_mean = series.rolling(window=window, min_periods=3, center=True).mean()
        roll_std  = series.rolling(window=window, min_periods=3, center=True).std()
        # avoid division by zero for constant columns
        roll_std  = roll_std.replace(0, np.nan).fillna(series.std() or 1)
        z_scores  = ((series - roll_mean) / roll_std).abs()
        flagged   = flagged | (z_scores > threshold)

    return flagged


# ---------------------------------------------------------------------------
# Per-anomaly feature contribution
# ---------------------------------------------------------------------------

def anomaly_feature_contributions(df: pd.DataFrame,
                                   anomaly_indices: list) -> list:
    """
    For each anomalous record, compute which numeric column deviated the most
    from its mean (in standard-deviation units) and return a ranked list.

    Returns a list of dicts:
      [{"record": idx, "top_feature": col, "z_score": float,
        "contributions": [{"feature": col, "z": float}, ...]}, ...]
    """
    numeric_df = df.select_dtypes(include=["number"])
    # exclude internal labels
    cols_to_use = [c for c in numeric_df.columns if c not in ("Anomaly",)]
    if not cols_to_use:
        return []

    means = numeric_df[cols_to_use].mean()
    stds  = numeric_df[cols_to_use].std().replace(0, 1)   # avoid /0

    results = []
    for idx in anomaly_indices:
        row      = numeric_df.loc[idx, cols_to_use]
        z_scores = ((row - means) / stds).abs().sort_values(ascending=False)
        contribs = [
            {"feature": feat, "z_score": round(float(z), 2)}
            for feat, z in z_scores.items()
        ]
        results.append({
            "record":       idx,
            "top_feature":  contribs[0]["feature"] if contribs else "N/A",
            "top_z_score":  contribs[0]["z_score"]  if contribs else 0.0,
            "contributions": contribs[:5],   # top 5 contributors
        })
    return results


# ---------------------------------------------------------------------------
# Short-term linear regression forecast
# ---------------------------------------------------------------------------

def compute_forecast(df: pd.DataFrame, n_steps: int = 10) -> dict:
    """
    Fit a simple linear regression on the last 30% of the time series
    (or at least 5 rows) for altitude and velocity, then project n_steps ahead.

    Returns a dict:
      {
        "altitude_forecast":  [{"step": int, "value": float}, ...],
        "velocity_forecast":  [{"step": int, "value": float}, ...],
        "fuel_alert":         str | None,   # warning if fuel runs out soon
        "altitude_trend":     "rising" | "falling" | "stable",
        "velocity_trend":     "rising" | "falling" | "stable",
      }
    """
    time_col = get_col(df, ["time", "timestamp"])
    alt_col  = get_col(df, ["altitude", "alt", "height"])
    vel_col  = get_col(df, ["velocity", "speed", "vel"])
    fuel_col = get_col(df, ["fuel", "fuel_level", "fuellevel"])

    result = {
        "altitude_forecast":  [],
        "velocity_forecast":  [],
        "fuel_alert":         None,
        "altitude_trend":     "stable",
        "velocity_trend":     "stable",
        "has_forecast":       False,
    }

    if time_col is None or len(df) < 5:
        return result

    # Convert times to numeric format
    times_col = df[time_col]
    if pd.api.types.is_numeric_dtype(times_col):
        times = times_col.values.astype(float)
    else:
        # Convert datetime strings to numeric seconds since start
        try:
            times_dt = pd.to_datetime(times_col, errors='coerce')
            valid_indices = ~times_dt.isna()
            if valid_indices.sum() < 2:
                return result  # Not enough valid timestamps
            times_numeric = (times_dt - times_dt.min()).dt.total_seconds().values
            # Replace NaN with interpolation
            if times_numeric[valid_indices].size > 0:
                valid_times = times_numeric[valid_indices]
                valid_idx = np.where(valid_indices)[0]
                times_numeric[~valid_indices] = np.interp(
                    np.where(~valid_indices)[0], valid_idx, valid_times
                )
            times = times_numeric.astype(float)
        except Exception:
            # If conversion fails, use row indices as time proxy
            times = np.arange(len(times_col), dtype=float)
    # Use the latter 30% of the series as the fitting window (min 5 rows)
    window_size = max(5, int(len(df) * 0.30))
    t_window    = times[-window_size:]
    # Normalise time to [0, 1] inside the window for numerical stability
    t_min, t_max = t_window[0], t_window[-1]
    t_range = t_max - t_min if t_max != t_min else 1.0
    t_norm  = (t_window - t_min) / t_range

    # Time step between the last two records
    dt = times[-1] - times[-2] if len(times) >= 2 else 1.0

    def _forecast_series(col_name):
        if col_name is None:
            return [], "stable"
        values = df[col_name].values[-window_size:].astype(float)
        if np.isnan(values).all():
            return [], "stable"
        # Replace NaN with interpolation
        nans  = np.isnan(values)
        ok    = ~nans
        if ok.sum() < 2:
            return [], "stable"
        values[nans] = np.interp(np.where(nans)[0], np.where(ok)[0], values[ok])

        # Fit linear model: value = a * t_norm + b
        coeffs = np.polyfit(t_norm, values, 1)   # [slope, intercept]
        slope  = coeffs[0]

        # Determine trend
        slope_pct = slope / (abs(np.mean(values)) or 1) * 100
        if   slope_pct >  2: trend = "rising"
        elif slope_pct < -2: trend = "falling"
        else:                 trend = "stable"

        # Project forward n_steps
        last_t_norm = 1.0   # normalised end of window
        step_norm   = (dt / t_range) if t_range > 0 else 0.01
        forecast    = []
        for i in range(1, n_steps + 1):
            proj_t   = last_t_norm + i * step_norm
            proj_val = np.polyval(coeffs, proj_t)
            forecast.append({
                "step":  i,
                "time":  round(float(times[-1] + i * dt), 2),
                "value": round(float(proj_val), 2),
            })
        return forecast, trend

    alt_forecast,  alt_trend  = _forecast_series(alt_col)
    vel_forecast,  vel_trend  = _forecast_series(vel_col)

    result["altitude_forecast"] = alt_forecast
    result["velocity_forecast"] = vel_forecast
    result["altitude_trend"]    = alt_trend
    result["velocity_trend"]    = vel_trend
    result["has_forecast"]      = bool(alt_forecast or vel_forecast)

    # Fuel depletion alert
    if fuel_col and len(df) > 4:
        fuel_vals = df[fuel_col].values[-window_size:].astype(float)
        ok = ~np.isnan(fuel_vals)
        if ok.sum() >= 2:
            t_fit  = t_norm[ok]
            f_fit  = fuel_vals[ok]
            coeffs = np.polyfit(t_fit, f_fit, 1)
            # When does fuel reach zero?
            # 0 = slope * t + intercept  =>  t = -intercept / slope
            if coeffs[0] < -0.001:   # fuel is actually decreasing
                t_zero_norm  = -coeffs[1] / coeffs[0]
                t_zero_real  = t_min + t_zero_norm * t_range
                steps_left   = (t_zero_real - times[-1]) / dt if dt > 0 else 0
                if 0 < steps_left < n_steps * 5:
                    result["fuel_alert"] = (
                        f"Fuel projected to reach zero in ~{round(steps_left)} records "
                        f"({round(float(t_zero_real - times[-1]), 1)} time units)."
                    )

    return result


# ---------------------------------------------------------------------------
# Main telemetry report engine
# ---------------------------------------------------------------------------

def compute_telemetry_report(filepath: str, relationships: list,
                              contamination: float = 0.02) -> dict:
    """
    Compute all flight telemetry statistics, health metrics, anomalies,
    AI insights, engineering calculations, and flight-phase labels.
    """
    # ---- Read file ---------------------------------------------------------
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            sample = f.read(1024)
        delimiter = csv.Sniffer().sniff(sample).delimiter
    except Exception:
        delimiter = ","

    df = pd.read_csv(filepath, delimiter=delimiter,
                     encoding="utf-8", on_bad_lines="skip")

    # ---- 1. Parameter statistics -------------------------------------------
    statistics = {}
    for relation in relationships:
        if " vs " not in relation:
            continue
        y, x = relation.split(" vs ", 1)
        if y in df.columns and pd.api.types.is_numeric_dtype(df[y]):
            mean_val = abs(df[y].mean())
            std_val  = df[y].std()
            if mean_val == 0:
                status = "Check"
            elif std_val < mean_val * 0.10:
                status = "Healthy"
            elif std_val < mean_val * 0.30:
                status = "Monitor"
            else:
                status = "Warning"
            statistics[y] = {
                "min":      round(df[y].min(), 2),
                "max":      round(df[y].max(), 2),
                "range":    round(df[y].max() - df[y].min(), 2),
                "mean":     round(df[y].mean(), 2),
                "variance": round(df[y].var(), 2),
                "std":      round(std_val, 2),
                "count":    int(len(df[y])),
                "status":   status,
            }

    # ---- 2. Isolation Forest anomaly detection -----------------------------
    anomaly_count   = 0
    anomaly_records = []
    critical_events = []
    outlier_pct     = 0.0
    feature_contributions = []

    numeric_df = df.select_dtypes(include=["number"])
    if len(numeric_df.columns) >= 2:
        contamination = max(0.005, min(contamination, 0.20))
        model         = IsolationForest(contamination=contamination, random_state=42)
        df["Anomaly"] = model.fit_predict(numeric_df)
        anomalies     = df[df["Anomaly"] == -1]
        anomaly_count = len(anomalies)
        outlier_pct   = (anomaly_count / len(df)) * 100 if len(df) > 0 else 0.0

        time_col = get_col(df, ["time", "timestamp"])
        alt_col  = get_col(df, ["altitude", "alt", "height"])
        vel_col  = get_col(df, ["velocity", "speed", "vel"])
        acc_col  = get_col(df, ["acceleration", "accel", "acc"])

        for index, row in anomalies.head(10).iterrows():
            anomaly_records.append(f"Record {index} detected as anomalous.")
            event = {"record": index, "severity": "Medium"}
            if acc_col and abs(row[acc_col]) > df[acc_col].mean() + 2 * df[acc_col].std():
                event["severity"] = "High"
            if time_col: event["time"]         = row[time_col]
            if alt_col:  event["altitude"]     = round(row[alt_col], 2)
            if vel_col:  event["velocity"]     = round(row[vel_col], 2)
            if acc_col:  event["acceleration"] = round(row[acc_col], 2)
            critical_events.append(event)

        # Per-anomaly feature contribution
        anomaly_idx           = anomalies.head(10).index.tolist()
        feature_contributions = anomaly_feature_contributions(df, anomaly_idx)

    # ---- 3. Rolling Z-score anomaly detection (second method) --------------
    zscore_flags    = pd.Series(False, index=df.index)
    zscore_count    = 0
    zscore_agreement = 0   # records flagged by BOTH methods

    if len(numeric_df.columns) >= 2:
        zscore_flags    = rolling_zscore_anomalies(df, window=20, threshold=3.0)
        zscore_count    = int(zscore_flags.sum())
        if "Anomaly" in df.columns:
            iso_flags       = df["Anomaly"] == -1
            zscore_agreement = int((iso_flags & zscore_flags).sum())

    df["ZScoreAnomaly"] = zscore_flags.astype(int)

    # ---- 4. Flight phase classification ------------------------------------
    flight_phases    = classify_flight_phases(df)
    df["FlightPhase"] = flight_phases
    phase_counts     = {p: flight_phases.count(p)
                        for p in ["Takeoff", "Cruise", "Descent", "Anomaly"]}

    # ---- 5. Health score ---------------------------------------------------
    total_cells   = df.size
    missing_cells = int(df.isnull().sum().sum())
    missing_pct   = (missing_cells / total_cells) * 100 if total_cells > 0 else 0.0

    num_numeric   = len(numeric_df.columns)
    corr_quality  = 100.0
    if num_numeric > 1:
        corr_matrix = numeric_df.corr().abs()
        logger.info("Correlation matrix: %d numeric columns", num_numeric)
        strong, total_pairs = 0, 0
        cols = list(corr_matrix.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                total_pairs += 1
                val = corr_matrix.loc[cols[i], cols[j]]
                if pd.notnull(val) and val > 0.5:
                    strong += 1
        corr_quality = (strong / total_pairs) * 100 if total_pairs > 0 else 100.0

    missing_ded = min(missing_pct * 2, 30)
    outlier_ded = min(outlier_pct * 3, 20)
    corr_ded    = 10 if (num_numeric > 1 and corr_quality < 20) else 0
    status_ded  = 0
    for val in statistics.values():
        status_ded += 10 if val["status"] == "Warning" else (5 if val["status"] == "Monitor" else 0)
    status_ded = min(status_ded, 30)

    health_score = int(max(0, 100 - (missing_ded + outlier_ded + corr_ded + status_ded)))
    if   health_score >= 90: system_status = "Excellent"
    elif health_score >= 80: system_status = "Healthy"
    elif health_score >= 60: system_status = "Warning"
    else:                    system_status = "Critical"

    # ---- 6. AI insights ----------------------------------------------------
    insights  = []
    time_col  = get_col(df, ["time", "timestamp"])
    alt_col   = get_col(df, ["altitude", "alt", "height"])
    vel_col   = get_col(df, ["velocity", "speed", "vel"])
    acc_col   = get_col(df, ["acceleration", "accel", "acc"])
    fuel_col  = get_col(df, ["fuel", "fuel_level", "fuellevel"])

    if alt_col and time_col:
        idx = df[alt_col].idxmax()
        insights.append(
            f"Maximum altitude of {round(df.loc[idx, alt_col], 2)} m reached at "
            f"Time {df.loc[idx, time_col]}."
        )
    if vel_col:
        max_v = df[vel_col].max()
        thr   = df[vel_col].mean() + 2 * df[vel_col].std()
        if max_v > thr:
            insights.append(f"Velocity exceeded statistical limits. Max: {round(max_v, 2)} m/s.")
    if acc_col:
        max_a = df[acc_col].max()
        spike = df[acc_col].mean() + 3 * df[acc_col].std()
        if max_a > spike:
            insights.append(f"Acceleration spike of {round(max_a, 2)} m/s² detected.")
    if fuel_col and len(df) > 1:
        drop = df[fuel_col].iloc[0] - df[fuel_col].iloc[-1]
        if drop > 0:
            insights.append(f"Fuel consumed: {round(drop, 2)} units over the flight.")

    insights.append(
        f"Flight phases: {phase_counts['Takeoff']} Takeoff · "
        f"{phase_counts['Cruise']} Cruise · "
        f"{phase_counts['Descent']} Descent · "
        f"{phase_counts['Anomaly']} Anomaly records."
    )

    # Anomaly method comparison insight
    if len(numeric_df.columns) >= 2:
        insights.append(
            f"Anomaly comparison: Isolation Forest flagged {anomaly_count} records · "
            f"Rolling Z-score flagged {zscore_count} records · "
            f"{zscore_agreement} flagged by both methods."
        )

    # ---- 7. Correlations — Pearson + Spearman ------------------------------
    correlations     = []
    strong_relations = []

    for relation in relationships:
        if " vs " not in relation:
            continue
        y, x = relation.split(" vs ", 1)
        if (x in df.columns and y in df.columns
                and pd.api.types.is_numeric_dtype(df[x])
                and pd.api.types.is_numeric_dtype(df[y])):
            pearson_r = round(df[x].corr(df[y]), 3)

            # Spearman (rank-order, catches non-linear monotonic relationships)
            try:
                sp_result = spearmanr(df[x].dropna(), df[y].dropna())
                spearman_r = round(float(sp_result.statistic), 3)
            except Exception:
                spearman_r = None

            if   abs(pearson_r) > 0.7:
                strength = "Strong"
                strong_relations.append(f"{x} and {y} are strongly related (Pearson r={pearson_r}).")
            elif abs(pearson_r) > 0.3:
                strength = "Moderate"
            else:
                strength = "Weak"

            correlations.append({
                "x":          x,
                "y":          y,
                "corr":       pearson_r,
                "spearman":   spearman_r,
                "strength":   strength,
            })

    if strong_relations:
        insights.append(f"Correlation summary: {strong_relations[0]}")
    if anomaly_count > 0:
        insights.append(
            f"Outlier alert: {anomaly_count} records ({round(outlier_pct, 1)}%) "
            f"flagged by Isolation Forest."
        )
    else:
        insights.append("Outlier diagnostics: No anomalous records detected.")
    insights.append(
        f"Data completeness: {missing_cells} missing cells detected."
        if missing_cells > 0 else "Data completeness: 100% — no missing parameters."
    )

    # ---- 8. Engineering metrics --------------------------------------------
    engineering_metrics = {}
    if time_col and len(df) > 1:
        # Handle both numeric and datetime timestamps
        try:
            times_col = df[time_col]
            # Try numeric subtraction first
            if pd.api.types.is_numeric_dtype(times_col):
                duration = round(times_col.max() - times_col.min(), 2)
            else:
                # Convert to datetime and calculate duration in seconds
                times_dt = pd.to_datetime(times_col, errors='coerce')
                valid_times = times_dt.dropna()
                if len(valid_times) >= 2:
                    duration = round((valid_times.max() - valid_times.min()).total_seconds(), 2)
                else:
                    duration = 0
            engineering_metrics["Flight Duration"] = f"{duration} s"
        except Exception:
            # Silently skip if duration cannot be calculated
            pass
    if alt_col:
        engineering_metrics["Maximum Altitude"] = f"{round(df[alt_col].max(), 2)} m"
        engineering_metrics["Average Altitude"]  = f"{round(df[alt_col].mean(), 2)} m"
    if vel_col:
        engineering_metrics["Maximum Velocity"] = f"{round(df[vel_col].max(), 2)} m/s"
        engineering_metrics["Average Velocity"]  = f"{round(df[vel_col].mean(), 2)} m/s"
    if acc_col:
        engineering_metrics["Maximum Acceleration"] = f"{round(df[acc_col].max(), 2)} m/s²"
        engineering_metrics["Average Acceleration"]  = f"{round(df[acc_col].mean(), 2)} m/s²"

    lat_col = get_col(df, ["latitude", "lat"])
    lon_col = get_col(df, ["longitude", "lon", "lng"])

    if lat_col and lon_col and len(df) > 1:
        def haversine(la1, lo1, la2, lo2):
            R  = 6_371_000
            p1 = math.radians(la1); p2 = math.radians(la2)
            dp = math.radians(la2 - la1); dl = math.radians(lo2 - lo1)
            a  = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
            return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        total_dist = 0.0
        lats = df[lat_col].values; lons = df[lon_col].values
        for i in range(len(df) - 1):
            if all(pd.notnull(v) for v in [lats[i], lons[i], lats[i+1], lons[i+1]]):
                total_dist += haversine(lats[i], lons[i], lats[i+1], lons[i+1])
        engineering_metrics["Distance Travelled"] = (
            f"{round(total_dist / 1000, 3)} km"
            if total_dist > 1000 else f"{round(total_dist, 1)} m"
        )

    if alt_col and time_col and len(df) > 1:
        alts  = df[alt_col].values
        times_col = df[time_col]
        
        # Convert times to numeric for calculations
        if pd.api.types.is_numeric_dtype(times_col):
            times = times_col.values
        else:
            # Convert datetime strings to seconds since start
            try:
                times_dt = pd.to_datetime(times_col, errors='coerce')
                times_numeric = (times_dt - times_dt.min()).dt.total_seconds().values
                times = times_numeric
            except Exception:
                # If conversion fails, use row indices as time proxy
                times = np.arange(len(times_col), dtype=float)
        
        climbs, descents = [], []
        for i in range(len(df) - 1):
            if pd.notnull(alts[i]) and pd.notnull(alts[i+1]) and pd.notnull(times[i]) and pd.notnull(times[i+1]):
                dt = times[i+1] - times[i]
                if dt > 0:
                    rate = (alts[i+1] - alts[i]) / dt
                    (climbs if rate > 0 else descents).append(abs(rate))
        engineering_metrics["Average Climb Rate"] = (
            f"{round(sum(climbs) / len(climbs) if climbs else 0, 2)} m/s"
        )
        engineering_metrics["Average Descent Rate"] = (
            f"{round(sum(descents) / len(descents) if descents else 0, 2)} m/s"
        )

    # ---- 9. Short-term forecast ---------------------------------------------
    forecast = compute_forecast(df, n_steps=10)
    if forecast.get("fuel_alert"):
        insights.insert(0, f"⚠️ FUEL WARNING: {forecast['fuel_alert']}")

    # ---- 10. Summary info --------------------------------------------------
    num_numeric_cols = len(df.select_dtypes(include=["number"]).columns)
    num_text_cols    = len(df.select_dtypes(exclude=["number"]).columns)
    delimiter_names  = {",": "Comma (,)", ";": "Semicolon (;)",
                        "|": "Pipe (|)", "\t": "Tab (\\t)"}
    delimiter_name   = delimiter_names.get(delimiter, f"Custom ({delimiter})")

    try:
        mtime       = os.path.getmtime(filepath)
        upload_time = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        upload_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        file_size_str = fmt_size(os.path.getsize(filepath))
    except Exception:
        file_size_str = "Unknown"

    summary_info = {
        "filename":       os.path.basename(filepath),
        "num_rows":       len(df),
        "delimiter_name": delimiter_name,
        "upload_time":    upload_time,
        "file_size":      file_size_str,
        "num_features":   len(df.columns),
        "num_numeric":    num_numeric_cols,
        "num_text":       num_text_cols,
    }

    return {
        "df":                      df,
        "statistics":              statistics,
        "anomaly_count":           anomaly_count,
        "anomaly_records":         anomaly_records,
        "critical_events":         critical_events,
        "feature_contributions":   feature_contributions,
        "zscore_count":            zscore_count,
        "zscore_agreement":        zscore_agreement,
        "health_score":            health_score,
        "system_status":           system_status,
        "insights":                insights,
        "correlations":            correlations,
        "strong_relations":        strong_relations,
        "engineering_metrics":     engineering_metrics,
        "summary_info":            summary_info,
        "phase_counts":            phase_counts,
        "flight_phases":           flight_phases,
        "forecast":                forecast,
    }
