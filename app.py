from flask import Flask, render_template, request, send_file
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

UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/upload", methods=["POST"])
def upload_file():

    file = request.files["file"]

    if file:

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            file.filename
        )

        file.save(filepath)

        with open(filepath, "r") as uploaded_file:

            sample = uploaded_file.read(1024)

            detected = csv.Sniffer().sniff(sample)

            delimiter = detected.delimiter


        return render_template(
            "delimiter_choice.html",
            filename=file.filename
        )


@app.route("/convert", methods=["POST"])
def convert_file():

    filename = request.form["filename"]

    new_delimiter = request.form["delimiter"]

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    with open(filepath, "r") as uploaded_file:

        sample = uploaded_file.read(1024)

        detected = csv.Sniffer().sniff(sample)

        old_delimiter = detected.delimiter


    df = pd.read_csv(
        filepath,
        delimiter=old_delimiter
    )

    output_filename = "converted_" + filename

    output_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        output_filename
    )

    df.to_csv(
        output_path,
        sep=new_delimiter,
        index=False
    )

    return render_template(
    "conversion_success.html",
    filename=output_filename
)

@app.route("/download/<filename>")
def download_file(filename):

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    return send_file(
        filepath,
        as_attachment=True
    )

@app.route("/analyze/<filename>")
def analyze_file(filename):

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    sample = open(
        filepath,
        "r"
    ).read(1024)

    delimiter = csv.Sniffer().sniff(
        sample
    ).delimiter

    df = pd.read_csv(
        filepath,
        delimiter=delimiter
    )

    column_info = {}

    for column in df.columns:

        if pd.api.types.is_numeric_dtype(
            df[column]
        ):

            column_info[column] = "Numeric"

        else:

            column_info[column] = "Text"

    return render_template(
        "analysis.html",
        column_info=column_info,
        filename=filename
    )

@app.route("/relationships", methods=["POST"])
def relationships():

    filename = request.form["filename"]

    x_columns = request.form.getlist(
        "x_columns"
    )

    y_columns = request.form.getlist(
        "y_columns"
    )

    relationships = []

    for x in x_columns:

        for y in y_columns:

            relationships.append(
                f"{y} vs {x}"
            )

    return render_template(

        "relationships.html",

        relationships=relationships,

        filename=filename

    )

@app.route("/generate_visualization", methods=["POST"])
def generate_visualization():

    recommendation = request.form["recommendation"]

    # FIXED — dynamic filename from form
    filename = request.form["filename"]
    filepath = os.path.join(
    app.config["UPLOAD_FOLDER"],
    filename
)

    with open(filepath, "r") as uploaded_file:

        sample = uploaded_file.read(1024)

        detected = csv.Sniffer().sniff(sample)

        delimiter = detected.delimiter

    df = pd.read_csv(
        filepath,
        delimiter=delimiter
    )

    if "vs" in recommendation:

        left_part = recommendation.split("vs")[0].strip()

        right_part = recommendation.split("vs")[1]

        right_part = right_part.split("(")[0].strip()

        fig = px.scatter(
            df,
            x=left_part,
            y=right_part
        )

    else:

        column = recommendation.split("Distribution")[0].strip()

        fig = px.histogram(
            df,
            x=column
        )

    graph_html = fig.to_html(
        full_html=False
    )

    return render_template(
        "visualization.html",
        graph_html=graph_html
    )    
   
  
@app.route("/visualize", methods=["POST"])
def visualize():

    filename = request.form["filename"]
    relationships = request.form.getlist("relationships")
    scaling = request.form["scaling"]
    graph_type = request.form["graph_type"]

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        filename
    )

    sample = open(filepath, "r").read(1024)

    delimiter = csv.Sniffer().sniff(
        sample
    ).delimiter

    df = pd.read_csv(
        filepath,
        delimiter=delimiter
    )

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

            if scaling == "minmax":

                x_data = MinMaxScaler().fit_transform(
                    df[[x]]
                ).flatten()

                y_data = MinMaxScaler().fit_transform(
                    df[[y]]
                ).flatten()

            elif scaling == "standard":

                x_data = StandardScaler().fit_transform(
                    df[[x]]
                ).flatten()

                y_data = StandardScaler().fit_transform(
                    df[[y]]
                ).flatten()

            if graph_type == "line":

                fig.add_trace(
                    go.Scatter(
                        x=x_data,
                        y=y_data,
                        mode="lines",
                        name=relation
                    )
                )

            elif graph_type == "scatter":

                fig.add_trace(
                    go.Scatter(
                        x=x_data,
                        y=y_data,
                        mode="markers",
                        name=relation
                    )
                )
               

    graph_html = fig.to_html(
        full_html=False
    )

    statistics = {}

    for relation in relationships:

        y, x = relation.split(" vs ")

        if y in df.columns:

            statistics[y] = {

                "min": round(df[y].min(), 2),

                "max": round(df[y].max(), 2),

                "range": round(
                    df[y].max() - df[y].min(),
                    2
                ),

                "mean": round(df[y].mean(), 2),

                "variance": round(df[y].var(), 2),

                "std": round(df[y].std(), 2),

                "count": len(df[y])

            }
            
    


    for relation in relationships:

        y, x = relation.split(" vs ")

        if y in df.columns:

            mean_value = abs(df[y].mean())
            std_value = df[y].std()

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

                "range": round(
                    df[y].max() - df[y].min(),
                    2
                ),

                "mean": round(df[y].mean(), 2),

                "variance": round(df[y].var(), 2),

                "std": round(df[y].std(), 2),

                "count": len(df[y]),

                "status": status

            }

    kpi_data = {

        "records": len(df),
        "anomalies": 0,

        "max_altitude": round(
            df["Altitude"].max(),
            2
        ) if "Altitude" in df.columns else "N/A",

        "max_velocity": round(
            df["Velocity"].max(),
            2
        ) if "Velocity" in df.columns else "N/A",

        "max_acceleration": round(
            df["Acceleration"].max(),
            2
        ) if "Acceleration" in df.columns else "N/A"

    }

    correlations = []

    for relation in relationships:

        y, x = relation.split(" vs ")

        if (
            x in df.columns
            and y in df.columns
            and pd.api.types.is_numeric_dtype(df[x])
            and pd.api.types.is_numeric_dtype(df[y])
        ):

            corr_value = round(
                df[x].corr(df[y]),
                3
            )

            if abs(corr_value) > 0.7:
                strength = "Strong"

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
    engineering_metrics = {}

    if (
        "Altitude" in df.columns
        and "Time" in df.columns
    ):

        altitude_change = (
            df["Altitude"].iloc[-1]
            - df["Altitude"].iloc[0]
        )

        time_change = (
            df["Time"].iloc[-1]
            - df["Time"].iloc[0]
        )

        if time_change != 0:

            engineering_metrics[
                "Average Climb Rate"
            ] = round(
                altitude_change / time_change,
                2
            )

    if "Velocity" in df.columns:

        engineering_metrics[
            "Maximum Velocity"
        ] = round(
            df["Velocity"].max(),
            2
        )

    if "Acceleration" in df.columns:

        engineering_metrics[
            "Maximum Acceleration"
        ] = round(
            df["Acceleration"].max(),
            2
        )

    numeric_df = df.select_dtypes(
        include=["number"]
    )

    heatmap_html = ""

    if len(numeric_df.columns) > 1:

        corr_matrix = numeric_df.corr()

        heatmap = px.imshow(
            corr_matrix,
            text_auto=True,
            aspect="auto",
            title="Correlation Heatmap"
        )

        heatmap_html = heatmap.to_html(
            full_html=False
        )
        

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


    insights = []

    for parameter, values in statistics.items():

        if values["status"] == "Healthy":

            insights.append(
                f"{parameter} is stable."
            )

        elif values["status"] == "Monitor":

            insights.append(
                f"{parameter} should be monitored."
            )

        else:

            insights.append(
                f"{parameter} shows abnormal behaviour."
            )


    if "Temperature" in statistics:

        if statistics["Temperature"]["status"] == "Warning":

            insights.append(
                "Temperature shows abnormal behaviour."
            )


    if "Fuel" in df.columns:

        fuel_drop = df["Fuel"].iloc[0] - df["Fuel"].iloc[-1]

        if fuel_drop > 300:

            insights.append(
                "Fuel consumption is high."
            )


    if "Velocity" in df.columns:

        if df["Velocity"].max() > 4:

            insights.append(
                "Velocity reached high operational values."
            )


    if len(insights) == 0:

        insights.append(
            "All monitored systems appear healthy."
        )


    strong_relations = []

    for item in correlations:

        if abs(item["corr"]) > 0.7:

            strong_relations.append(
                f'{item["x"]} and {item["y"]} are strongly related.'
            )

# =========================
# PCA DIMENSIONALITY REDUCTION
# =========================

    pca_plot_html = ""

    numeric_df = df.select_dtypes(include=['number'])

    if len(numeric_df.columns) >= 3:
        scaled_data = StandardScaler().fit_transform(numeric_df)

    pca = PCA(n_components=2)

    pca_result = pca.fit_transform(scaled_data)

    feature_names = numeric_df.columns

    pc1_contributions = []
    pc2_contributions = []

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


    pc1_contributions = sorted(
    pc1_contributions,
    key=lambda x: x["weight"],
    reverse=True
    )

    pc2_contributions = sorted(
    pc2_contributions,
    key=lambda x: x["weight"],
    reverse=True
    )

    top_pc1 = [x["feature"] for x in pc1_contributions[:3]]
    top_pc2 = [x["feature"] for x in pc2_contributions[:3]]

    pc1_summary = (
    f"PC1 is primarily influenced by "
    f"{', '.join(top_pc1)}."
    )

    pc2_summary = (
    f"PC2 is primarily influenced by "
    f"{', '.join(top_pc2)}."
    )

    pca_df = pd.DataFrame(
        pca_result,
        columns=["PC1", "PC2"]
    )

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
        height=600
    )

    pca_plot_html = pca_fig.to_html(
        full_html=False
    )       
    
    

   
# ANOMALY DETECTION
# ==========================

    anomaly_count = 0
    anomaly_records = []
    anomaly_plot_html = ""
    anomalies = pd.DataFrame()

    numeric_df = df.select_dtypes(include=['number'])

    if len(numeric_df.columns) > 2:
        model = IsolationForest(
        contamination=0.02,
        random_state=42
    )

    predictions = model.fit_predict(numeric_df)

    df["Anomaly"] = predictions

    anomalies = df[df["Anomaly"] == -1]

    anomaly_count = len(anomalies)
    critical_events = []
    anomaly_plot_html = ""

    if "Time" in df.columns:
        anomaly_fig = px.scatter(
        df,
        x="Time",
        y=df.columns[1],
        color=df["Anomaly"].astype(str),
        title="Anomaly Detection Timeline"
    )

    anomaly_fig.update_layout(
        height=500
    )

    anomaly_plot_html = anomaly_fig.to_html(
        full_html=False
    )

    for index, row in anomalies.head(5).iterrows():
        anomaly_records.append(
        f"Record {index} detected as anomalous."
    )

    event = {
        "record": index
    }
    severity = "Medium"

    if "Acceleration" in df.columns:
        if abs(row["Acceleration"]) > df["Acceleration"].mean() + 2*df["Acceleration"].std():
            severity = "High"

    event["severity"] = severity

    if "Time" in df.columns:
        event["time"] = row["Time"]

    if "Altitude" in df.columns:
        event["altitude"] = round(row["Altitude"], 2)

    if "Velocity" in df.columns:
        event["velocity"] = round(row["Velocity"], 2)

    if "Acceleration" in df.columns:
        event["acceleration"] = round(row["Acceleration"], 2)

    critical_events.append(event)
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
        
        pc2_summary=pc2_summary
        
        
)

    



if __name__ == "__main__":
    app.run(debug=True)