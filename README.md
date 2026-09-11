# AEROFUSION AI

**AI-Powered Flight Telemetry Analysis and Anomaly Detection Platform**

AEROFUSION AI is a web-based flight telemetry intelligence platform designed to analyze aviation and aerospace telemetry datasets using machine learning, statistical analysis, data visualization, and automated reporting.

The platform allows users to upload telemetry data in CSV or TXT format, automatically process the dataset, detect anomalies, identify flight phases, analyze relationships between parameters, generate visualizations, perform forecasting, and export a detailed PDF analysis report.

---

## Overview

Flight telemetry datasets contain large amounts of information about an aircraft or aerospace vehicle, including parameters such as altitude, velocity, fuel level, GPS coordinates, and other engineering measurements.

Analyzing these datasets manually can be time-consuming and makes it difficult to identify abnormal behavior quickly.

AEROFUSION AI addresses this problem by providing an integrated telemetry analysis pipeline:

```text
Telemetry Dataset
       |
       v
File Upload and Validation
       |
       v
Data Parsing and Preprocessing
       |
       v
Statistical Analysis
       |
       +----------------------+
       |                      |
       v                      v
Isolation Forest        Rolling Z-Score
Anomaly Detection       Anomaly Detection
       |                      |
       +----------+-----------+
                  |
                  v
          Flight Phase Detection
                  |
                  v
        Correlation and PCA Analysis
                  |
                  v
         Forecasting and Insights
                  |
                  v
       Interactive Visualization
                  |
                  v
          PDF Report Generation
```

---

## Key Features

### Telemetry Dataset Upload

* Supports CSV and TXT telemetry files.
* Automatically detects common delimiters.
* Supports comma, semicolon, pipe, and tab-separated datasets.
* Maximum upload size of 64 MB.
* Uploaded files are validated before processing.

### Machine Learning Anomaly Detection

AEROFUSION AI uses multiple approaches to identify unusual telemetry behavior.

#### Isolation Forest

Isolation Forest is used to detect multivariate outliers in telemetry data.

The contamination parameter can be configured to control the expected proportion of anomalies.

#### Rolling Z-Score Detection

The system also performs rolling statistical analysis to identify values that significantly deviate from their local behavior.

This provides a second perspective on abnormal telemetry records.

### Anomaly Feature Contribution

For detected anomalies, the system analyzes individual numerical features and identifies which telemetry parameters contributed most strongly to the abnormal behavior.

The contribution is calculated using standardized deviation from the feature mean.

### Flight Phase Classification

Telemetry records are classified into different flight phases based on altitude behavior:

* Takeoff
* Cruise
* Descent
* Anomaly
* Unknown

The classification uses altitude gradients and detected anomaly labels.

### Statistical Analysis

The platform calculates important statistics for telemetry parameters, including:

* Minimum value
* Maximum value
* Range
* Mean
* Standard deviation
* Parameter status

### Correlation Analysis

AEROFUSION AI supports correlation analysis for numerical telemetry parameters.

It uses:

* Pearson correlation
* Spearman correlation

Correlation heatmaps are generated to help identify relationships between telemetry variables.

### PCA Analysis

Principal Component Analysis is used to reduce the dimensionality of numerical telemetry data and visualize the major patterns present in the dataset.

### Telemetry Forecasting

The platform provides short-term forecasting for parameters such as:

* Altitude
* Velocity

A linear regression model is fitted to recent telemetry observations and used to estimate future values.

The system also determines whether the recent trend is:

* Rising
* Falling
* Stable

### GPS Flight Path Visualization

When latitude and longitude information is available, the platform can visualize the flight path using GPS telemetry data.

Altitude can also be incorporated into the telemetry analysis when available.

### Interactive Data Visualization

The dashboard supports multiple visualization styles, including:

* Line charts
* Scatter plots
* Bar charts
* Correlation heatmaps
* PCA visualizations
* Flight phase timelines
* Anomaly timelines
* GPS flight paths

### PDF Report Generation

AEROFUSION AI can generate a structured PDF report containing:

* Dataset summary
* Flight phase analysis
* AI-generated telemetry insights
* Engineering parameters
* Parameter statistics
* Isolation Forest anomaly analysis
* Correlation analysis
* GPS analysis
* Visualization charts

Chart images can optionally be embedded into generated reports using Kaleido.

### Analysis History

Completed analyses can be stored in a lightweight SQLite database.

The history system records information such as:

* Dataset filename
* Number of records
* Health score
* System status
* Number of anomalies
* Z-score anomaly count
* Flight phase summary
* Analysis timestamp

---

## Technology Stack

### Backend

* Python
* Flask
* SQLite

### Data Processing

* Pandas
* NumPy
* SciPy

### Machine Learning

* Scikit-learn
* Isolation Forest
* PCA
* StandardScaler
* MinMaxScaler
* Linear Regression
* Rolling Z-score analysis

### Visualization

* Plotly
* Plotly Express
* Plotly Graph Objects

### Reporting

* ReportLab
* Kaleido (optional)

### Frontend

* HTML
* Jinja2 Templates
* Bootstrap
* JavaScript

---

## Project Structure

```text
AEROFUSION-AI/
|
├── aerofusion/
│   ├── __init__.py
│   ├── errors.py
│   ├── history.py
│   ├── ml_engine.py
│   ├── pdf_report.py
│   ├── security.py
│   ├── utils.py
│   │
│   └── routes/
│       ├── __init__.py
│       ├── api.py
│       ├── export.py
│       └── main.py
│
├── templates/
│   ├── base.html
│   ├── home.html
│   ├── analysis.html
│   ├── relationships.html
│   ├── visualization.html
│   ├── result.html
│   ├── conversion_success.html
│   ├── delimiter_choice.html
│   └── error.html
│
├── uploads/
│   └── Sample telemetry datasets
│
├── app.py
├── requirements.txt
├── .gitignore
│
└── README.md
```

---

## How the System Works

### 1. Upload Telemetry Data

The user uploads a telemetry dataset through the web interface.

Supported formats:

```text
.csv
.txt
```

The application validates the file and automatically detects its delimiter.

### 2. Dataset Analysis

After uploading the dataset, AEROFUSION AI analyzes its columns and determines whether they contain numerical or textual data.

The user can then select telemetry parameters for further analysis.

### 3. Relationship Selection

Users can select relationships between telemetry parameters.

For example:

```text
Altitude vs Time
Velocity vs Time
Fuel vs Time
Temperature vs Pressure
```

These relationships can be visualized using different graph types.

### 4. Machine Learning Analysis

The telemetry data is passed to the ML engine where multiple analytical techniques are applied.

The system performs:

```text
Isolation Forest
Rolling Z-Score Detection
PCA
Correlation Analysis
Feature Contribution Analysis
Flight Phase Classification
Forecasting
```

### 5. Dashboard Visualization

The processed telemetry data is presented through an interactive dashboard containing charts, statistics, anomalies, flight phases, and engineering insights.

### 6. Report Generation

The final analysis can be exported as a PDF report containing the important findings and visualizations.

---

## Machine Learning Pipeline

The core telemetry processing is implemented in:

```text
aerofusion/ml_engine.py
```

The pipeline includes several analytical stages.

### Isolation Forest

Isolation Forest identifies observations that are significantly different from the rest of the telemetry dataset.

The anomaly label is represented as:

```text
1  = Normal
-1 = Anomaly
```

### Rolling Z-Score

For every numerical telemetry parameter, a rolling mean and standard deviation are calculated.

A record is considered statistically unusual when its rolling Z-score exceeds the configured threshold.

The default threshold is:

```text
3.0
```

### Feature Contribution

For every detected anomaly, numerical features are compared against their mean and standard deviation.

The system ranks features according to their standardized deviation and reports the strongest contributors.

### PCA

Principal Component Analysis transforms multiple correlated telemetry variables into principal components.

This makes it easier to identify major patterns and visualize high-dimensional telemetry data.

---

## API

AEROFUSION AI provides a telemetry API endpoint used by the dashboard.

### Get Telemetry Data

```http
GET /api/telemetry/<filename>
```

Example:

```text
/api/telemetry/sample_airship_data.csv
```

The endpoint returns the telemetry records in JSON format.

---

## Main Application Routes

| Route                       | Method | Purpose                               |
| --------------------------- | ------ | ------------------------------------- |
| `/`                         | GET    | Home page and file upload             |
| `/upload`                   | POST   | Upload telemetry dataset              |
| `/analyze/<filename>`       | GET    | Analyze uploaded dataset              |
| `/relationships`            | POST   | Select telemetry relationships        |
| `/visualize`                | POST   | Generate telemetry analysis dashboard |
| `/api/telemetry/<filename>` | GET    | Return telemetry records as JSON      |

---

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/AEROFUSION-AI.git
```

Move into the project directory:

```bash
cd AEROFUSION-AI
```

### 2. Create a Virtual Environment

Windows:

```bash
python -m venv venv
```

Activate it:

```bash
venv\Scripts\activate
```

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Optional: Install Kaleido

Kaleido is optional and is used for embedding Plotly charts into PDF reports.

```bash
pip install kaleido
```

---

## Configuration

AEROFUSION AI supports environment variables through a `.env` file.

Create a `.env` file in the project root:

```env
AEROFUSION_SECRET=your-secret-key
FLASK_ENV=development
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
```

For production deployments, use a strong randomly generated value for `AEROFUSION_SECRET`.

Do not commit `.env` files to Git.

---

## Running the Application

Start the Flask application with:

```bash
python app.py
```

The application will run on:

```text
http://127.0.0.1:5000
```

Open the address in your browser and upload a telemetry dataset.

---

## Production Deployment

For production environments, the project can be served using Gunicorn.

```bash
gunicorn --workers 4 --bind 127.0.0.1:8000 app:app
```

For a production deployment, it is recommended to place the application behind a reverse proxy such as Nginx and configure appropriate security, logging, and environment settings.

---

## Example Dataset

The repository contains sample telemetry datasets that can be used to test the application.

Example files include:

```text
sample_airship_data.csv
AEROFUSION_AI_Telemetry_Dataset.csv
AEROFUSION_AI_Professional_Telemetry_Dataset.csv
sample_pipe_data.txt
```

A typical telemetry dataset may contain parameters such as:

```text
Time
Altitude
Velocity
Fuel
Latitude
Longitude
Temperature
Pressure
```

The application attempts to identify common parameter names automatically, so datasets do not necessarily need to use exactly these column names.

---

## Security

AEROFUSION AI includes several basic security measures.

### CSRF Protection

File-upload and form-based POST requests use session-based CSRF tokens.

### File Validation

Uploaded files are validated based on their extension and MIME type.

### Secure Filenames

Uploaded filenames are sanitized using Werkzeug's `secure_filename()` utility.

### File Size Limit

The application limits uploads to:

```text
64 MB
```

### Secret Management

Application secrets can be supplied through environment variables instead of being hard-coded into the source code.

---

## Performance Considerations

AEROFUSION AI is designed primarily for telemetry analysis through a Flask-based web application.

For larger datasets:

* Avoid unnecessarily large uploads.
* Use appropriate numerical columns for ML analysis.
* Limit the number of visualization relationships when possible.
* Use a production WSGI server instead of Flask's development server.

---

## Limitations

The current implementation has several practical limitations:

* Forecasting uses a simple linear regression approach.
* Flight phase classification primarily relies on altitude gradients.
* Machine learning results depend on the quality and characteristics of the telemetry dataset.
* PDF chart embedding requires Kaleido.
* The application is primarily designed for structured CSV/TXT telemetry data.
* Production deployments require additional infrastructure and security configuration.

---

## Future Improvements

Potential future improvements include:

* Real-time telemetry streaming
* LSTM-based time-series forecasting
* More advanced anomaly detection models
* Automated model selection
* Real-time anomaly alerts
* 3D flight trajectory visualization
* Database-backed telemetry storage
* User authentication and role-based access
* Cloud deployment
* Model performance monitoring
* Automated anomaly explanations
* More advanced aerospace-specific health indicators

---

## Use Cases

AEROFUSION AI can be adapted for applications such as:

* Aircraft telemetry analysis
* UAV and drone monitoring
* Aerospace research
* Flight data analysis
* Anomaly detection
* Engineering parameter monitoring
* Experimental vehicle telemetry
* Aviation data visualization
* Research and academic projects

---

## Research and Project Reports

The project includes supporting documentation and project reports covering the AEROFUSION AI system and its development.

These documents can be used to understand the project's research background, methodology, implementation, and results.

---

## Contributing

Contributions are welcome.

To contribute:

1. Fork the repository.
2. Create a new branch.

```bash
git checkout -b feature/your-feature
```

3. Make your changes.
4. Test the application.
5. Commit your changes.

```bash
git commit -m "Add your feature"
```

6. Push the branch.

```bash
git push origin feature/your-feature
```

7. Open a Pull Request.

When contributing, please keep the existing project structure and avoid committing generated files, uploaded datasets, environment files, virtual environments, or secrets.

---

## License

This project does not currently specify a license.

If you plan to make the repository publicly available, consider adding an appropriate open-source license such as MIT, Apache-2.0, or GPL-3.0.

---

## Author

**Devanshi Sharma**

AEROFUSION AI was developed as an aerospace telemetry intelligence and machine-learning project combining Flask, data science, machine learning, visualization, and automated reporting.

---

## Project Status

**Status: Active Development**

The current version provides a complete telemetry analysis workflow including data ingestion, anomaly detection, flight phase classification, statistical analysis, visualization, forecasting, analysis history, and PDF reporting.
