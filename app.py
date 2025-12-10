# app.py
# Minimal Flask application for the SID-Dashboard project.
# - Provides a simple API for health checks and sample data
# - Serves a frontend from the `static/` folder (if present)
# - Loads configuration from environment variables and an optional .env file

from __future__ import annotations

import os
import logging
from datetime import datetime
from typing import Any, Dict

from flask import Flask, jsonify, send_from_directory, request, abort
from flask_cors import CORS

try:
    # optional dependency to load a .env file in development
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# Basic config from environment
PORT = int(os.environ.get("PORT", 5000))
HOST = os.environ.get("HOST", "0.0.0.0")
FLASK_DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() in ("1", "true", "yes")
SECRET_KEY = os.environ.get("SECRET_KEY", "change-me")
STATIC_FOLDER = os.environ.get("STATIC_FOLDER", "static")

# Create Flask app
app = Flask(__name__, static_folder=STATIC_FOLDER, static_url_path="")
app.config["SECRET_KEY"] = SECRET_KEY
app.config["JSONIFY_PRETTYPRINT_REGULAR"] = True

# Enable CORS for AJAX requests from the frontend. Adjust origins in production.
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Logging
handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter(
    "%(asctime)s %(levelname)s [%(name)s] %(message)s"
))
app.logger.setLevel(logging.DEBUG if FLASK_DEBUG else logging.INFO)
app.logger.addHandler(handler)

# --- Helper functions ---

def now_iso() -> str:
    return datetime.utcnow().isoformat() + "Z"


def sample_data() -> Dict[str, Any]:
    # Replace or expand this with real data access in the project.
    return {
        "id": "sample",
        "name": "SID Dashboard sample",
        "created_at": now_iso(),
        "metrics": {
            "active_users": 42,
            "errors_last_hour": 0,
        },
    }


# --- Routes ---

@app.route("/api/health", methods=["GET"])  # health check for orchestrators
def health() -> Any:
    app.logger.debug("health check requested")
    return jsonify({"status": "ok", "time": now_iso()})


@app.route("/api/ping", methods=["GET"])  # simple ping
def ping() -> Any:
    return jsonify({"message": "pong", "time": now_iso()})


@app.route("/api/data", methods=["GET"])
def get_data() -> Any:
    """Return sample JSON data. In the real app this should query the database or
    another backend service and return serialized results.
    """
    app.logger.debug("/api/data requested, args=%s", request.args)

    # Example query parameter to simulate filtering
    if request.args.get("id") == "error":
        app.logger.warning("Simulated client error requested")
        abort(400, description="simulated bad request")

    return jsonify(sample_data())


# Serve the frontend index if static files exist. Useful for a single-repo deploy.
@app.route("/", defaults={"path": "index.html"})
@app.route("/<path:path>")
def serve_frontend(path: str) -> Any:
    static_dir = os.path.join(os.getcwd(), app.static_folder or "static")
    app.logger.debug("serve_frontend path=%s static_dir=%s", path, static_dir)
    if os.path.exists(os.path.join(static_dir, path)):
        return send_from_directory(static_dir, path)
    # If the file doesn't exist, try serving index.html for SPA routing
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return send_from_directory(static_dir, "index.html")
    # If no frontend is present, return a small informational JSON
    return jsonify({
        "project": "SID-Dashboard",
        "message": "No frontend static files found. Use /api/* endpoints or add a static/ folder.",
    })


# Error handlers
@app.errorhandler(400)
def bad_request(e: Exception) -> Any:
    app.logger.error("400 error: %s", e)
    return jsonify({"error": "bad_request", "message": str(e)}), 400


@app.errorhandler(404)
def not_found(e: Exception) -> Any:
    app.logger.warning("404 not found: %s", e)
    return jsonify({"error": "not_found", "message": "Resource not found"}), 404


@app.errorhandler(500)
def internal_error(e: Exception) -> Any:
    app.logger.exception("500 internal error: %s", e)
    return jsonify({"error": "internal_error", "message": "An internal error occurred"}), 500


# Entry point
if __name__ == "__main__":
    app.logger.info("Starting SID-Dashboard app on %s:%d debug=%s", HOST, PORT, FLASK_DEBUG)
    # Use the built-in server for development only.
    app.run(host=HOST, port=PORT, debug=FLASK_DEBUG)
