"""
AEROFUSION AI — centralised error handlers.
"""

import logging
from flask import Flask, render_template

logger = logging.getLogger("aerofusion")


def register_error_handlers(app: Flask) -> None:

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", code=400,
                               message="Bad request. Please check your input."), 400

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404,
                               message="Page not found."), 404

    @app.errorhandler(413)
    def too_large(e):
        return render_template("error.html", code=413,
                               message="Uploaded file is too large (max 64 MB)."), 413

    @app.errorhandler(500)
    def server_error(e):
        logger.exception("Internal server error")
        return render_template("error.html", code=500,
                               message="An internal error occurred. Check your file format."), 500
