from flask import Blueprint, render_template, request, jsonify, abort

from agents.appointment_agent import find_candidate_slots, book_slot, get_appointment

appointment_bp = Blueprint("appointment", __name__)


@appointment_bp.route("/appointment")
def appointment_page():
    triage_level = request.args.get("triage_level", "DENTIST_NEEDED")
    reason = request.args.get("reason", "")
    slots = find_candidate_slots(triage_level)
    return render_template(
        "appointment.html", slots=slots, triage_level=triage_level, reason=reason
    )


@appointment_bp.route("/api/appointment/slots")
def appointment_slots():
    triage_level = request.args.get("triage_level", "DENTIST_NEEDED")
    return jsonify({"slots": find_candidate_slots(triage_level)})


@appointment_bp.route("/api/appointment/book", methods=["POST"])
def appointment_book():
    data = request.get_json(force=True, silent=True) or {}
    required = ["patient_name", "phone", "slot_id"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    try:
        appointment_id = book_slot(
            patient_name=data["patient_name"],
            phone=data["phone"],
            email=data.get("email", ""),
            slot_id=int(data["slot_id"]),
            reason=data.get("reason", ""),
            triage_level=data.get("triage_level", "DENTIST_NEEDED"),
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 409

    return jsonify({"appointment_id": appointment_id,
                     "redirect": f"/appointment/confirmation/{appointment_id}"})


@appointment_bp.route("/appointment/confirmation/<int:appointment_id>")
def appointment_confirmation(appointment_id):
    appt = get_appointment(appointment_id)
    if appt is None:
        abort(404)
    return render_template("confirmation.html", appt=appt)
