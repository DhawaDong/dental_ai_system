"""
Safety / Triage node.

Classifies the patient's situation into one of:
    EMERGENCY        -- book urgently / advise ER if severe
    DENTIST_NEEDED    -- book a routine/soon appointment
    ASK_QUESTION      -- not enough information, ask a follow-up
    EDUCATION         -- self-care guidance is sufficient for now

This is intentionally rule-based (keyword + heuristic scoring) rather
than left entirely to a generative model, since triage is a safety
critical decision. An LLM (PALL-Text) still contributes free-text
guidance, but this module has the final say on the *routing* decision
so behaviour stays predictable and auditable.
"""
from dataclasses import dataclass

EMERGENCY_KEYWORDS = [
    "uncontrolled bleeding", "won't stop bleeding", "wont stop bleeding",
    "knocked out tooth", "tooth knocked out", "tooth fell out", "avulsed",
    "severe swelling", "face swollen", "swollen face", "difficulty breathing",
    "difficulty swallowing", "can't swallow", "cant swallow",
    "high fever", "fever and swelling", "jaw broken", "broken jaw",
    "trauma", "accident", "hit my mouth", "severe pain", "unbearable pain",
    "spreading swelling", "pus", "abscess",
]

DENTIST_NEEDED_KEYWORDS = [
    "toothache", "tooth pain", "pain when i chew", "sensitive to cold",
    "sensitive to hot", "cracked tooth", "chipped tooth", "cavity",
    "bleeding gums", "loose tooth", "wisdom tooth", "filling fell out",
    "crown fell out", "broken filling", "gum pain", "swollen gum",
    "bad breath that won't go away", "pain for", "days of pain",
    "throbbing", "dull ache", "constant pain",
]

EDUCATION_KEYWORDS = [
    "how to brush", "how often should i floss", "whitening", "sensitive teeth tips",
    "prevent cavities", "is it normal", "general question", "diet advice",
    "braces care", "retainer", "mouthwash", "teething",
]


def _contains_any(text: str, keywords) -> list:
    text = text.lower()
    return [kw for kw in keywords if kw in text]


@dataclass
class TriageResult:
    level: str            # EMERGENCY | DENTIST_NEEDED | ASK_QUESTION | EDUCATION
    matched_signals: list
    rationale: str


def classify(patient_text: str, has_image_finding: bool = False,
             image_severity: str = "none") -> TriageResult:
    """
    patient_text: raw/combined patient message (voice transcript or typed text)
    has_image_finding: True if PALL-VLM found a notable radiographic finding
    image_severity: 'none' | 'mild' | 'moderate' | 'severe' (from PALL-VLM)
    """
    text = patient_text or ""

    if image_severity == "severe":
        return TriageResult(
            "EMERGENCY", ["severe finding on X-ray"],
            "The X-ray shows a finding significant enough to need urgent dental attention."
        )

    emergency_hits = _contains_any(text, EMERGENCY_KEYWORDS)
    if emergency_hits:
        return TriageResult(
            "EMERGENCY", emergency_hits,
            "Symptoms described match patterns associated with a dental emergency."
        )

    dentist_hits = _contains_any(text, DENTIST_NEEDED_KEYWORDS)
    if dentist_hits or has_image_finding or image_severity in ("mild", "moderate"):
        signals = dentist_hits + (["radiographic finding"] if has_image_finding else [])
        return TriageResult(
            "DENTIST_NEEDED", signals,
            "Symptoms/findings suggest this should be evaluated by a dentist soon, "
            "but there are no red-flag emergency signs."
        )

    education_hits = _contains_any(text, EDUCATION_KEYWORDS)
    if education_hits:
        return TriageResult(
            "EDUCATION", education_hits,
            "This looks like a general/preventive question that can be answered with guidance."
        )

    # Not enough signal either way
    if len(text.strip()) < 15:
        return TriageResult(
            "ASK_QUESTION", [],
            "Not enough information yet to safely triage; need more detail from the patient."
        )

    return TriageResult(
        "EDUCATION", [],
        "No red-flag or clear clinical signals detected; general guidance is appropriate, "
        "with an offer to book if symptoms persist."
    )
