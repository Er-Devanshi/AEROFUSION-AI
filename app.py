"""
AEROFUSION AI — application entry point.

Development:
    python app.py

Flask CLI:
    flask run

Production (gunicorn):
    gunicorn --workers 4 --bind 127.0.0.1:8000 app:app

Environment variables are loaded from a .env file automatically.
Copy .env.example to .env and set AEROFUSION_SECRET before first run.
"""

import os
from aerofusion import create_app

app = create_app()

if __name__ == "__main__":
    host  = os.environ.get("FLASK_HOST", "127.0.0.1")
    port  = int(os.environ.get("FLASK_PORT", 5000))
    debug = os.environ.get("FLASK_ENV", "development") == "development"
    app.run(debug=debug, host=host, port=port)
