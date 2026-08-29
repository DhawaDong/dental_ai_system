"""
Builds and compiles the orchestrator graph:

    dental_ai -> safety_triage -> [education | ask_question | appointment] -> END

Call `run_orchestrator(input_type, patient_text, image_path)` from a
Flask route to execute one full turn.
"""
from orchestrator.graph import StateGraph, END
from orchestrator.nodes import (
    node_dental_ai,
    node_safety_triage,
    route_after_triage,
    node_education,
    node_ask_question,
    node_appointment,
)


def _build_graph():
    graph = StateGraph()

    graph.add_node("dental_ai", node_dental_ai)
    graph.add_node("safety_triage", node_safety_triage)
    graph.add_node("education", node_education)
    graph.add_node("ask_question", node_ask_question)
    graph.add_node("appointment", node_appointment)

    graph.set_entry_point("dental_ai")
    graph.add_edge("dental_ai", "safety_triage")
    graph.add_conditional_edges(
        "safety_triage",
        route_after_triage,
        {
            "education": "education",
            "ask": "ask_question",
            "appointment": "appointment",
        },
    )
    graph.add_edge("education", END)
    graph.add_edge("ask_question", END)
    graph.add_edge("appointment", END)

    return graph.compile()


_compiled_graph = _build_graph()


def run_orchestrator(input_type: str, patient_text: str = "", image_path: str = None) -> dict:
    state = {
        "input_type": input_type,
        "patient_text": patient_text or "",
        "image_path": image_path,
    }
    trace = []
    result = _compiled_graph.invoke(state, trace=trace)
    result["graph_trace"] = trace
    return result
