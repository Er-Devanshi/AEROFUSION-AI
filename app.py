from flask import Flask, render_template, request, send_from_directory, abort, redirect, url_for, make_response
from werkzeug.utils import secure_filename
import pandas as pd
import csv
import os
import math
import datetime
from io import BytesIO
import plotly.express as px
import plotly.graph_objects as go
from sklearn.preprocessing import MinMaxScaler
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
from sklearn.decomposition import PCA

app = Flask(__name__)

# Security: Limit upload size to 16 Megabytes to prevent server crash
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


def get_col_case_insensitive(df, names):
    """Utility to find columns case-insensitively using list of variations."""
    for name in names:
        for col in df.columns:
            if col.lower() == name.lower():
                return col
    return None


def compute_telemetry_report(filepath, relationships):
    """
    Computes all flight telemetry statistics, health metrics, anomalies,
    AI insights, and engineering calculations in a modular, reusable way.
    """
    try:
        with open(filepath, "r") as f:
            sample = f.read(1024)
        delimiter = csv.Sniffer().sniff(sample).delimiter
    except Exception:
        delimiter = ","

    df = pd.read_csv(filepath, delimiter=delimiter)

    # 1. Parameter Statistics
    statistics = {}
    for relation in relationships:
        if " vs " not in relation:
            continue
        y, x = relation.split(" vs ")

        if y in df.columns and pd.api.types.is_numeric_dtype(df[y]):
            mean_value = abs(df[y].mean())
            std_value = df[y].std()

            # Assign health status according to deviation
            if mean_value == 0:
                status = "Check"
            elif std_value < mean_value * 0.10:
                status = "Healthy"
            elif std_value < mean_value * 0.30:
                status = "Monitor"
            else:
                status = "Warning"

            statistics[y] = {
                "min": round(df[y].min(), 2),
                "max": round(df[y].max(), 2),
                "range": round(df[y].max() - df[y].min(), 2),
                "mean": round(df[y].mean(), 2),
                "variance": round(df[y].var(), 2),
                "std": round(std_value, 2),
                "count": len(df[y]),
                "status": status
            }

    # 2. Anomaly Detection (Isolation Forest)
    anomaly_count = 0
    anomaly_records = []
    critical_events = []
    outlier_pct = 0.0

    numeric_df = df.select_dtypes(include=["number"])
    if len(numeric_df.columns) >= 2:
        model = IsolationForest(contamination=0.02, random_state=42)
        df["Anomaly"] = model.fit_predict(numeric_df)
        anomalies = df[df["Anomaly"] == -1]
        anomaly_count = len(anomalies)
        outlier_pct = (anomaly_count / len(df)) * 100 if len(df) > 0 else 0.0

        time_col = get_col_case_insensitive(df, ["time", "timestamp"])
        alt_col = get_col_case_insensitive(df, ["altitude", "alt", "height"])
        vel_col = get_col_case_insensitive(df, ["velocity", "speed", "vel"])
        acc_col = get_col_case_insensitive(df, ["acceleration", "accel", "acc"])

        for index, row in anomalies.head(5).iterrows():
            anomaly_records.append(f"Record {index} detected as anomalous.")
            event = {
                "record": index,
                "severity": "Medium"
            }

            if acc_col:
                if abs(row[acc_col]) > df[acc_col].mean() + 2 * df[acc_col].std():
                    event["severity"] = "High"

            if time_col:
                event["time"] = row[time_col]
            if alt_col:
                event["altitude"] = round(row[alt_col], 2)
            if vel_col:
                event["velocity"] = round(row[vel_col], 2)
            if acc_col:
                event["acceleration"] = round(row[acc_col], 2)

            critical_events.append(event)

    # 3. Dynamic Health Score
    total_cells = df.size
    missing_cells = df.isnull().sum().sum()
    missing_pct = (missing_cells / total_cells) * 100 if total_cells > 0 else 0.0

    num_numeric_cols = len(numeric_df.columns)
    if num_numeric_cols > 1:
        corr_matrix = numeric_df.corr().abs()
        print("Numeric Columns:")
        print(numeric_df.columns.tolist())

        print("Correlation Matrix:")
        print(corr_matrix)
        strong_corr_count = 0
        total_pairs = 0
        cols = list(corr_matrix.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                total_pairs += 1
                val = corr_matrix.loc[cols[i], cols[j]]
                if pd.notnull(val) and val > 0.5:
                    strong_corr_count += 1
        corr_quality = (strong_corr_count / total_pairs) * 100 if total_pairs > 0 else 100.0
    else:
        corr_quality = 100.0

    # Calculate final score via structured deductions
    missing_deduction = min(missing_pct * 2, 30)
    outlier_deduction = min(outlier_pct * 3, 20)
    
    corr_deduction = 0
    if num_numeric_cols > 1 and corr_quality < 20:
        corr_deduction = 10

    status_deduction = 0
    for val in statistics.values():
        if val["status"] == "Warning":
            status_deduction += 10
        elif val["status"] == "Monitor":
            status_deduction += 5
    status_deduction = min(status_deduction, 30)

    health_score = int(max(0, 100 - (missing_deduction + outlier_deduction + corr_deduction + status_deduction)))

    if health_score >= 90:
        system_status = "Excellent"
    elif health_score >= 80:
        system_status = "Healthy"
    elif health_score >= 60:
        system_status = "Warning"
    else:
        system_status = "Critical"

    # 4. Dynamic AI Insights
    insights = []
    time_col = get_col_case_insensitive(df, ["time", "timestamp"])
    alt_col = get_col_case_insensitive(df, ["altitude", "alt", "height"])
    vel_col = get_col_case_insensitive(df, ["velocity", "speed", "vel"])
    acc_col = get_col_case_insensitive(df, ["acceleration", "accel", "acc"])
    fuel_col = get_col_case_insensitive(df, ["fuel", "fuel_level", "fuellevel"])

    if alt_col and time_col and len(df) > 0:
        max_alt_idx = df[alt_col].idxmax()
        max_alt_row = df.loc[max_alt_idx]
        insights.append(f"Maximum altitude of {round(max_alt_row[alt_col], 2)} m reached at Time {max_alt_row[time_col]}.")

    if vel_col and len(df) > 0:
        max_vel = df[vel_col].max()
        vel_mean = df[vel_col].mean()
        vel_std = df[vel_col].std()
        threshold = vel_mean + 2 * vel_std if vel_std > 0 else 100
        if max_vel > threshold:
            insights.append(f"Velocity exceeded statistical safety limits. Max speed reached: {round(max_vel, 2)} m/s.")

    if acc_col and len(df) > 0:
        max_acc = df[acc_col].max()
        acc_mean = df[acc_col].mean()
        acc_std = df[acc_col].std()
        spike_val = acc_mean + 3 * acc_std if acc_std > 0 else 10
        if max_acc > spike_val:
            insights.append(f"High acceleration spike of {round(max_acc, 2)} m/s² detected, indicating high-stress flight envelope.")

    if fuel_col and len(df) > 1:
        fuel_drop = df[fuel_col].iloc[0] - df[fuel_col].iloc[-1]
        if fuel_drop > 0:
            insights.append(f"Estimated fuel consumption profile: {round(fuel_drop, 2)} units consumed.")

    # 5. Correlation Strengths
    correlations = []
    strong_relations = []
    for relation in relationships:
        if " vs " not in relation:
            continue
        y, x = relation.split(" vs ")

        if (
            x in df.columns
            and y in df.columns
            and pd.api.types.is_numeric_dtype(df[x])
            and pd.api.types.is_numeric_dtype(df[y])
        ):
            corr_value = round(df[x].corr(df[y]), 3)
            if abs(corr_value) > 0.7:
                strength = "Strong"
                strong_relations.append(f"{x} and {y} are strongly related.")
            elif abs(corr_value) > 0.3:
                strength = "Moderate"
            else:
                strength = "Weak"

            correlations.append({
                "x": x,
                "y": y,
                "corr": corr_value,
                "strength": strength
            })

    if strong_relations:
        insights.append(f"Correlation summary: {strong_relations[0]}")
    if anomaly_count > 0:
        insights.append(f"Outlier alert: Isolation Forest flagged {anomaly_count} records ({round(outlier_pct, 1)}% of dataset) as anomalies.")
    else:
        insights.append("Outlier diagnostics: Zero anomalous records detected in this telemetry series.")

    if missing_cells > 0:
        insights.append(f"Data completeness alert: {missing_cells} empty/missing cells detected in flight log.")
    else:
        insights.append("Data completeness score: 100% complete. No missing parameters.")

    # 6. Expanded Engineering Metrics
    engineering_metrics = {}
    if time_col and len(df) > 1:
        duration = df[time_col].max() - df[time_col].min()
        engineering_metrics["Flight Duration"] = f"{round(duration, 2)} s"

    if alt_col:
        engineering_metrics["Maximum Altitude"] = f"{round(df[alt_col].max(), 2)} m"
        engineering_metrics["Average Altitude"] = f"{round(df[alt_col].mean(), 2)} m"

    if vel_col:
        engineering_metrics["Maximum Velocity"] = f"{round(df[vel_col].max(), 2)} m/s"
        engineering_metrics["Average Velocity"] = f"{round(df[vel_col].mean(), 2)} m/s"

    if acc_col:
        engineering_metrics["Maximum Acceleration"] = f"{round(df[acc_col].max(), 2)} m/s²"
        engineering_metrics["Average Acceleration"] = f"{round(df[acc_col].mean(), 2)} m/s²"

    # Haversine distance
    lat_col = get_col_case_insensitive(df, ["latitude", "lat"])
    lon_col = get_col_case_insensitive(df, ["longitude", "lon", "lng"])

    if lat_col and lon_col and len(df) > 1:
        def haversine(lat1, lon1, lat2, lon2):
            R = 6371000  # Radius of Earth in meters
            phi1 = math.radians(lat1)
            phi2 = math.radians(lat2)
            dphi = math.radians(lat2 - lat1)
            dlambda = math.radians(lon2 - lon1)
            a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            return R * c

        total_dist = 0.0
        lats = df[lat_col].values
        lons = df[lon_col].values
        for i in range(len(df) - 1):
            if pd.notnull(lats[i]) and pd.notnull(lons[i]) and pd.notnull(lats[i+1]) and pd.notnull(lons[i+1]):
                total_dist += haversine(lats[i], lons[i], lats[i+1], lons[i+1])
        if total_dist > 1000:
            engineering_metrics["Distance Travelled"] = f"{round(total_dist / 1000, 3)} km"
        else:
            engineering_metrics["Distance Travelled"] = f"{round(total_dist, 1)} m"

    if alt_col and time_col and len(df) > 1:
        alts = df[alt_col].values
        times = df[time_col].values
        climbs = []
        for i in range(len(df) - 1):
            dt = times[i+1] - times[i]
            if dt > 0:
                climbs.append((alts[i+1] - alts[i]) / dt)
        pos_climbs = [c for c in climbs if c > 0]
        neg_descents = [abs(c) for c in climbs if c < 0]
        avg_climb = sum(pos_climbs) / len(pos_climbs) if len(pos_climbs) > 0 else 0.0
        avg_descent = sum(neg_descents) / len(neg_descents) if len(neg_descents) > 0 else 0.0
        
        engineering_metrics["Average Climb Rate"] = f"{round(avg_climb, 2)} m/s"
        engineering_metrics["Average Descent Rate"] = f"{round(avg_descent, 2)} m/s"

    # Summarize dataset header parameters
    num_numeric = len(df.select_dtypes(include=["number"]).columns)
    num_text = len(df.select_dtypes(exclude=["number"]).columns)

    delimiter_names = {
        ",": "Comma (,)",
        ";": "Semicolon (;)",
        "|": "Pipe (|)",
        "\t": "Tab (\\t)"
    }
    delimiter_name = delimiter_names.get(delimiter, f"Custom ({delimiter})")

    try:
        mtime = os.path.getmtime(filepath)
        upload_time = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        upload_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    summary_info = {
        "filename": os.path.basename(filepath),
        "num_rows": len(df),
        "delimiter_name": delimiter_name,
        "upload_time": upload_time,
        "num_features": len(df.columns),
        "num_numeric": num_numeric,
        "num_text": num_text
    }

    return {
        "df": df,
        "statistics": statistics,
        "anomaly_count": anomaly_count,
        "anomaly_records": anomaly_records,
        "critical_events": critical_events,
        "health_score": health_score,
        "system_status": system_status,
        "insights": insights,
        "correlations": correlations,
        "strong_relations": strong_relations,
        "engineering_metrics": engineering_metrics,
        "summary_info": summary_info
    }


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return "No file in request", 400

    file = request.files["file"]
    if not file or file.filename == "":
        return "No selected file", 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    return redirect(url_for('analyze_file', filename=filename))


@app.route("/analyze/<filename>")
def analyze_file(filename):
    safe_name = secure_filename(filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)

    try:
        with open(filepath, "r") as f:
            sample = f.read(1024)
        char_delimiter = csv.Sniffer().sniff(sample).delimiter
    except Exception:
        char_delimiter = ","

    delimiter_names = {
        ",": "Comma (,)",
        ";": "Semicolon (;)",
        "|": "Pipe (|)",
        "\t": "Tab (\\t)"
    }
    delimiter_name = delimiter_names.get(char_delimiter, f"Custom ({char_delimiter})")

    df = pd.read_csv(filepath, delimiter=char_delimiter)
    column_info = {}

    for column in df.columns:
        if pd.api.types.is_numeric_dtype(df[column]):
            column_info[column] = "Numeric"
        else:
            column_info[column] = "Text"

    return render_template(
        "analysis.html",
        column_info=column_info,
        filename=safe_name,
        delimiter_name=delimiter_name
    )


@app.route("/relationships", methods=["POST"])
def relationships():
    filename = request.form["filename"]
    x_columns = request.form.getlist("x_columns")
    y_columns = request.form.getlist("y_columns")

    relationships = []
    for x in x_columns:
        for y in y_columns:
            relationships.append(f"{y} vs {x}")

    return render_template(
        "relationships.html",
        relationships=relationships,
        filename=filename
    )


@app.route("/generate_visualization", methods=["POST"])
def generate_visualization():
    recommendation = request.form["recommendation"]
    filename = request.form["filename"]
    safe_name = secure_filename(filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)

    try:
        with open(filepath, "r") as uploaded_file:
            sample = uploaded_file.read(1024)
            detected = csv.Sniffer().sniff(sample)
            delimiter = detected.delimiter
    except Exception:
        delimiter = ","

    df = pd.read_csv(filepath, delimiter=delimiter)

    if "vs" in recommendation:
        left_part = recommendation.split("vs")[0].strip()
        right_part = recommendation.split("vs")[1]
        right_part = right_part.split("(")[0].strip()
        fig = px.scatter(df, x=left_part, y=right_part)
        rel_list = [f"{right_part} vs {left_part}"]
    else:
        column = recommendation.split("Distribution")[0].strip()
        fig = px.histogram(df, x=column)
        rel_list = []

    graph_html = fig.to_html(full_html=False)
    report = compute_telemetry_report(filepath, rel_list)

    return render_template(
        "visualization.html",
        graph_html=graph_html,
        heatmap_html="",
        statistics=report["statistics"],
        kpi_data={
            "records": len(df),
            "anomalies": report["anomaly_count"],
            "max_altitude": report["engineering_metrics"].get("Maximum Altitude", "N/A"),
            "max_velocity": report["engineering_metrics"].get("Maximum Velocity", "N/A"),
            "max_acceleration": report["engineering_metrics"].get("Maximum Acceleration", "N/A")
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
        anomaly_plot_html="",
        pca_plot_html="",
        pc1_contributions=[],
        pc2_contributions=[],
        pc1_summary="PCA not computed.",
        pc2_summary="PCA not computed.",
        map_html="",
        telemetry_json=df.to_json(orient="records"),
        summary_info=report["summary_info"],
        relationships=rel_list,
        filename=safe_name
    )


@app.route("/visualize", methods=["POST"])
def visualize():
    filename = request.form["filename"]
    relationships = request.form.getlist("relationships")
    scaling = request.form["scaling"]
    graph_type = request.form["graph_type"]

    safe_name = secure_filename(filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)

    report = compute_telemetry_report(filepath, relationships)
    df = report["df"]
    numeric_df = df.select_dtypes(include=["number"])

    # 1. Main Telemetry Visualization
    fig = go.Figure()
    for relation in relationships:
        if " vs " not in relation:
            continue
        y, x = relation.split(" vs ")

        if (
            x in df.columns
            and y in df.columns
            and pd.api.types.is_numeric_dtype(df[x])
            and pd.api.types.is_numeric_dtype(df[y])
        ):
            x_data = df[x]
            y_data = df[y]

            # Scaling transformations
            if scaling == "minmax":
                x_data = MinMaxScaler().fit_transform(df[[x]]).flatten()
                y_data = MinMaxScaler().fit_transform(df[[y]]).flatten()
            elif scaling == "standard":
                x_data = StandardScaler().fit_transform(df[[x]]).flatten()
                y_data = StandardScaler().fit_transform(df[[y]]).flatten()

            # Plot rendering by graph type
            if graph_type == "line":
                fig.add_trace(go.Scatter(x=x_data, y=y_data, mode="lines", name=relation))
            elif graph_type == "scatter":
                fig.add_trace(go.Scatter(x=x_data, y=y_data, mode="markers", name=relation))
            elif graph_type == "bar":
                fig.add_trace(go.Bar(x=x_data, y=y_data, name=relation))

    fig.update_layout(
        margin={"t": 40, "b": 40, "l": 40, "r": 40},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)"
    )
    graph_html = fig.to_html(full_html=False)

    # 2. Heatmap
    heatmap_html = ""

    if len(numeric_df.columns) > 1:
        numeric_df = numeric_df.apply(pd.to_numeric, errors="coerce")
        numeric_df = numeric_df.dropna(axis=1, how="all")

        corr_matrix = numeric_df.corr().fillna(0)

        # Convert to plain lists so Plotly Heatmap renders cells correctly
        col_labels = corr_matrix.columns.tolist()
        idx_labels = corr_matrix.index.tolist()

        heatmap = go.Figure(
            data=go.Heatmap(
                z=corr_matrix.values.tolist(),
                x=col_labels,
                y=idx_labels,
                colorscale="Plasma",
                zmin=-1,
                zmax=1,
                text=corr_matrix.round(2).values.tolist(),
                texttemplate="%{text}"
            )
        )

        heatmap.update_layout(
            title="Correlation Heatmap",
            height=500,
            xaxis=dict(side="bottom"),
            yaxis=dict(autorange="reversed"),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )

        heatmap_html = heatmap.to_html(
            full_html=False,
            include_plotlyjs=False
        )

    # 3. PCA Dimensionality Reduction
    pca_plot_html = ""
    pc1_contributions = []
    pc2_contributions = []
    pc1_summary = "PCA requires at least 3 numeric columns."
    pc2_summary = "PCA requires at least 3 numeric columns."

    if len(numeric_df.columns) >= 3:
        scaled_data = StandardScaler().fit_transform(numeric_df)
        pca = PCA(n_components=2)
        pca_result = pca.fit_transform(scaled_data)

        feature_names = numeric_df.columns
        for feature, value in zip(feature_names, pca.components_[0]):
            pc1_contributions.append({
                "feature": feature,
                "weight": round(abs(value) * 100, 2)
            })

        for feature, value in zip(feature_names, pca.components_[1]):
            pc2_contributions.append({
                "feature": feature,
                "weight": round(abs(value) * 100, 2)
            })

        pc1_contributions = sorted(pc1_contributions, key=lambda x: x["weight"], reverse=True)
        pc2_contributions = sorted(pc2_contributions, key=lambda x: x["weight"], reverse=True)

        top_pc1 = [x["feature"] for x in pc1_contributions[:3]]
        top_pc2 = [x["feature"] for x in pc2_contributions[:3]]

        pc1_summary = f"PC1 is primarily influenced by {', '.join(top_pc1)}."
        pc2_summary = f"PC2 is primarily influenced by {', '.join(top_pc2)}."

        pca_df = pd.DataFrame(pca_result, columns=["PC1", "PC2"])
        pca_df["Record_ID"] = df.index
        for col in df.columns:
            pca_df[col] = df[col]

        pca_fig = px.scatter(
            pca_df,
            x="PC1",
            y="PC2",
            hover_data=["Record_ID"] + list(df.columns),
            title="PCA Telemetry Visualization"
        )
        pca_fig.update_layout(
            height=500,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
        pca_plot_html = pca_fig.to_html(full_html=False)
    else:
        pca_plot_html = "<div class='alert alert-warning mb-0'>PCA requires at least 3 numeric columns.</div>"

    # 4. Outlier detection plot
    anomaly_plot_html = ""
    if len(numeric_df.columns) >= 2:
        time_col = get_col_case_insensitive(df, ["time", "timestamp"])
        if not time_col:
            time_col = numeric_df.columns[0]
            
        target_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
        
        if "Anomaly" in df.columns:
            anomaly_fig = px.scatter(
                df,
                x=time_col,
                y=target_col,
                color=df["Anomaly"].astype(str),
                color_discrete_map={"1": "#198754", "-1": "#dc3545"},
                title="Anomaly Detection Timeline"
            )
            anomaly_fig.update_layout(
                height=450,
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)"
            )
            anomaly_plot_html = anomaly_fig.to_html(full_html=False)

    # 5. GPS trajectory mapping
    map_html = ""
    lat_col = get_col_case_insensitive(df, ["latitude", "lat"])
    lon_col = get_col_case_insensitive(df, ["longitude", "lon", "lng"])

    if lat_col and lon_col:
        fig_map = px.line_mapbox(
            df,
            lat=lat_col,
            lon=lon_col,
            zoom=8,
            title="GPS Flight Path Trajectory"
        )

        fig_map.add_trace(
            go.Scattermapbox(
                lat=df[lat_col],
                lon=df[lon_col],
                mode="markers",
                marker=go.scattermapbox.Marker(size=5, color="#0d6efd"),
                name="Waypoints",
                hoverinfo="skip"
            )
        )

        fig_map.add_trace(
            go.Scattermapbox(
                lat=[df[lat_col].iloc[0]],
                lon=[df[lon_col].iloc[0]],
                mode="markers+text",
                marker=go.scattermapbox.Marker(size=14, color="green"),
                text=["Start"],
                textposition="top right",
                name="Start"
            )
        )

        fig_map.add_trace(
            go.Scattermapbox(
                lat=[df[lat_col].iloc[-1]],
                lon=[df[lon_col].iloc[-1]],
                mode="markers+text",
                marker=go.scattermapbox.Marker(size=14, color="red"),
                text=["End"],
                textposition="top right",
                name="End"
            )
        )

        # Current Position marker (Magenta dot for live animated updates in simulation)
        fig_map.add_trace(
            go.Scattermapbox(
                lat=[df[lat_col].iloc[0]],
                lon=[df[lon_col].iloc[0]],
                mode="markers",
                marker=go.scattermapbox.Marker(size=14, color="#e83e8c"),
                name="Current Position"
            )
        )

        fig_map.update_layout(
            mapbox_style="open-street-map",
            margin={"r": 0, "t": 40, "l": 0, "b": 0},
            height=450,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )
        map_html = fig_map.to_html(full_html=False)

    # Extract dynamic KPI summaries for top panels
    alt_col = get_col_case_insensitive(df, ["altitude", "alt", "height"])
    vel_col = get_col_case_insensitive(df, ["velocity", "speed", "vel"])
    acc_col = get_col_case_insensitive(df, ["acceleration", "accel", "acc"])

    kpi_data = {
        "records": len(df),
        "anomalies": report["anomaly_count"],
        "max_altitude": round(df[alt_col].max(), 2) if alt_col else "N/A",
        "max_velocity": round(df[vel_col].max(), 2) if vel_col else "N/A",
        "max_acceleration": round(df[acc_col].max(), 2) if acc_col else "N/A"
    }
    print(df.columns.tolist())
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
        anomaly_plot_html=anomaly_plot_html,
        pca_plot_html=pca_plot_html,
        pc1_contributions=pc1_contributions[:5],
        pc2_contributions=pc2_contributions[:5],
        pc1_summary=pc1_summary,
        pc2_summary=pc2_summary,
        map_html=map_html,
        telemetry_json=df.to_json(orient="records"),
        summary_info=report["summary_info"],
        relationships=relationships,
        filename=safe_name,
        altitude_column=alt_col,
        velocity_column=vel_col,
        acceleration_column=acc_col,
        latitude_column=lat_col,
        longitude_column=lon_col
    )


@app.route("/download_report", methods=["POST"])
def download_report():
    filename = request.form.get("filename")
    relationships = request.form.getlist("relationships")

    if not filename:
        return "Filename is missing", 400

    safe_name = secure_filename(filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)

    if not os.path.exists(filepath):
        return "File not found", 404

    # Calculate report metrics
    report = compute_telemetry_report(filepath, relationships)
    summary = report["summary_info"]

    # Generate PDF using ReportLab
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=54, leftMargin=54,
        topMargin=54, bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        textColor=colors.HexColor('#0f2b46'),
        spaceAfter=12
    )

    h1_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=15,
        textColor=colors.HexColor('#0f2b46'),
        spaceBefore=14,
        spaceAfter=8
    )

    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['BodyText'],
        fontName='Helvetica',
        fontSize=9.5,
        textColor=colors.HexColor('#212529'),
        spaceAfter=6
    )

    bold_body_style = ParagraphStyle(
        'DocBodyBold',
        parent=body_style,
        fontName='Helvetica-Bold'
    )

    white_header_style = ParagraphStyle(
        'WhiteHeader',
        parent=bold_body_style,
        textColor=colors.white
    )

    story = []

    # Title
    story.append(Paragraph("AEROFUSION AI", title_style))
    story.append(Paragraph("Flight Telemetry Intelligence Report", ParagraphStyle('SubTitle', parent=body_style, fontSize=11, textColor=colors.HexColor('#6c757d'), spaceAfter=15)))
    
    # Divider line
    story.append(Table([[""]], colWidths=[504], rowHeights=[2], style=TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#0f2b46')),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('TOPPADDING', (0,0), (-1,-1), 0),
    ])))
    story.append(Spacer(1, 15))

    # Summary Information Table
    story.append(Paragraph("1. Dataset Summary", h1_style))
    summary_data = [
        [Paragraph("Dataset Name:", bold_body_style), Paragraph(summary["filename"], body_style),
         Paragraph("Upload Timestamp:", bold_body_style), Paragraph(summary["upload_time"], body_style)],
        [Paragraph("Total Records:", bold_body_style), Paragraph(str(summary["num_rows"]), body_style),
         Paragraph("Detected Delimiter:", bold_body_style), Paragraph(summary["delimiter_name"], body_style)],
        [Paragraph("Total Features:", bold_body_style), Paragraph(str(summary["num_features"]), body_style),
         Paragraph("Numeric Columns:", bold_body_style), Paragraph(str(summary["num_numeric"]), body_style)],
        [Paragraph("Text Columns:", bold_body_style), Paragraph(str(summary["num_text"]), body_style),
         Paragraph("System Health Status:", bold_body_style), Paragraph(f"{report['health_score']}/100 ({report['system_status']})", bold_body_style)]
    ]
    
    summary_table = Table(summary_data, colWidths=[110, 142, 110, 142])
    summary_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dee2e6')),
        ('PADDING', (0,0), (-1,-1), 6),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8f9fa')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f8f9fa')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 15))

    # AI Insights
    story.append(Paragraph("2. AI Telemetry Insights", h1_style))
    for insight in report["insights"]:
        story.append(Paragraph(f"• {insight}", body_style))
    story.append(Spacer(1, 15))

    # Engineering Parameters
    story.append(Paragraph("3. Engineering Flight Parameters", h1_style))
    eng_data = [[Paragraph("Flight Metric", white_header_style), Paragraph("Calculated Value", white_header_style)]]
    for key, val in report["engineering_metrics"].items():
        eng_data.append([Paragraph(key, body_style), Paragraph(str(val), bold_body_style)])
    
    eng_table = Table(eng_data, colWidths=[252, 252])
    eng_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dee2e6')),
        ('PADDING', (0,0), (-1,-1), 6),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f2b46')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(eng_table)
    story.append(PageBreak())

    # Detailed Statistics Table
    story.append(Paragraph("4. Parameter Statistics Summary", h1_style))
    stat_data = [[
        Paragraph("Parameter", white_header_style),
        Paragraph("Min", white_header_style),
        Paragraph("Max", white_header_style),
        Paragraph("Range", white_header_style),
        Paragraph("Mean", white_header_style),
        Paragraph("Std Dev", white_header_style),
        Paragraph("Status", white_header_style)
    ]]

    for param, vals in report["statistics"].items():
        stat_data.append([
            Paragraph(param, body_style),
            Paragraph(str(vals["min"]), body_style),
            Paragraph(str(vals["max"]), body_style),
            Paragraph(str(vals["range"]), body_style),
            Paragraph(str(vals["mean"]), body_style),
            Paragraph(str(vals["std"]), body_style),
            Paragraph(vals["status"], bold_body_style)
        ])

    stat_table = Table(stat_data, colWidths=[120, 60, 60, 60, 60, 68, 80])
    stat_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dee2e6')),
        ('PADDING', (0,0), (-1,-1), 5),
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f2b46')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(stat_table)
    story.append(Spacer(1, 15))

    # Outlier Summary
    story.append(Paragraph("5. Isolation Forest Outlier Analysis", h1_style))
    story.append(Paragraph(f"Total Anomalies Detected: <b>{report['anomaly_count']}</b>", body_style))
    if report["critical_events"]:
        event_data = [[
            Paragraph("Record ID", white_header_style),
            Paragraph("Time", white_header_style),
            Paragraph("Altitude", white_header_style),
            Paragraph("Velocity", white_header_style),
            Paragraph("Severity", white_header_style)
        ]]
        for ev in report["critical_events"]:
            event_data.append([
                Paragraph(f"#{ev['record']}", body_style),
                Paragraph(str(ev.get('time', 'N/A')), body_style),
                Paragraph(f"{ev.get('altitude', 'N/A')} m", body_style),
                Paragraph(f"{ev.get('velocity', 'N/A')} m/s", body_style),
                Paragraph(ev['severity'], bold_body_style)
            ])
        event_table = Table(event_data, colWidths=[90, 90, 110, 110, 104])
        event_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dee2e6')),
            ('PADDING', (0,0), (-1,-1), 5),
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#d9534f')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        story.append(event_table)
    else:
        story.append(Paragraph("No anomalous telemetry patterns were identified by the Isolation Forest model.", body_style))
    story.append(Spacer(1, 15))

    # Correlation Summary
    story.append(Paragraph("6. Correlation Analysis", h1_style))
    if report["correlations"]:
        corr_data = [[
            Paragraph("Parameter X", white_header_style),
            Paragraph("Parameter Y", white_header_style),
            Paragraph("Correlation", white_header_style),
            Paragraph("Strength", white_header_style)
        ]]
        for c in report["correlations"]:
            corr_data.append([
                Paragraph(c["x"], body_style),
                Paragraph(c["y"], body_style),
                Paragraph(str(c["corr"]), body_style),
                Paragraph(c["strength"], bold_body_style)
            ])
        corr_table = Table(corr_data, colWidths=[140, 140, 100, 124])
        corr_table.setStyle(TableStyle([
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#dee2e6')),
            ('PADDING', (0,0), (-1,-1), 5),
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f2b46')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        story.append(corr_table)
    else:
        story.append(Paragraph("No significant correlations could be computed from the current selection.", body_style))

    def add_page_decorations(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#6c757d'))
        canvas.drawString(54, 750, "AEROFUSION AI - Telemetry Intelligence Report")
        canvas.drawRightString(558, 36, f"Page {doc.page}")
        canvas.drawString(54, 36, "DRDO Internship Telemetry Dashboard Project")
        canvas.restoreState()

    doc.build(story, onFirstPage=add_page_decorations, onLaterPages=add_page_decorations)

    buffer.seek(0)
    response = make_response(buffer.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'attachment; filename=Aerofusion_Telemetry_Report_{safe_name}.pdf'
    return response


if __name__ == "__main__":
    app.run(debug=True)
