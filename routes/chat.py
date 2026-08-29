import uuid

from flask import Blueprint, render_template, request, jsonify, session

from db import get_db
from agents.speech_to_text import transcribe
from orchestrator.build import run_orchestrator

chat_bp = Blueprint("chat", __name__)


def _get_session_id() -> str:
    if "chat_session_id" not in session:
        session["chat_session_id"] = str(uuid.uuid4())
    sid = session["chat_session_id"]
    db = get_db()
    db.execute("INSERT OR IGNORE INTO chat_session (id) VALUES (?)", (sid,))
    db.commit()
    return sid


def _log_message(session_id, role, input_type, content, triage_level=None):
    db = get_db()
    db.execute(
        """INSERT INTO chat_message (session_id, role, input_type, content, triage_level)
           VALUES (?, ?, ?, ?, ?)""",
        (session_id, role, input_type, content, triage_level),
    )
    db.commit()


@chat_bp.route("/chat")
def chat_page():
    session_id = _get_session_id()
    db = get_db()
    history = db.execute(
        "SELECT * FROM chat_message WHERE session_id = ? ORDER BY id ASC", (session_id,)
    ).fetchall()
    return render_template("chat.html", history=history)


@chat_bp.route("/api/chat/message", methods=["POST"])
def chat_message():
    """
    Handles both text and voice input. Voice audio is transcribed
    client-side (Web Speech API) and posted here as plain text with
    input_type='voice', matching the STT box in the architecture
    diagram without needing a server-side ASR dependency.
    """
    data = request.get_json(force=True, silent=True) or {}
    raw_text = (data.get("message") or "").strip()
    input_type = data.get("input_type", "text")

    if not raw_text:
        return jsonify({"error": "Empty message"}), 400

    session_id = _get_session_id()

    patient_text = transcribe(raw_text) if input_type == "voice" else raw_text
    _log_message(session_id, "patient", input_type, patient_text)

    result = run_orchestrator(input_type=input_type, patient_text=patient_text)

    _log_message(session_id, "agent", input_type, result["final_message"],
                 triage_level=result.get("triage_level"))

    response = {
        "message": result["final_message"],
        "triage_level": result.get("triage_level"),
        "triage_rationale": result.get("triage_rationale"),
        "route_taken": result.get("route_taken"),
        "graph_trace": result.get("graph_trace"),
    }

    if result.get("route_taken") == "appointment":
        response["candidate_slots"] = result.get("candidate_slots", [])
        response["reason"] = patient_text

    return jsonify(response)
