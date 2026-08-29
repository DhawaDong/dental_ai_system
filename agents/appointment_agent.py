"""
Appointment Agent.

Cross-references patient urgency (triage level) against dentist slot
availability in the clinic DB and proposes the nearest suitable slot.
Mirrors the "Patient slots / Dentist slots / Clinic DB -> Nearest
suitable slot -> Patient confirms -> Appointment" part of the diagram.
"""
from datetime import datetime
from db import get_db


def find_candidate_slots(triage_level: str, limit: int = 5):
    """
    Returns the nearest available slots, ordered soonest-first.
    EMERGENCY simply means "soonest possible, any dentist" -- in a
    production system this might also page an on-call dentist.
    """
    db = get_db()
    now = datetime.now().isoformat(timespec="minutes")
    rows = db.execute(
        """
        SELECT slot.id AS slot_id, slot.start_time, dentist.id AS dentist_id,
               dentist.name AS dentist_name, dentist.specialty
        FROM slot
        JOIN dentist ON dentist.id = slot.dentist_id
        WHERE slot.is_booked = 0 AND slot.start_time >= ?
        ORDER BY slot.start_time ASC
        LIMIT ?
        """,
        (now, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def book_slot(patient_name: str, phone: str, email: str, slot_id: int,
              reason: str, triage_level: str):
    db = get_db()
    slot = db.execute("SELECT * FROM slot WHERE id = ?", (slot_id,)).fetchone()
    if slot is None:
        raise ValueError("Slot not found")
    if slot["is_booked"]:
        raise ValueError("That slot was just booked by someone else -- please pick another.")

    cur = db.execute(
        "INSERT INTO patient (name, phone, email) VALUES (?, ?, ?)",
        (patient_name, phone, email),
    )
    patient_id = cur.lastrowid

    db.execute("UPDATE slot SET is_booked = 1 WHERE id = ?", (slot_id,))
    cur = db.execute(
        """INSERT INTO appointment (patient_id, slot_id, reason, triage_level, status)
           VALUES (?, ?, ?, ?, 'confirmed')""",
        (patient_id, slot_id, reason, triage_level),
    )
    db.commit()
    return cur.lastrowid


def get_appointment(appointment_id: int):
    db = get_db()
    row = db.execute(
        """
        SELECT appointment.*, patient.name AS patient_name, patient.phone, patient.email,
               slot.start_time, dentist.name AS dentist_name, dentist.specialty
        FROM appointment
        JOIN patient ON patient.id = appointment.patient_id
        JOIN slot ON slot.id = appointment.slot_id
        JOIN dentist ON dentist.id = slot.dentist_id
        WHERE appointment.id = ?
        """,
        (appointment_id,),
    ).fetchone()
    return dict(row) if row else None
