"""
Node functions for the LangGraph-style orchestrator. Each takes the
shared `state` dict and returns a partial update, matching the
LangGraph node signature so this is a drop-in swap if you later wire
up the real `langgraph` package (see orchestrator/graph.py docstring).

Expected incoming state keys (set by the Flask route before invoke()):
    input_type   : "voice" | "text" | "xray"
    patient_text : str (transcript or typed text; may be "" for pure X-ray uploads)
    image_path   : str | None (path to uploaded X-ray, if any)
"""
from agents import pall_text, pall_vlm, safety_triage
from agents.appointment_agent import find_candidate_slots


def node_dental_ai(state: dict) -> dict:
    """Runs PALL-Text and/or PALL-VLM depending on what the patient submitted."""
    update = {}

    if state.get("image_path"):
        vlm_result = pall_vlm.analyze(state["image_path"])
        update["image_analysis"] = vlm_result
    else:
        update["image_analysis"] = None

    patient_text = state.get("patient_text", "") or ""
    if patient_text.strip():
        update["ai_text_response"] = pall_text.respond(patient_text)
    elif update["image_analysis"]:
        # X-ray only, no accompanying message
        update["ai_text_response"] = update["image_analysis"]["summary"]
    else:
        update["ai_text_response"] = (
            "I didn't quite catch a symptom description or an image -- could you tell "
            "me a bit about what's going on?"
        )

    return update


def node_safety_triage(state: dict) -> dict:
    image_analysis = state.get("image_analysis")
    has_finding = bool(image_analysis and image_analysis.get("has_finding"))
    severity = image_analysis["severity"] if image_analysis else "none"

    result = safety_triage.classify(
        state.get("patient_text", ""),
        has_image_finding=has_finding,
        image_severity=severity,
    )
    return {
        "triage_level": result.level,
        "triage_signals": result.matched_signals,
        "triage_rationale": result.rationale,
    }


def route_after_triage(state: dict) -> str:
    level = state.get("triage_level")
    if level in ("EMERGENCY", "DENTIST_NEEDED"):
        return "appointment"
    if level == "ASK_QUESTION":
        return "ask"
    return "education"


def node_education(state: dict) -> dict:
    return {
        "route_taken": "education",
        "final_message": state.get("ai_text_response", ""),
    }


def node_ask_question(state: dict) -> dict:
    return {
        "route_taken": "ask_question",
        "final_message": state.get("ai_text_response", ""),
    }


def node_appointment(state: dict) -> dict:
    slots = find_candidate_slots(state.get("triage_level", "DENTIST_NEEDED"))
    return {
        "route_taken": "appointment",
        "final_message": state.get("ai_text_response", ""),
        "candidate_slots": slots,
    }
