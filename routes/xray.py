import os
import uuid

from flask import Blueprint, render_template, request, jsonify, current_app, session

from routes.chat import _get_session_id, _log_message
from orchestrator.build import run_orchestrator

xray_bp = Blueprint("xray", __name__)


def _allowed_file(filename: str) -> bool:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in current_app.config["ALLOWED_XRAY_EXTENSIONS"]


@xray_bp.route("/xray")
def xray_page():
    return render_template("xray.html")


@xray_bp.route("/api/xray/analyze", methods=["POST"])
def xray_analyze():
    if "xray_image" not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    file = request.files["xray_image"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400
    if not _allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type"}), 400

    ext = file.filename.rsplit(".", 1)[-1].lower()
    stored_name = f"{uuid.uuid4().hex}.{ext}"
    save_path = os.path.join(current_app.config["XRAY_UPLOAD_FOLDER"], stored_name)
    file.save(save_path)

    accompanying_text = (request.form.get("message") or "").strip()

    session_id = _get_session_id()
    _log_message(session_id, "patient", "xray",
                 accompanying_text or "[uploaded an X-ray image]")

    result = run_orchestrator(
        input_type="xray",
        patient_text=accompanying_text,
        image_path=save_path,
    )

    _log_message(session_id, "agent", "xray", result["final_message"],
                 triage_level=result.get("triage_level"))

    response = {
        "message": result["final_message"],
        "triage_level": result.get("triage_level"),
        "triage_rationale": result.get("triage_rationale"),
        "route_taken": result.get("route_taken"),
        "image_url": f"/static/uploads/xrays/{stored_name}",
        "image_analysis": result.get("image_analysis"),
        "graph_trace": result.get("graph_trace"),
    }

    if result.get("route_taken") == "appointment":
        response["candidate_slots"] = result.get("candidate_slots", [])
        response["reason"] = accompanying_text or "X-ray finding follow-up"

    return jsonify(response)
