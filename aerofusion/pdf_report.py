"""
AEROFUSION AI — PDF report generator.

Builds a multi-section ReportLab PDF with optional embedded chart images
(requires kaleido: pip install kaleido).
"""

import logging
from io import BytesIO

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from aerofusion.utils import get_col

logger = logging.getLogger("aerofusion")

# ---------------------------------------------------------------------------
# kaleido availability check (done once at import time)
# ---------------------------------------------------------------------------
KALEIDO_AVAILABLE = False
try:
    import kaleido  # noqa: F401
    KALEIDO_AVAILABLE = True
except ImportError:
    logger.warning(
        "kaleido not installed — PDF charts will be omitted. "
        "Install with: pip install kaleido"
    )


def _fig_to_image(fig, width_pt=504, height_pt=260):
    """
    Convert a Plotly figure to a ReportLab Image flowable.
    Returns None if kaleido is unavailable or rendering fails.
    """
    if not KALEIDO_AVAILABLE:
        return None
    try:
        from reportlab.platypus import Image as RLImage
        img_bytes = fig.to_image(format="png", width=1200, height=620,
                                 scale=2, engine="kaleido")
        return RLImage(BytesIO(img_bytes), width=width_pt, height=height_pt)
    except Exception as exc:
        logger.warning("Chart render failed: %s", exc)
        return None


def _build_charts(report: dict) -> dict:
    """Pre-render all chart images for the PDF."""
    df      = report["df"]
    alt_col = get_col(df, ["altitude", "alt", "height"])
    time_col = get_col(df, ["time", "timestamp"])
    lat_col = get_col(df, ["latitude", "lat"])
    lon_col = get_col(df, ["longitude", "lon", "lng"])
    numeric_df = df.select_dtypes(include=["number"])

    PHASE_COLORS = {
        "Takeoff": "#198754", "Cruise": "#0d6efd",
        "Descent": "#ffc107", "Anomaly": "#dc3545", "Unknown": "#6c757d",
    }
    LIGHT_LAYOUT = dict(paper_bgcolor="#ffffff", plot_bgcolor="#f8f9fa",
                        font=dict(color="#212529"))

    charts = {}

    # Chart A — flight phase timeline
    if alt_col and time_col and "FlightPhase" in df.columns:
        try:
            fig = px.scatter(df, x=time_col, y=alt_col, color="FlightPhase",
                             color_discrete_map=PHASE_COLORS,
                             title="Flight Phase Timeline")
            fig.update_layout(height=500, **LIGHT_LAYOUT)
            charts["phase"] = _fig_to_image(fig)
        except Exception as exc:
            logger.warning("Phase chart: %s", exc)

    # Chart B — anomaly timeline
    if len(numeric_df.columns) >= 2 and "Anomaly" in df.columns:
        try:
            t_col = time_col or numeric_df.columns[0]
            y_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
            fig = px.scatter(df, x=t_col, y=y_col,
                             color=df["Anomaly"].astype(str),
                             color_discrete_map={"1": "#198754", "-1": "#dc3545"},
                             title="Anomaly Detection Timeline")
            fig.update_layout(height=500, **LIGHT_LAYOUT)
            charts["anomaly"] = _fig_to_image(fig)
        except Exception as exc:
            logger.warning("Anomaly chart: %s", exc)

    # Chart C — correlation heatmap
    if len(numeric_df.columns) > 1:
        try:
            clean = numeric_df.apply(pd.to_numeric, errors="coerce").dropna(axis=1, how="all")
            corr  = clean.corr().fillna(0)
            fig = go.Figure(data=go.Heatmap(
                z=corr.values.tolist(), x=corr.columns.tolist(), y=corr.index.tolist(),
                colorscale="RdBu", zmin=-1, zmax=1,
                text=corr.round(2).values.tolist(), texttemplate="%{text}"
            ))
            fig.update_layout(title="Correlation Heatmap", height=500,
                              paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
                              font=dict(color="#212529"))
            charts["heatmap"] = _fig_to_image(fig)
        except Exception as exc:
            logger.warning("Heatmap chart: %s", exc)

    # Chart D — GPS scatter (kaleido can't render mapbox)
    if lat_col and lon_col:
        try:
            fig = px.scatter(df, x=lon_col, y=lat_col,
                             color="FlightPhase" if "FlightPhase" in df.columns else None,
                             color_discrete_map=PHASE_COLORS,
                             title="GPS Flight Path (Lat/Lon)")
            fig.update_layout(height=500, xaxis_title="Longitude",
                              yaxis_title="Latitude", **LIGHT_LAYOUT)
            charts["gps"] = _fig_to_image(fig)
        except Exception as exc:
            logger.warning("GPS chart: %s", exc)

    return charts


def generate_pdf(report: dict, safe_name: str, contamination: float) -> bytes:
    """Build and return the PDF report as raw bytes."""

    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                     Table, TableStyle, PageBreak)
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors

    summary = report["summary_info"]
    charts  = _build_charts(report)

    # ---- Styles ------------------------------------------------------------
    styles    = getSampleStyleSheet()
    title_s   = ParagraphStyle("T", parent=styles["Heading1"],
                               fontName="Helvetica-Bold", fontSize=24,
                               textColor=colors.HexColor("#0f2b46"), spaceAfter=12)
    h1_s      = ParagraphStyle("H1", parent=styles["Heading2"],
                               fontName="Helvetica-Bold", fontSize=15,
                               textColor=colors.HexColor("#0f2b46"),
                               spaceBefore=14, spaceAfter=8)
    body_s    = ParagraphStyle("B", parent=styles["BodyText"],
                               fontName="Helvetica", fontSize=9.5,
                               textColor=colors.HexColor("#212529"), spaceAfter=6)
    bold_s    = ParagraphStyle("BB", parent=body_s, fontName="Helvetica-Bold")
    white_s   = ParagraphStyle("WH", parent=bold_s, textColor=colors.white)
    note_s    = ParagraphStyle("N", parent=body_s,
                               fontName="Helvetica-Oblique", fontSize=8.5,
                               textColor=colors.HexColor("#6c757d"))
    sub_s     = ParagraphStyle("Sub", parent=body_s, fontSize=11,
                               textColor=colors.HexColor("#6c757d"), spaceAfter=15)

    # ---- Helpers -----------------------------------------------------------
    def divider():
        return Table([[""]], colWidths=[504], rowHeights=[2],
                     style=TableStyle([
                         ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#0f2b46")),
                         ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                         ("TOPPADDING", (0, 0), (-1, -1), 0),
                     ]))

    def embed(key, caption):
        img = charts.get(key)
        if img:
            story.append(img)
            story.append(Paragraph(caption, note_s))
            story.append(Spacer(1, 8))
        else:
            story.append(Paragraph(
                "[Chart image unavailable — install kaleido: pip install kaleido]",
                note_s
            ))

    def dark_table(data, col_widths, header_color="#0f2b46"):
        t = Table(data, colWidths=col_widths)
        t.setStyle(TableStyle([
            ("GRID",       (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
            ("PADDING",    (0, 0), (-1, -1), 5),
            ("BACKGROUND", (0, 0), (-1, 0),  colors.HexColor(header_color)),
            ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ]))
        return t

    # ---- Story -------------------------------------------------------------
    story  = []
    buffer = BytesIO()
    doc    = SimpleDocTemplate(buffer, pagesize=letter,
                                rightMargin=54, leftMargin=54,
                                topMargin=54, bottomMargin=54)

    # Cover
    story.append(Paragraph("AEROFUSION AI", title_s))
    story.append(Paragraph("Flight Telemetry Intelligence Report", sub_s))
    story.append(divider())
    story.append(Spacer(1, 15))

    # 1 — Dataset summary
    story.append(Paragraph("1. Dataset Summary", h1_s))
    t = Table([
        [Paragraph("Dataset Name:",   bold_s), Paragraph(summary["filename"],       body_s),
         Paragraph("Upload Time:",    bold_s), Paragraph(summary["upload_time"],    body_s)],
        [Paragraph("Total Records:",  bold_s), Paragraph(str(summary["num_rows"]),  body_s),
         Paragraph("Delimiter:",      bold_s), Paragraph(summary["delimiter_name"], body_s)],
        [Paragraph("Total Features:", bold_s), Paragraph(str(summary["num_features"]), body_s),
         Paragraph("File Size:",      bold_s), Paragraph(summary["file_size"],      body_s)],
        [Paragraph("Text Columns:",   bold_s), Paragraph(str(summary["num_text"]),  body_s),
         Paragraph("Health Score:",   bold_s),
         Paragraph(f"{report['health_score']}/100 ({report['system_status']})", bold_s)],
    ], colWidths=[110, 142, 110, 142])
    t.setStyle(TableStyle([
        ("GRID",       (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
        ("PADDING",    (0, 0), (-1, -1), 6),
        ("BACKGROUND", (0, 0), (0, -1),  colors.HexColor("#f8f9fa")),
        ("BACKGROUND", (2, 0), (2, -1),  colors.HexColor("#f8f9fa")),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.append(t)
    story.append(Spacer(1, 15))

    # 2 — Flight phase summary + chart
    story.append(Paragraph("2. Flight Phase Summary", h1_s))
    phase_rows = [[Paragraph("Phase", white_s), Paragraph("Records", white_s)]]
    for phase, cnt in report["phase_counts"].items():
        phase_rows.append([Paragraph(phase, body_s), Paragraph(str(cnt), bold_s)])
    story.append(dark_table(phase_rows, [252, 252]))
    story.append(Spacer(1, 10))
    embed("phase", "Figure 1: Flight Phase Timeline — altitude coloured by phase.")
    story.append(PageBreak())

    # 3 — AI insights
    story.append(Paragraph("3. AI Telemetry Insights", h1_s))
    for insight in report["insights"]:
        story.append(Paragraph(f"• {insight}", body_s))
    story.append(Spacer(1, 15))

    # 4 — Engineering parameters
    story.append(Paragraph("4. Engineering Flight Parameters", h1_s))
    eng_rows = [[Paragraph("Metric", white_s), Paragraph("Value", white_s)]]
    for k, v in report["engineering_metrics"].items():
        eng_rows.append([Paragraph(k, body_s), Paragraph(str(v), bold_s)])
    story.append(dark_table(eng_rows, [252, 252]))
    story.append(PageBreak())

    # 5 — Parameter statistics
    story.append(Paragraph("5. Parameter Statistics", h1_s))
    hdrs = ["Parameter", "Min", "Max", "Range", "Mean", "Std Dev", "Status"]
    stat_rows = [[Paragraph(h, white_s) for h in hdrs]]
    for param, vals in report["statistics"].items():
        stat_rows.append([
            Paragraph(param,              body_s),
            Paragraph(str(vals["min"]),   body_s),
            Paragraph(str(vals["max"]),   body_s),
            Paragraph(str(vals["range"]), body_s),
            Paragraph(str(vals["mean"]),  body_s),
            Paragraph(str(vals["std"]),   body_s),
            Paragraph(vals["status"],     bold_s),
        ])
    story.append(dark_table(stat_rows, [130, 60, 60, 60, 60, 68, 70]))
    story.append(Spacer(1, 15))

    # 6 — Anomaly analysis + chart
    story.append(Paragraph("6. Isolation Forest Outlier Analysis", h1_s))
    story.append(Paragraph(
        f"Total Anomalies: <b>{report['anomaly_count']}</b> "
        f"(contamination={contamination:.2f})", body_s
    ))
    embed("anomaly", "Figure 2: Anomaly Timeline — red = Isolation Forest outliers.")
    if report["critical_events"]:
        ev_hdrs = ["Record ID", "Time", "Altitude", "Velocity", "Severity"]
        ev_rows = [[Paragraph(h, white_s) for h in ev_hdrs]]
        for ev in report["critical_events"]:
            ev_rows.append([
                Paragraph(f"#{ev['record']}",             body_s),
                Paragraph(str(ev.get("time", "N/A")),     body_s),
                Paragraph(f"{ev.get('altitude','N/A')} m", body_s),
                Paragraph(f"{ev.get('velocity','N/A')} m/s", body_s),
                Paragraph(ev["severity"],                  bold_s),
            ])
        story.append(dark_table(ev_rows, [80, 100, 110, 110, 104], header_color="#d9534f"))
    else:
        story.append(Paragraph("No anomalous patterns identified.", body_s))
    story.append(PageBreak())

    # 7 — Correlation analysis + heatmap
    story.append(Paragraph("7. Correlation Analysis", h1_s))
    embed("heatmap", "Figure 3: Pearson Correlation Heatmap.")
    if report["correlations"]:
        c_hdrs = ["Parameter X", "Parameter Y", "Correlation", "Strength"]
        c_rows = [[Paragraph(h, white_s) for h in c_hdrs]]
        for c in report["correlations"]:
            c_rows.append([
                Paragraph(c["x"],       body_s),
                Paragraph(c["y"],       body_s),
                Paragraph(str(c["corr"]), body_s),
                Paragraph(c["strength"], bold_s),
            ])
        story.append(dark_table(c_rows, [140, 140, 100, 124]))
    else:
        story.append(Paragraph("No significant correlations computed.", body_s))
    story.append(Spacer(1, 15))

    # 8 — GPS chart (if available)
    lat_col = get_col(report["df"], ["latitude", "lat"])
    lon_col = get_col(report["df"], ["longitude", "lon", "lng"])
    if lat_col and lon_col:
        story.append(Paragraph("8. GPS Flight Path", h1_s))
        embed("gps", "Figure 4: GPS trajectory — Latitude vs Longitude, coloured by phase.")

    # ---- Page decorations --------------------------------------------------
    def add_page_decorations(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#6c757d"))
        canvas.drawString(54, 750, "AEROFUSION AI - Telemetry Intelligence Report")
        canvas.drawRightString(558, 36, f"Page {doc.page}")
        canvas.drawString(54, 36, "DRDO Internship Telemetry Dashboard Project")
        canvas.restoreState()

    doc.build(story, onFirstPage=add_page_decorations, onLaterPages=add_page_decorations)
    buffer.seek(0)
    return buffer.getvalue()
