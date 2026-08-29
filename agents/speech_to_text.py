"""
Speech-to-Text pre-processing node.

In the browser, audio is actually captured and transcribed client-side
using the Web Speech API (see static/js/chat.js) -- this keeps the
demo dependency-free. This module is the server-side seam where a
production system would plug in a real ASR engine (e.g. Whisper,
Google Speech-to-Text, Azure Speech) if raw audio bytes were posted
instead of a transcript.
"""


def transcribe(audio_transcript_from_client: str) -> str:
    """
    Accepts a transcript already produced by client-side speech
    recognition (or, in a fuller build, raw audio bytes) and returns
    normalized text ready for the Dental AI agent.
    """
    text = (audio_transcript_from_client or "").strip()
    return text
