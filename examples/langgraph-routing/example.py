from typing import TypedDict

from langgraph.graph import END, START, StateGraph

class State(TypedDict, total=False):
    request: str
    event_id: str
    result: str

def choose(state: State) -> str:
    return "read_status" if state["request"] == "read" else "request_review"

def read_status(state: State) -> dict:
    return {"result": "pending_review" if state["event_id"] == "E-1" else "unavailable"}

def request_review(state: State) -> dict:
    return {"result": "human_review"}

def build():
    graph = StateGraph(State)
    graph.add_node("read_status", read_status)
    graph.add_node("request_review", request_review)
    graph.add_conditional_edges(START, choose, {
        "read_status": "read_status", "request_review": "request_review",
    })
    graph.add_edge("read_status", END)
    graph.add_edge("request_review", END)
    return graph.compile()

if __name__ == "__main__":
    graph = build()
    read = graph.invoke({"request": "read", "event_id": "E-1"})
    approval = graph.invoke({"request": "approve"})
    assert graph.invoke({"request": "read", "event_id": "E-9"})["result"] == "unavailable"
    print(read["result"], approval["result"])
