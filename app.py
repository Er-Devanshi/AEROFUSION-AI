from flask import Flask, render_template, request, send_from_directory, abort, redirect, url_for
from werkzeug.utils import secure_filename
import pandas as pd
import csv
import os
import plotly.express as px
import plotly.graph_objects as go
from sklearn.preprocessing import MinMaxScaler
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import IsolationForest
from sklearn.decomposition import PCA


app = Flask(__name__)

# Security: Limit upload size to 16 Megabytes to prevent server crash (Out of Memory)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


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

    # Security: Sanitizing filename to prevent directory traversal attacks
    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    # Direct Workflow: Instead of delimiter choice page, redirect straight to analyze
    return redirect(url_for('analyze_file', filename=filename))


@app.route("/analyze/<filename>")
def analyze_file(filename):
    safe_name = secure_filename(filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)

    # Use context manager to prevent file resource leaks
    try:
        with open(filepath, "r") as f:
            sample = f.read(1024)
        char_delimiter = csv.Sniffer().sniff(sample).delimiter
    except Exception:
        char_delimiter = ","

    # Map delimiter char to a student/mentor friendly name to display on the badge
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
    else:
        column = recommendation.split("Distribution")[0].strip()
        fig = px.histogram(df, x=column)

    graph_html = fig.to_html(full_html=False)

    return render_template(
        "visualization.html",
        graph_html=graph_html,
        heatmap_html="",
        statistics={},
        kpi_data={"records": len(df), "anomalies": 0, "max_altitude": "N/A", "max_velocity": "N/A", "max_acceleration": "N/A"},
        correlations=[],
        engineering_metrics={},
        health_score=100,
        system_status="🟢 HEALTHY",
        insights=["Visualization generated."],
        strong_relations=[],
        anomaly_count=0,
        anomaly_records=[],
        critical_events=[],
        anomaly_plot_html="",
        pca_plot_html="",
        pc1_contributions=[],
        pc2_contributions=[],
        pc1_summary="PCA not computed.",
        pc2_summary="PCA not computed.",
        map_html="",
        telemetry_json="[]"
    )


@app.route("/visualize", methods=["POST"])
def visualize():
    filename = request.form["filename"]
    relationships = request.form.getlist("relationships")
    scaling = request.form["scaling"]
    graph_type = request.form["graph_type"]

    safe_name = secure_filename(filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], safe_name)

    # Use context manager to prevent leaks
    try:
        with open(filepath, "r") as f:
            sample = f.read(1024)
        delimiter = csv.Sniffer().sniff(sample).delimiter
    except Exception:
        delimiter = ","

    df = pd.read_csv(filepath, delimiter=delimiter)

    # 1. Main Telemetry Visualization
    fig = go.Figure()
    for relation in relationships:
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

    graph_html = fig.to_html(full_html=False)

    # 2. Statistics and Health computation
    statistics = {}
    for relation in relationships:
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

    # Calculate overall health score
    health_score = 100
    for parameter in statistics:
        if statistics[parameter]["status"] == "Warning":
            health_score -= 20
        elif statistics[parameter]["status"] == "Monitor":
            health_score -= 10

    if health_score < 0:
        health_score = 0

    if health_score >= 80:
        system_status = "🟢 HEALTHY"
    elif health_score >= 60:
        system_status = "🟡 MONITOR"
    else:
        system_status = "🔴 WARNING"

    # 3. Anomaly Detection (Isolation Forest)
    anomaly_count = 0
    anomaly_records = []
    anomaly_plot_html = ""
    critical_events = []
    
    numeric_df = df.select_dtypes(include=["number"])
    if len(numeric_df.columns) >= 2:
        model = IsolationForest(contamination=0.02, random_state=42)
        df["Anomaly"] = model.fit_predict(numeric_df)
        anomalies = df[df["Anomaly"] == -1]
        anomaly_count = len(anomalies)

        time_col = "Time" if "Time" in df.columns else (numeric_df.columns[0] if len(numeric_df.columns) > 0 else None)
        target_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]

        if time_col and target_col:
            anomaly_fig = px.scatter(
                df,
                x=time_col,
                y=target_col,
                color=df["Anomaly"].astype(str),
                title="Anomaly Detection Timeline"
            )
            anomaly_fig.update_layout(height=500)
            anomaly_plot_html = anomaly_fig.to_html(full_html=False)

        for index, row in anomalies.head(5).iterrows():
            anomaly_records.append(f"Record {index} detected as anomalous.")
            
            event = {
                "record": index,
                "severity": "Medium"
            }

            if "Acceleration" in df.columns:
                if abs(row["Acceleration"]) > df["Acceleration"].mean() + 2 * df["Acceleration"].std():
                    event["severity"] = "High"

            if "Time" in df.columns:
                event["time"] = row["Time"]
            if "Altitude" in df.columns:
                event["altitude"] = round(row["Altitude"], 2)
            if "Velocity" in df.columns:
                event["velocity"] = round(row["Velocity"], 2)
            if "Acceleration" in df.columns:
                event["acceleration"] = round(row["Acceleration"], 2)

            critical_events.append(event)
    else:
        anomaly_plot_html = "<div class='alert alert-warning'>Anomaly detection requires at least 2 numeric columns.</div>"

    # Update KPIs
    kpi_data = {
        "records": len(df),
        "anomalies": anomaly_count,
        "max_altitude": round(df["Altitude"].max(), 2) if "Altitude" in df.columns else "N/A",
        "max_velocity": round(df["Velocity"].max(), 2) if "Velocity" in df.columns else "N/A",
        "max_acceleration": round(df["Acceleration"].max(), 2) if "Acceleration" in df.columns else "N/A"
    }

    # 4. Correlation Analysis
    correlations = []
    strong_relations = []
    for relation in relationships:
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

    # Engineering Metrics
    engineering_metrics = {}
    if "Altitude" in df.columns and "Time" in df.columns:
        altitude_change = df["Altitude"].iloc[-1] - df["Altitude"].iloc[0]
        time_change = df["Time"].iloc[-1] - df["Time"].iloc[0]
        if time_change != 0:
            engineering_metrics["Average Climb Rate"] = round(altitude_change / time_change, 2)

    if "Velocity" in df.columns:
        engineering_metrics["Maximum Velocity"] = round(df["Velocity"].max(), 2)
    if "Acceleration" in df.columns:
        engineering_metrics["Maximum Acceleration"] = round(df["Acceleration"].max(), 2)

    # Heatmap
    heatmap_html = ""
    numeric_df = df.select_dtypes(include=["number"])
    if len(numeric_df.columns) > 1:
        corr_matrix = numeric_df.corr()
        heatmap = px.imshow(
            corr_matrix,
            text_auto=True,
            aspect="auto",
            title="Correlation Heatmap"
        )
        heatmap_html = heatmap.to_html(full_html=False)

    # Insights
    insights = []
    for parameter, values in statistics.items():
        if values["status"] == "Monitor":
            insights.append(f"{parameter} should be monitored.")
        elif values["status"] == "Warning":
            insights.append(f"{parameter} shows abnormal behaviour.")

    if "Temperature" in statistics:
        if statistics["Temperature"]["status"] == "Warning":
            insights.append("Temperature shows abnormal behaviour.")

    if "Fuel" in df.columns:
        fuel_drop = df["Fuel"].iloc[0] - df["Fuel"].iloc[-1]
        if fuel_drop > 300:
            insights.append("Fuel consumption is high.")

    if "Velocity" in df.columns:
        if df["Velocity"].max() > 4:
            insights.append("Velocity reached high operational values.")

    if len(insights) == 0:
        insights.append("All monitored systems appear healthy.")

    # 5. PCA Dimensionality Reduction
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
        pca_fig.update_layout(height=600)
        pca_plot_html = pca_fig.to_html(full_html=False)
    else:
        pca_plot_html = "<div class='alert alert-warning'>PCA requires at least 3 numeric columns.</div>"

    # CHANGE 2: GPS FLIGHT PATH MAP (Case-Insensitive check)
    map_html = ""
    lat_col = None
    lon_col = None
    
    # Case-insensitive column scan for Latitude & Longitude variations
    for col in df.columns:
        col_lower = col.lower()
        if col_lower == "latitude":
            lat_col = col
        elif col_lower == "longitude":
            lon_col = col

    # If coordinates are present, construct standard OpenStreetMap trajectory line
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
                marker=go.scattermapbox.Marker(size=6, color="red"),
                name="Telemetry Points"
            )
        )
        fig_map.update_layout(
            mapbox_style="open-street-map",
            margin={"r":0,"t":40,"l":0,"b":0},
            height=400
        )
        map_html = fig_map.to_html(full_html=False)

    # CHANGE 3: Telemetry Demo Simulation Mode
    # Serialize data to JSON records list. This is passed directly into template
    # to run simulated real-time updates inside browser JS
    telemetry_json = df.to_json(orient="records")

    return render_template(
        "visualization.html",
        graph_html=graph_html,
        heatmap_html=heatmap_html,
        statistics=statistics,
        kpi_data=kpi_data,
        correlations=correlations,
        engineering_metrics=engineering_metrics,
        health_score=health_score,
        system_status=system_status,
        insights=insights,
        strong_relations=strong_relations,
        anomaly_count=anomaly_count,
        anomaly_records=anomaly_records,
        critical_events=critical_events,
        anomaly_plot_html=anomaly_plot_html,
        pca_plot_html=pca_plot_html,
        pc1_contributions=pc1_contributions[:5],
        pc2_contributions=pc2_contributions[:5],
        pc1_summary=pc1_summary,
        pc2_summary=pc2_summary,
        map_html=map_html,
        telemetry_json=telemetry_json
    )


if __name__ == "__main__":
    app.run(debug=True)
