"""
A tiny, dependency-free graph engine that mirrors the shape of
LangGraph's `StateGraph` (add_node / add_edge / add_conditional_edges /
compile().invoke(state)).

Why not just import `langgraph`? So this project runs with nothing
beyond Flask installed. If you have the real `langgraph` package
available, swap this file's `StateGraph`/`END` for
`from langgraph.graph import StateGraph, END` -- orchestrator/build.py
is written against this same interface, so nothing else needs to
change.
"""
from typing import Callable, Dict, Any

END = "__END__"


class StateGraph:
    def __init__(self, state_schema=dict):
        self.state_schema = state_schema
        self.nodes: Dict[str, Callable[[dict], dict]] = {}
        self.edges: Dict[str, str] = {}
        self.conditional_edges: Dict[str, tuple] = {}
        self.entry_point = None

    def add_node(self, name: str, fn: Callable[[dict], dict]):
        self.nodes[name] = fn

    def set_entry_point(self, name: str):
        self.entry_point = name

    def add_edge(self, start: str, end: str):
        self.edges[start] = end

    def add_conditional_edges(self, start: str, condition_fn: Callable[[dict], str],
                               mapping: Dict[str, str]):
        self.conditional_edges[start] = (condition_fn, mapping)

    def compile(self):
        return _CompiledGraph(self)


class _CompiledGraph:
    def __init__(self, graph: StateGraph):
        self.graph = graph

    def invoke(self, state: dict, trace: list = None) -> dict:
        g = self.graph
        current = g.entry_point
        if current is None:
            raise RuntimeError("Graph has no entry point set")

        visited_guard = 0
        while current != END:
            visited_guard += 1
            if visited_guard > 50:
                raise RuntimeError("Graph execution exceeded max steps (possible cycle)")

            node_fn = g.nodes.get(current)
            if node_fn is None:
                raise RuntimeError(f"Unknown node '{current}'")

            update = node_fn(state) or {}
            state.update(update)
            if trace is not None:
                trace.append(current)

            if current in g.conditional_edges:
                condition_fn, mapping = g.conditional_edges[current]
                branch_key = condition_fn(state)
                current = mapping.get(branch_key, END)
            elif current in g.edges:
                current = g.edges[current]
            else:
                current = END

        return state
