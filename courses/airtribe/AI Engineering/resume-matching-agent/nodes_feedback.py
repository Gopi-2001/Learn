"""nodes_feedback.py - the feedback loop (later messages): understand what the user wants,
change the requirements (refine), or answer a question (compare, explain, interview, chat)."""
import json
import re

from config import ask_llm, ask_json, as_list, to_number
from tools import compare_candidates, generate_interview_questions


def find_candidates(text, shortlist):
    """Which candidates does the user talk about? 'top 3', a name, or an id like R012."""
    text = text.lower()
    match = re.search(r"top\s*(\d+)", text)
    if match:
        return [c["id"] for c in shortlist[:int(match.group(1))]]

    found = []
    named_first_names = []
    for c in shortlist:                                   # pass 1: full name or id (shortlist is ranked)
        if c["id"].lower() in text or c["name"].lower() in text:
            found.append(c["id"])
            named_first_names.append(c["name"].lower().split()[0])
    for c in shortlist:                                   # pass 2: only a first name, best match only
        first_name = c["name"].lower().split()[0]
        if c["id"] not in found and first_name in text and first_name not in named_first_names:
            found.append(c["id"])
            named_first_names.append(first_name)
    return found


def understand_feedback(state):
    """Ask the LLM for ONE word: refine / compare / explain / interview / chat."""
    text = state["user_input"].strip()
    prompt = (
        "A recruiter is talking to a resume matching assistant. Classify the message into ONE word:\n"
        "refine = wants to change the job requirements (add / remove skills, change years of experience)\n"
        "compare = wants candidates compared side by side\n"
        "explain = asks why a candidate ranked higher / lower, or asks about the ranking or scores\n"
        "interview = wants interview or screening questions\n"
        "chat = anything else\n"
        "Reply with only the one word.\n\nMessage: " + text
    )
    reply = ask_llm(prompt).strip().lower()
    intent = "chat"
    for word in ["refine", "compare", "explain", "interview"]:
        if word in reply:
            intent = word
            break
    return {
        "user_input": text,
        "messages": state["messages"] + [{"role": "user", "content": text}],
        "intent": intent,
        "thoughts": ["Understood your message as: " + intent],
    }


def route_feedback(state):
    """The conditional edge: the intent is the name of the next step."""
    return state["intent"]


def update_requirements(state):
    """Refine: change the requirements. The graph then goes back to the search."""
    old = state["requirements"]
    prompt = (
        "Current job requirements (JSON): " + json.dumps(old) + "\n"
        "The recruiter now says: " + state["user_input"] + "\n"
        "Return ONLY the UPDATED requirements as a JSON object with the same keys "
        "(job_title, must_have, nice_to_have, min_years). Change only what the recruiter asked for."
    )
    new = ask_json(prompt, old)
    new = {
        "job_title": str(new.get("job_title", old["job_title"])),
        "must_have": as_list(new.get("must_have")),
        "nice_to_have": as_list(new.get("nice_to_have")),
        "min_years": to_number(new.get("min_years", old["min_years"])),
    }
    note = ("Updated requirements: must-have=" + str(new["must_have"]) + ", nice-to-have=" +
            str(new["nice_to_have"]) + ", min years=" + str(new["min_years"]) + " -> searching again")
    return {"requirements": new, "thoughts": state["thoughts"] + [note]}


def compare_node(state):
    ids = find_candidates(state["user_input"], state["shortlist"])
    if len(ids) < 2:                                      # not enough names found: use the top 3
        ids = [c["id"] for c in state["shortlist"][:3]]
    answer = compare_candidates(ids, json.dumps(state["requirements"]))
    note = "Used the compare_candidates tool for: " + ", ".join(ids)
    return {"answer": answer, "thoughts": state["thoughts"] + [note]}


def explain_node(state):
    """Answer 'why did X rank higher than Y' using the saved scores and skills."""
    ids = find_candidates(state["user_input"], state["shortlist"]) or [c["id"] for c in state["shortlist"][:3]]
    facts = ""
    for position, c in enumerate(state["shortlist"], start=1):
        if c["id"] in ids:
            facts += ("Rank " + str(position) + ": " + c["name"] + " (" + c["id"] + "), score " + str(c["score"]) +
                      ", years " + str(c["years"]) + ", matched " + str(c["matched"]) + ", missing " + str(c["missing"]) +
                      ", strengths " + str(c["strengths"]) + ", gaps " + str(c["gaps"]) + "\n")
    prompt = (
        "Job requirements: " + json.dumps(state["requirements"]) + "\n"
        "Facts about the candidates:\n" + facts + "\n"
        "Answer the recruiter's question using ONLY these facts. Be short and clear.\n"
        "Question: " + state["user_input"]
    )
    note = "Looked at the saved scores and skills of: " + ", ".join(ids)
    return {"answer": ask_llm(prompt), "thoughts": state["thoughts"] + [note]}


def interview_node(state):
    ids = find_candidates(state["user_input"], state["shortlist"]) or [state["shortlist"][0]["id"]]
    answer = ""
    for cid in ids[:2]:                                   # max 2 candidates, to keep it fast
        questions = generate_interview_questions(cid, json.dumps(state["requirements"]))
        answer += "### Interview questions for " + cid + "\n" + questions + "\n\n"
    note = "Used the generate_interview_questions tool for: " + ", ".join(ids[:2])
    return {"answer": answer, "thoughts": state["thoughts"] + [note]}


def chat_node(state):
    history = ""
    for m in state["messages"][-6:]:                      # the last 6 messages
        history += m["role"] + ": " + m["content"][:500] + "\n"
    prompt = (
        "You are a helpful recruiting assistant. Use the latest match report and the chat history.\n"
        "Latest report:\n" + state["report"] + "\n\nChat history:\n" + history + "\n"
        "Answer the last user message. If it asks for something you cannot do, say so."
    )
    return {"answer": ask_llm(prompt), "thoughts": state["thoughts"] + ["Answered from the report and chat history"]}
