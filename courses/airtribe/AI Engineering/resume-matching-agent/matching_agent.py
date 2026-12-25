"""matching_agent.py - the agent state and the LangGraph graph (Part A). The work of each node is in the nodes_* files.

 First message  : START -> parse_jd -> extract_requirements -> search_resumes -> rank_candidates
                        -> generate_report -> ask_feedback -> END
 Later messages : START -> understand_feedback -> (refine | compare | explain | interview | chat)
                        -> ask_feedback -> END      ("refine" goes back to search_resumes)

Print the diagram:  python matching_agent.py
"""
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from nodes_feedback import (understand_feedback, route_feedback, update_requirements,
                            compare_node, explain_node, interview_node, chat_node)
from nodes_pipeline import (parse_jd, extract_requirements_node, search_resumes_node,
                            rank_candidates, generate_report, ask_feedback)


# ---------------- the agent state (everything the agent remembers) ----------------
class AgentState(TypedDict, total=False):
    messages: list      # conversation history: [{"role": "user", "content": "..."}, ...]
    user_input: str     # the newest message from the user
    intent: str         # what the user wants now: refine / compare / explain / interview / chat
    jd_text: str        # the job description or the first request
    requirements: dict  # job_title, must_have, nice_to_have, min_years
    screened_ids: list  # Round 1 result: top 10 ids from the RAG search
    shortlist: list     # Round 2 + 3 result: ranked candidates with score, strengths, gaps, decision
    old_ranking: list   # ids of the previous ranking (to explain what changed)
    report: str         # the latest match report
    answer: str         # the text shown to the user for this turn
    thoughts: list      # short notes about what the agent did (shown in the demo)


def new_state():
    """A fresh empty state for a new conversation."""
    return {
        "messages": [], "user_input": "", "intent": "", "jd_text": "",
        "requirements": {}, "screened_ids": [], "shortlist": [], "old_ranking": [],
        "report": "", "answer": "", "thoughts": [],
    }


# ---------------- the graph ----------------

def route_start(state):
    """First message -> full pipeline. Later messages -> feedback loop."""
    if state["shortlist"]:
        return "understand_feedback"
    return "parse_jd"


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("parse_jd", parse_jd)
    graph.add_node("extract_requirements", extract_requirements_node)
    graph.add_node("search_resumes", search_resumes_node)
    graph.add_node("rank_candidates", rank_candidates)
    graph.add_node("generate_report", generate_report)
    graph.add_node("ask_feedback", ask_feedback)
    graph.add_node("understand_feedback", understand_feedback)
    graph.add_node("update_requirements", update_requirements)
    graph.add_node("compare_node", compare_node)
    graph.add_node("explain_node", explain_node)
    graph.add_node("interview_node", interview_node)
    graph.add_node("chat_node", chat_node)

    graph.add_conditional_edges(START, route_start, ["parse_jd", "understand_feedback"])

    graph.add_edge("parse_jd", "extract_requirements")
    graph.add_edge("extract_requirements", "search_resumes")
    graph.add_edge("search_resumes", "rank_candidates")
    graph.add_edge("rank_candidates", "generate_report")
    graph.add_edge("generate_report", "ask_feedback")

    graph.add_conditional_edges("understand_feedback", route_feedback, {
        "refine": "update_requirements",
        "compare": "compare_node",
        "explain": "explain_node",
        "interview": "interview_node",
        "chat": "chat_node",
    })
    graph.add_edge("update_requirements", "search_resumes")   # run the search again
    for node in ["compare_node", "explain_node", "interview_node", "chat_node"]:
        graph.add_edge(node, "ask_feedback")

    graph.add_edge("ask_feedback", END)
    return graph.compile()


def run_turn(graph, state, user_text):
    """Send one user message to the agent. Returns the new state (keep it for the next message)."""
    state = dict(state)
    state["user_input"] = user_text
    return graph.invoke(state)


if __name__ == "__main__":
    app = build_graph()
    text = app.get_graph().draw_mermaid()
    with open("state_diagram.mmd", "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    print("Saved state_diagram.mmd (paste it into https://mermaid.live for a picture)")
    try:
        with open("state_diagram.png", "wb") as f:
            f.write(app.get_graph().draw_mermaid_png())
        print("Saved state_diagram.png")
    except Exception as error:
        print("Could not make the PNG automatically (needs internet):", error)
