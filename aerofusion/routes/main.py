"""
AEROFUSION AI — main Blueprint.

Handles all user-facing HTML routes:
  /             home / upload form
  /upload       file ingestion
  /analyze      column browser
  /relationships  pair selector
  /visualize    full dashboard
  /generate_visualization  AI-recommendation quick view
  /convert      legacy redirect
"""

import csv
import logging
import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from flask import (Blueprint, abort, current_app, redirect,
                   render_template, request, url_for)
from sklearn.decomposition import PCA
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from werkzeug.utils import secure_filename

from aerofusion.ml_engine import compute_telemetry_report
from aerofusion.security  import validate_csrf
from aerofusion.utils     import allowed_file, fmt_size, get_col

logger   = logging.getLogger("aerofusion")
main_bp  = Blueprint("main", __name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _filepath(filename: str) -> str:
    return os.path.join(current_app.config["UPLOAD_FOLDER"], filename)


def _read_df(filepath: str):
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            sample = f.read(1024)
        delimiter = csv.Sniffer().sniff(sample).delimiter
    except Exception:
        delimiter = ","
    return pd.read_csv(filepath, delimiter=delimiter,
                       encoding="utf-8", on_bad_lines="skip"), delimiter


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@main_bp.route("/")
def home():
    return render_template("home.html")


@main_bp.route("/upload", methods=["POST"])
def upload_file():
    if not validate_csrf(request.form.get("csrf_token", "")):
        abort(400)
    if "file" not in request.files:
        abort(400)

    file = request.files["file"]
    if not file or file.filename == "":
        abort(400)

    if not allowed_file(file.filename, file.content_type or ""):
        return render_template(
            "error.html", code=400,
            message="Invalid file type. Please upload a .csv or .txt telemetry file."
        ), 400

    filename = secure_filename(file.filename)
    filepath = _filepath(filename)
    file.save(filepath)
    logger.info("Uploaded: %s (%s)", filename, fmt_size(os.path.getsize(filepath)))
    return redirect(url_for("main.analyze_file", filename=filename))


@main_bp.route("/analyze/<filename>")
def analyze_file(filename):
    safe_name = secure_filename(filename)
    filepath  = _filepath(safe_name)
    if not os.path.exists(filepath):
        return render_template("error.html", code=404,
                               message=f"File '{safe_name}' not found."), 404
    try:
        df, char_delim = _read_df(filepath)
    except Exception as exc:
        logger.error("Parse error %s: %s", safe_name, exc)
        return render_template("error.html", code=400,
                               message="Could not parse file. Check format."), 400

    delimiter_names = {",": "Comma (,)", ";": "Semicolon (;)",
                       "|": "Pipe (|)", "\t": "Tab (\\t)"}
    delimiter_name  = delimiter_names.get(char_delim, f"Custom ({char_delim})")
    column_info = {
        col: ("Numeric" if pd.api.types.is_numeric_dtype(df[col]) else "Text")
        for col in df.columns
    }
    return render_template("analysis.html", column_info=column_info,
                           filename=safe_name, delimiter_name=delimiter_name)


@main_bp.route("/relationships", methods=["POST"])
def relationships():
    if not validate_csrf(request.form.get("csrf_token", "")):
        abort(400)
    filename  = request.form.get("filename", "")
    x_columns = request.form.getlist("x_columns")
    y_columns = request.form.getlist("y_columns")
    if not filename:
        abort(400)
    rel_list = [f"{y} vs {x}" for x in x_columns for y in y_columns]
    return render_template("relationships.html",
                           relationships=rel_list,
                           filename=secure_filename(filename))


@main_bp.route("/visualize", methods=["POST"])
def visualize():
    if not validate_csrf(request.form.get("csrf_token", "")):
        abort(400)

    filename      = request.form.get("filename", "")
    relationships = request.form.getlist("relationships")
    scaling       = request.form.get("scaling", "none")
    graph_type    = request.form.get("graph_type", "line")
    try:
        contamination = max(0.01, min(float(request.form.get("contamination", 0.02)), 0.20))
    except (ValueError, TypeError):
        contamination = 0.02

    safe_name = secure_filename(filename)
    filepath  = _filepath(safe_name)
    if not os.path.exists(filepath):
        return render_template("error.html", code=404,
                               message=f"File '{safe_name}' not found."), 404

    report     = compute_telemetry_report(filepath, relationships, contamination)
    df         = report["df"]
    numeric_df = df.select_dtypes(include=["number"])

    # ---- 1. Main chart -----------------------------------------------------
    fig = go.Figure()
    for relation in relationships:
        if " vs " not in relation:
            continue
        y, x = relation.split(" vs ", 1)
        if (x in df.columns and y in df.columns
                and pd.api.types.is_numeric_dtype(df[x])
                and pd.api.types.is_numeric_dtype(df[y])):
            xd, yd = df[x].copy(), df[y].copy()
            if scaling == "minmax":
                xd = MinMaxScaler().fit_transform(df[[x]]).flatten()
                yd = MinMaxScaler().fit_transform(df[[y]]).flatten()
            elif scaling == "standard":
                xd = StandardScaler().fit_transform(df[[x]]).flatten()
                yd = StandardScaler().fit_transform(df[[y]]).flatten()
            if   graph_type == "line":    fig.add_trace(go.Scatter(x=xd, y=yd, mode="lines",   name=relation))
            elif graph_type == "scatter": fig.add_trace(go.Scatter(x=xd, y=yd, mode="markers", name=relation))
            elif graph_type == "bar":     fig.add_trace(go.Bar(x=xd, y=yd, name=relation))

    fig.update_layout(margin={"t": 40, "b": 40, "l": 40, "r": 40},
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    graph_html = fig.to_html(full_html=False)

    # ---- 2. Heatmap --------------------------------------------------------
    heatmap_html = ""
    if len(numeric_df.columns) > 1:
        clean  = numeric_df.apply(pd.to_numeric, errors="coerce").dropna(axis=1, how="all")
        corr   = clean.corr().fillna(0)
        labels = corr.columns.tolist()
        hmap   = go.Figure(data=go.Heatmap(
            z=corr.values.tolist(), x=labels, y=corr.index.tolist(),
            colorscale="Plasma", zmin=-1, zmax=1,
            text=corr.round(2).values.tolist(), texttemplate="%{text}"
        ))
        hmap.update_layout(title="Correlation Heatmap", height=500,
                           xaxis=dict(side="bottom"), yaxis=dict(autorange="reversed"),
                           paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        heatmap_html = hmap.to_html(full_html=False, include_plotlyjs=False)

    # ---- 3. PCA ------------------------------------------------------------
    pca_plot_html = pc1_contributions = pc2_contributions = None
    pc1_summary = pc2_summary = "PCA requires at least 3 numeric columns."
    pc1_contributions = []
    pc2_contributions = []
    pca_explained_variance = None
    pca_total_variance = None

    if len(numeric_df.columns) >= 3:
        scaled = StandardScaler().fit_transform(numeric_df)
        pca    = PCA(n_components=2)
        result = pca.fit_transform(scaled)
        
        # Calculate explained variance
        pca_explained_variance = [round(v * 100, 2) for v in pca.explained_variance_ratio_]
        pca_total_variance = round(sum(pca_explained_variance), 2)
        
        names  = numeric_df.columns
        pc1_contributions = sorted(
            [{"feature": f, "weight": round(abs(v)*100, 2)} for f, v in zip(names, pca.components_[0])],
            key=lambda x: x["weight"], reverse=True)
        pc2_contributions = sorted(
            [{"feature": f, "weight": round(abs(v)*100, 2)} for f, v in zip(names, pca.components_[1])],
            key=lambda x: x["weight"], reverse=True)
        top1 = [x["feature"] for x in pc1_contributions[:3]]
        top2 = [x["feature"] for x in pc2_contributions[:3]]
        pc1_summary = f"PC1 ({pca_explained_variance[0]}%) is primarily influenced by {', '.join(top1)}."
        pc2_summary = f"PC2 ({pca_explained_variance[1]}%) is primarily influenced by {', '.join(top2)}."
        pca_df = pd.DataFrame(result, columns=["PC1", "PC2"])
        pca_df["Record_ID"] = df.index
        if "FlightPhase" in df.columns:
            pca_df["FlightPhase"] = df["FlightPhase"].values
            pca_fig = px.scatter(pca_df, x="PC1", y="PC2", color="FlightPhase",
                                 color_discrete_map={"Takeoff": "#198754", "Cruise": "#0d6efd",
                                                     "Descent": "#ffc107", "Anomaly": "#dc3545"},
                                 hover_data=["Record_ID", "FlightPhase"],
                                 title="PCA (coloured by Flight Phase)")
        else:
            pca_fig = px.scatter(pca_df, x="PC1", y="PC2",
                                 hover_data=["Record_ID"], title="PCA Telemetry")
        pca_fig.update_layout(height=500, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        pca_plot_html = pca_fig.to_html(full_html=False)
    else:
        pca_plot_html = "<div class='alert alert-warning mb-0'>PCA requires at least 3 numeric columns.</div>"

    # ---- 4. Anomaly timeline -----------------------------------------------
    anomaly_plot_html = ""
    if len(numeric_df.columns) >= 2 and "Anomaly" in df.columns:
        t_col = get_col(df, ["time", "timestamp"]) or numeric_df.columns[0]
        tgt   = df.columns[1] if len(df.columns) > 1 else df.columns[0]
        af = px.scatter(df, x=t_col, y=tgt,
                        color=df["Anomaly"].astype(str),
                        color_discrete_map={"1": "#198754", "-1": "#dc3545"},
                        title="Anomaly Detection Timeline")
        af.update_layout(height=450, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        anomaly_plot_html = af.to_html(full_html=False)

    # ---- 5. Flight phase chart ---------------------------------------------
    phase_chart_html = ""
    if "FlightPhase" in df.columns:
        t_col = get_col(df, ["time", "timestamp"])
        a_col = get_col(df, ["altitude", "alt", "height"])
        if t_col and a_col:
            pf = px.scatter(df, x=t_col, y=a_col, color="FlightPhase",
                            color_discrete_map={"Takeoff": "#198754", "Cruise": "#0d6efd",
                                                "Descent": "#ffc107",  "Anomaly": "#dc3545"},
                            title="Flight Phase Timeline")
            pf.update_layout(height=400, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
            phase_chart_html = pf.to_html(full_html=False)

    # ---- 6. GPS 2D + 3D ----------------------------------------------------
    map_html = map3d_html = ""
    lat_col = get_col(df, ["latitude", "lat"])
    lon_col = get_col(df, ["longitude", "lon", "lng"])
    alt_col = get_col(df, ["altitude", "alt", "height"])

    if lat_col and lon_col:
        fm = px.line_mapbox(df, lat=lat_col, lon=lon_col,
                            zoom=8, title="GPS Flight Path")
        for spec in [
            dict(lat=df[lat_col], lon=df[lon_col], mode="markers",
                 marker=go.scattermapbox.Marker(size=5, color="#0d6efd"),
                 name="Waypoints", hoverinfo="skip"),
            dict(lat=[df[lat_col].iloc[0]], lon=[df[lon_col].iloc[0]],
                 mode="markers+text", marker=go.scattermapbox.Marker(size=14, color="green"),
                 text=["Start"], textposition="top right", name="Start"),
            dict(lat=[df[lat_col].iloc[-1]], lon=[df[lon_col].iloc[-1]],
                 mode="markers+text", marker=go.scattermapbox.Marker(size=14, color="red"),
                 text=["End"], textposition="top right", name="End"),
            dict(lat=[df[lat_col].iloc[0]], lon=[df[lon_col].iloc[0]],
                 mode="markers", marker=go.scattermapbox.Marker(size=14, color="#e83e8c"),
                 name="Current Position"),
        ]:
            fm.add_trace(go.Scattermapbox(**spec))
        fm.update_layout(mapbox_style="open-street-map",
                         margin={"r": 0, "t": 40, "l": 0, "b": 0}, height=450,
                         paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
        map_html = fm.to_html(full_html=False)

        if alt_col:
            f3 = go.Figure()
            PHASE_COLORS = {"Takeoff": "#198754", "Cruise": "#0d6efd",
                            "Descent": "#ffc107",  "Anomaly": "#dc3545", "Unknown": "#6c757d"}
            if "FlightPhase" in df.columns:
                for phase, color in PHASE_COLORS.items():
                    mask = df["FlightPhase"] == phase
                    if mask.any():
                        seg = df[mask]
                        f3.add_trace(go.Scatter3d(
                            x=seg[lon_col], y=seg[lat_col], z=seg[alt_col],
                            mode="lines+markers",
                            marker=dict(size=3, color=color),
                            line=dict(color=color, width=3),
                            name=phase
                        ))
            else:
                f3.add_trace(go.Scatter3d(
                    x=df[lon_col], y=df[lat_col], z=df[alt_col],
                    mode="lines+markers",
                    marker=dict(size=3, color="#0d6efd"),
                    line=dict(color="#0d6efd", width=3),
                    name="Flight Path"
                ))
            f3.update_layout(
                title="3D GPS Flight Path",
                scene=dict(xaxis_title="Longitude", yaxis_title="Latitude",
                           zaxis_title="Altitude (m)"),
                height=550, paper_bgcolor="rgba(0,0,0,0)"
            )
            map3d_html = f3.to_html(full_html=False)

    # ---- KPI cards ---------------------------------------------------------
    _alt = get_col(df, ["altitude", "alt", "height"])
    _vel = get_col(df, ["velocity", "speed", "vel"])
    _acc = get_col(df, ["acceleration", "accel", "acc"])
    kpi_data = {
        "records":          len(df),
        "anomalies":        report["anomaly_count"],
        "max_altitude":     round(df[_alt].max(), 2) if _alt else "N/A",
        "max_velocity":     round(df[_vel].max(), 2) if _vel else "N/A",
        "max_acceleration": round(df[_acc].max(), 2) if _acc else "N/A",
    }

    logger.info("Dashboard: %s | health=%d | anomalies=%d",
                safe_name, report["health_score"], report["anomaly_count"])

    # Add PCA explained variance (already calculated above)
    return render_template(
        "visualization.html",
        graph_html=graph_html,
        heatmap_html=heatmap_html,
        statistics=report["statistics"],
        kpi_data=kpi_data,
        correlations=report["correlations"],
        engineering_metrics=report["engineering_metrics"],
        health_score=report["health_score"],
        system_status=report["system_status"],
        insights=report["insights"],
        strong_relations=report["strong_relations"],
        anomaly_count=report["anomaly_count"],
        anomaly_records=report["anomaly_records"],
        critical_events=report["critical_events"],
        feature_contributions=report["feature_contributions"],
        zscore_count=report["zscore_count"],
        zscore_agreement=report["zscore_agreement"],
        forecast=report["forecast"],
        anomaly_plot_html=anomaly_plot_html,
        pca_plot_html=pca_plot_html,
        pc1_contributions=pc1_contributions[:5],
        pc2_contributions=pc2_contributions[:5],
        pc1_summary=pc1_summary,
        pc2_summary=pc2_summary,
        pca_explained_variance=pca_explained_variance,
        pca_total_variance=pca_total_variance,
        map_html=map_html,
        map3d_html=map3d_html,
        phase_chart_html=phase_chart_html,
        phase_counts=report["phase_counts"],
        summary_info=report["summary_info"],
        relationships=relationships,
        filename=safe_name,
        contamination=contamination,
        altitude_column=_alt,
        velocity_column=_vel,
        acceleration_column=_acc,
        latitude_column=lat_col,
        longitude_column=lon_col,
    )


@main_bp.route("/generate_visualization", methods=["POST"])
def generate_visualization():
    if not validate_csrf(request.form.get("csrf_token", "")):
        abort(400)

    recommendation = request.form.get("recommendation", "")
    filename       = request.form.get("filename", "")
    safe_name      = secure_filename(filename)
    filepath       = _filepath(safe_name)
    if not os.path.exists(filepath):
        return render_template("error.html", code=404, message="File not found."), 404

    df, _ = _read_df(filepath)
    rel_list = []
    if "vs" in recommendation:
        parts = recommendation.split("vs")
        left  = parts[0].strip()
        right = parts[1].split("(")[0].strip()
        fig   = px.scatter(df, x=left, y=right)
        rel_list = [f"{right} vs {left}"]
    else:
        col = recommendation.split("Distribution")[0].strip()
        fig = px.histogram(df, x=col)

    graph_html = fig.to_html(full_html=False)
    report     = compute_telemetry_report(filepath, rel_list)
    _alt = get_col(df, ["altitude", "alt", "height"])
    _vel = get_col(df, ["velocity", "speed", "vel"])
    _acc = get_col(df, ["acceleration", "accel", "acc"])
    _lat = get_col(df, ["latitude", "lat"])
    _lon = get_col(df, ["longitude", "lon", "lng"])

    return render_template(
        "visualization.html",
        graph_html=graph_html, heatmap_html="",
        statistics=report["statistics"],
        kpi_data={
            "records": len(df), "anomalies": report["anomaly_count"],
            "max_altitude": report["engineering_metrics"].get("Maximum Altitude", "N/A"),
            "max_velocity": report["engineering_metrics"].get("Maximum Velocity", "N/A"),
            "max_acceleration": report["engineering_metrics"].get("Maximum Acceleration", "N/A"),
        },
        correlations=report["correlations"],
        engineering_metrics=report["engineering_metrics"],
        health_score=report["health_score"],
        system_status=report["system_status"],
        insights=report["insights"],
        strong_relations=report["strong_relations"],
        anomaly_count=report["anomaly_count"],
        anomaly_records=report["anomaly_records"],
        critical_events=report["critical_events"],
        anomaly_plot_html="", pca_plot_html="",
        pc1_contributions=[], pc2_contributions=[],
        pc1_summary="PCA not computed.", pc2_summary="PCA not computed.",
        map_html="", map3d_html="", phase_chart_html="",
        phase_counts=report["phase_counts"],
        summary_info=report["summary_info"],
        relationships=rel_list, filename=safe_name, contamination=0.02,
        altitude_column=_alt, velocity_column=_vel, acceleration_column=_acc,
        latitude_column=_lat, longitude_column=_lon,
    )


@main_bp.route("/convert", methods=["GET", "POST"])
def convert():
    return redirect(url_for("main.home"))
