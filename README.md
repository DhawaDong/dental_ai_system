# PALL Dental AI — Agentic Appointment System

A Flask implementation of the dental-triage architecture:

```
Patient (voice / text / x-ray)
  -> Speech-to-Text (browser) / PALL-VLM
  -> LangGraph-style Orchestrator
  -> Dental AI (PALL-Text / PALL-VLM)
  -> Safety / Triage
  -> Education | Ask questions | Appointment Agent
  -> Nearest suitable slot -> Patient confirms -> Appointment
```

## Quick start

```bash
cd dental_ai_system
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python app.py
```

Visit **http://localhost:5000**. The SQLite database (`instance/dental_ai.db`)
is created automatically on first run, pre-seeded with 3 demo dentists and a
week of open slots.

Optional: copy `.env.example` to `.env` and set `GROQ_API_KEY` (get a free
key at https://console.groq.com/keys) — either `export $(cat .env | xargs)`
or use `python-dotenv` — to have PALL-Text / PALL-VLM reason with Groq
instead of the built-in rule-based fallback. Nothing else changes — the
app works fully without it.

## Pages

| Route | Purpose |
|---|---|
| `/` | Landing page, explains the pipeline |
| `/chat` | Text + voice (Web Speech API) conversation with PALL-Text |
| `/xray` | Upload a radiograph, analyzed by PALL-VLM |
| `/appointment` | Pick a suggested slot and confirm patient details |
| `/appointment/confirmation/<id>` | Booking confirmation |
| `/about` | Architecture diagram + component notes |

Every page shares the same `base.html` header/footer.

## Where each diagram component lives

| Diagram box | File |
|---|---|
| Speech-to-Text | `static/js/chat.js` (Web Speech API) + `agents/speech_to_text.py` (server-side seam) |
| PALL-Text | `agents/pall_text.py` |
| PALL-VLM | `agents/pall_vlm.py` |
| LangGraph Orchestrator | `orchestrator/graph.py` (engine), `orchestrator/nodes.py` (nodes), `orchestrator/build.py` (wiring) |
| Safety / Triage | `agents/safety_triage.py` |
| Appointment Agent | `agents/appointment_agent.py` |
| Patient/Dentist slots, Clinic DB | `db.py` (SQLite, stdlib `sqlite3`) |

### Why a custom graph engine instead of importing `langgraph`?

So the project runs with **zero extra dependencies** beyond Flask.
`orchestrator/graph.py` implements the same `StateGraph` /
`add_node` / `add_conditional_edges` / `compile().invoke()` shape as
the real `langgraph` package. If you `pip install langgraph`, you can
swap the import at the top of `orchestrator/build.py`:

```python
# from orchestrator.graph import StateGraph, END   # built-in engine
from langgraph.graph import StateGraph, END          # real langgraph
```

No other file needs to change.

### Why isn't triage left entirely to the LLM?

`agents/safety_triage.py` is a deliberate, auditable rule engine. The
language model (PALL-Text/VLM) contributes the free-text explanation,
but the actual **routing decision** (emergency vs. routine vs.
education) is rule-based so behaviour is predictable, testable, and
doesn't depend on a model call succeeding. This mirrors good practice
for safety-critical agentic systems — separate the "reasoning/response
generation" layer from the "decision/routing" layer.

## Project layout

```
dental_ai_system/
├── app.py                 # Flask app factory
├── config.py
├── db.py                  # SQLite schema + demo data
├── agents/
│   ├── llm_client.py       # shared Groq wrapper (optional)
│   ├── speech_to_text.py
│   ├── pall_text.py
│   ├── pall_vlm.py
│   ├── safety_triage.py
│   └── appointment_agent.py
├── orchestrator/
│   ├── graph.py            # mini LangGraph-shaped engine
│   ├── nodes.py
│   └── build.py            # graph assembly + run_orchestrator()
├── routes/
│   ├── main.py, chat.py, xray.py, appointment.py
├── templates/
│   ├── base.html            # shared header/footer
│   ├── index.html, about.html, chat.html, xray.html,
│   │   appointment.html, confirmation.html
└── static/
    ├── css/style.css
    └── js/chat.js, xray.js, appointment.js
```

## Models used (Groq)

| Purpose | Model | Env var to override |
|---|---|---|
| Text triage/chat (PALL-Text) | `openai/gpt-oss-120b` | `GROQ_TEXT_MODEL` |
| X-ray vision (PALL-VLM) | `qwen/qwen3.6-27b` (preview) | `GROQ_VISION_MODEL` |

Groq's free-tier catalog changes fairly often. If a model gets
deprecated, set the corresponding env var — no code changes needed.
Check https://console.groq.com/docs/models for current names.

## Notes / production hardening you'd want next

- Swap SQLite for Postgres/MySQL once you have concurrent load.
- Add authentication for patients/dentists and an admin dashboard for
  clinic staff to manage slots.
- Add real server-side ASR if you need audio uploads instead of
  browser-transcribed text.
- Add HIPAA/PII-appropriate storage, encryption at rest, and audit
  logging around `chat_message` and `appointment`.
- Add automated tests for `safety_triage.classify()` — it's the
  highest-stakes function in the app.
