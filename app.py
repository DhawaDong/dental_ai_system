"""
Dental AI Appointment System
=============================
Flask application factory. Wires together the blueprints (pages),
the SQLite database, and the LangGraph-style orchestrator that
powers the agentic flow described in the architecture diagram:

    Patient (voice / text / x-ray)
        -> Speech-to-Text / PALL-VLM (pre-processing)
        -> LangGraph Orchestrator
        -> Dental AI (PALL-Text / PALL-VLM)
        -> Safety / Triage
        -> Education | Ask follow-up | Appointment Agent
        -> Nearest suitable slot -> Patient confirms -> Appointment
"""
import os
from flask import Flask

from config import Config
from db import init_db


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["XRAY_UPLOAD_FOLDER"], exist_ok=True)

    # Initialise SQLite schema + demo data (idempotent)
    init_db(app)

    # Register blueprints (pages)
    from routes.main import main_bp
    from routes.chat import chat_bp
    from routes.xray import xray_bp
    from routes.appointment import appointment_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(xray_bp)
    app.register_blueprint(appointment_bp)

    @app.context_processor
    def inject_globals():
        return {"app_name": app.config["APP_NAME"]}

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, host="0.0.0.0", port=5000)
