"""
PALL-Text -- the text-based Dental AI agent.

Produces a patient-facing response to a text/voice message. If Groq
is configured (see agents/llm_client.py) it is used for the actual
reasoning; otherwise a deterministic rule-based responder keeps the
system fully functional offline/without API keys.

IMPORTANT: this agent gives general guidance only. It never claims to
diagnose -- final triage routing is decided by agents/safety_triage.py,
not by whatever the model says.
"""
from . import llm_client

SYSTEM_PROMPT = """You are PALL-Text, a dental assistant AI embedded in a clinic's \
triage app. You talk directly to patients before they see a dentist.

Rules:
- Be warm, brief (3-6 sentences), and clear. No medical jargon without explaining it.
- You may explain likely general causes of common symptoms and give safe self-care tips \
(e.g. warm salt-water rinse, avoiding very hot/cold food, OTC pain relief per label).
- You must NEVER give a definitive diagnosis, never prescribe or name specific \
prescription drugs or dosages, and never tell a patient an emergency situation is fine \
to ignore.
- If symptoms sound severe (uncontrolled bleeding, facial swelling, trauma, difficulty \
breathing/swallowing, high fever with swelling), clearly say this needs urgent in-person \
care right away.
- If the message is vague, ask one specific clarifying question (location of pain, \
duration, triggers, swelling, fever).
- End by naturally indicating whether this seems like something to just monitor, \
something worth booking a dentist visit for, or something urgent -- the app will handle \
the actual booking.
"""


def _rule_based_response(patient_text: str) -> str:
    """Deterministic fallback used when no LLM is configured."""
    text = patient_text.lower()

    if any(k in text for k in ["bleeding", "swelling", "swollen", "knocked out",
                                "accident", "trauma", "fever", "breathing", "swallow"]):
        return (
            "That combination of symptoms can indicate a dental emergency. Please don't "
            "wait it out -- apply gentle pressure with clean gauze if there's bleeding, "
            "avoid lying flat if your face is swollen, and let's get you seen urgently. "
            "I'm flagging this for an emergency appointment slot now."
        )

    if any(k in text for k in ["toothache", "tooth pain", "throbbing", "sensitive",
                                "cavity", "chipped", "cracked", "loose tooth",
                                "wisdom tooth", "filling", "crown", "gum"]):
        return (
            "Thanks for the detail. That sounds like it needs a dentist's eyes on it -- "
            "in the meantime, rinsing with warm salt water and avoiding very hot, cold, or "
            "sugary food/drink on that side can help keep it comfortable. It's not "
            "necessarily an emergency, but I'd recommend booking a visit soon rather than "
            "waiting for it to worsen."
        )

    if any(k in text for k in ["brush", "floss", "whiten", "prevent", "diet",
                                "retainer", "braces", "mouthwash", "teething", "normal"]):
        return (
            "Good question! For most people, brushing twice daily with fluoride "
            "toothpaste, flossing once a day, and limiting sugary snacks between meals "
            "goes a long way. If anything feels painful or looks unusual, that's a good "
            "reason to get it checked rather than guess -- otherwise, this is something "
            "you can manage day to day."
        )

    if len(patient_text.strip()) < 15:
        return (
            "I'd like to understand a bit more before advising you. Could you tell me: "
            "where exactly is the discomfort, how long has it been going on, and is there "
            "any swelling, bleeding, or fever?"
        )

    return (
        "Thanks for sharing that. Based on what you've described, it doesn't sound like "
        "an emergency, but a dentist should still take a look to be sure nothing is "
        "developing underneath. I'd suggest booking a routine visit, and let me know if "
        "anything changes or gets worse in the meantime."
    )


def respond(patient_text: str, app=None) -> str:
    """Returns the patient-facing text response from the Dental AI."""
    try:
        if llm_client.available():
            return llm_client.ask_text(SYSTEM_PROMPT, patient_text)
    except Exception:
        # Any API/runtime issue -> fail safe to the deterministic responder
        pass
    return _rule_based_response(patient_text)
