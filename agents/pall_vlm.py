"""
PALL-VLM -- the vision-language Dental AI agent for X-rays.

If Groq is configured, the uploaded radiograph is sent to a vision-
capable model for a *preliminary, non-diagnostic* read. Otherwise a
mock analyzer returns a safe placeholder result so the appointment
flow can still be demoed end-to-end.

Returns a dict:
    {
        "summary": str,               patient-facing summary
        "severity": "none"|"mild"|"moderate"|"severe",
        "has_finding": bool,
        "model_used": "groq" | "mock",
    }
"""
import mimetypes
from . import llm_client

SYSTEM_PROMPT = """You are PALL-VLM, a dental radiograph triage assistant. You look at \
a dental X-ray image a patient uploaded through a clinic app, BEFORE any dentist has \
reviewed it.

Rules:
- You are NOT making a diagnosis. You are flagging whether anything looks like it may \
need a dentist's attention, in plain, reassuring language.
- Keep it to 2-4 sentences, patient-facing, no jargon dump.
- End your answer with one line in exactly this format so the app can parse it:
  SEVERITY: none|mild|moderate|severe
- Use "severe" only for something that looks like it could be an urgent/emergency \
finding (e.g. clear signs of significant infection/abscess, major fracture). Use "none" \
if the image is unclear, not actually a dental X-ray, or nothing notable is visible.
"""


def _parse_severity(model_text: str) -> str:
    text = model_text.lower()
    for level in ("severe", "moderate", "mild", "none"):
        if f"severity: {level}" in text:
            return level
    return "mild"  # be cautiously conservative if the model didn't follow format


def _mock_analysis() -> dict:
    return {
        "summary": (
            "This is a placeholder read (no vision model is connected in this "
            "deployment). In a live setup, PALL-VLM would highlight anything worth a "
            "dentist's attention here -- for now, please treat this as informational "
            "only and rely on your symptoms and the dentist's in-person review."
        ),
        "severity": "mild",
        "has_finding": True,
        "model_used": "mock",
    }


def analyze(image_path: str) -> dict:
    try:
        if llm_client.available():
            media_type, _ = mimetypes.guess_type(image_path)
            media_type = media_type or "image/jpeg"
            model_text = llm_client.ask_vision(
                SYSTEM_PROMPT,
                "Please review this dental X-ray and give your preliminary, "
                "non-diagnostic read for the patient.",
                image_path,
                media_type,
            )
            severity = _parse_severity(model_text)
            summary = model_text.split("SEVERITY:")[0].strip()
            return {
                "summary": summary,
                "severity": severity,
                "has_finding": severity != "none",
                "model_used": "groq",
            }
    except Exception:
        pass
    return _mock_analysis()
