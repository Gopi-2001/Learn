"""nodes_pipeline.py - the main pipeline (first message): the nodes, the scoring rounds and the report text.
Every node takes the state and returns only the keys it changed."""
import json

from config import SCREEN_SIZE, FINAL_SIZE, REPORT_FOLDER, ask_llm, ask_json, as_list, to_number
from fs_tools import write_file
from rag_search import search_resumes
from tools import extract_requirements, list_resumes, read_resume, get_name


# ---------------- scoring: Round 2 and Round 3 ----------------
def decide(score):
    """Simple rule for the final round."""
    if score >= 8:
        return "HIRE"
    if score >= 5:
        return "BORDERLINE"
    return "NO-HIRE"


def analyse_resume(candidate_id, req):
    """Round 2: read the full resume and score it from 0 to 10."""
    text = read_resume(candidate_id)
    prompt = (
        "You are a recruiter. Compare the resume with the job requirements.\n"
        "Job requirements: " + json.dumps(req) + "\n"
        "Resume:\n" + text + "\n\n"
        "Return ONLY a JSON object in exactly this shape:\n"
        '{"score": 0, "years_experience": 0, "matched_skills": [], "missing_skills": [], '
        '"strengths": [], "gaps": []}\n'
        "Scoring rules (score is from 0 to 10):\n"
        "- Start at 10.\n"
        "- Subtract 2 for every must_have skill that is missing in the resume.\n"
        "- Subtract 2 if years_experience is lower than min_years.\n"
        "- Add 0.5 for every nice_to_have skill the resume has (maximum score is 10)."
    )
    data = ask_json(prompt, {})
    return {
        "id": candidate_id,
        "name": get_name(text, candidate_id),
        "score": to_number(data.get("score", 0)),
        "years": to_number(data.get("years_experience", 0)),
        "matched": as_list(data.get("matched_skills")),
        "missing": as_list(data.get("missing_skills")),
        "strengths": as_list(data.get("strengths")),
        "gaps": as_list(data.get("gaps")),
        "decision": "", "reason": "", "improvement": "",
    }


def final_recommendation(candidate, req):
    """Round 3: HIRE / BORDERLINE / NO-HIRE by a simple rule. The LLM only writes the reason."""
    candidate["decision"] = decide(candidate["score"])
    prompt = (
        "A candidate got " + str(candidate["score"]) + "/10 for this job: " + json.dumps(req) + "\n"
        "Matched skills: " + str(candidate["matched"]) + "\nMissing skills: " + str(candidate["missing"]) + "\n"
        "Decision: " + candidate["decision"] + "\n"
        'Return ONLY a JSON object: {"reason": "2 sentences explaining the decision", '
        '"improvement": "1 sentence: what the candidate should learn to become a hire (empty if HIRE)"}'
    )
    data = ask_json(prompt, {})
    candidate["reason"] = str(data.get("reason", ""))
    candidate["improvement"] = str(data.get("improvement", ""))
    return candidate


# ---------------- report ----------------
def ranking_changes(old_ids, shortlist):
    """Compare the old and the new ranking and list what moved."""
    lines = []
    new_ids = [c["id"] for c in shortlist]
    for position, c in enumerate(shortlist[:5], start=1):
        label = c["name"] + " (" + c["id"] + ")"
        if c["id"] not in old_ids:
            lines.append("- " + label + " is NEW in the list at #" + str(position))
        elif old_ids.index(c["id"]) + 1 != position:
            lines.append("- " + label + " moved from #" + str(old_ids.index(c["id"]) + 1) + " to #" + str(position))
    for position, cid in enumerate(old_ids[:5], start=1):
        if cid not in new_ids:
            lines.append("- " + cid + " dropped out of the list (was #" + str(position) + ")")
    return "\n".join(lines) or "- The top 5 did not change."


def build_report(req, shortlist, old_ids):
    text = "## Match report: " + req["job_title"] + "\n"
    text += "- Must-have: " + (", ".join(req["must_have"]) or "none") + "\n"
    text += "- Nice-to-have: " + (", ".join(req["nice_to_have"]) or "none") + "\n"
    text += "- Minimum years: " + str(int(req["min_years"])) + "\n\n"

    text += "### Ranking (top " + str(len(shortlist)) + ")\n"
    text += "| Rank | Candidate | ID | Score | Years | Missing must-haves |\n|---|---|---|---|---|---|\n"
    for position, c in enumerate(shortlist, start=1):
        text += ("| " + str(position) + " | " + c["name"] + " | " + c["id"] + " | " + str(c["score"]) + " | " +
                 str(c["years"]) + " | " + (", ".join(c["missing"]) or "-") + " |\n")

    text += "\n### Final recommendations (top " + str(FINAL_SIZE) + ")\n"
    for position, c in enumerate(shortlist[:FINAL_SIZE], start=1):
        text += "\n**" + str(position) + ". " + c["name"] + " (" + c["id"] + ") - " + str(c["score"]) + "/10 - " + c["decision"] + "**\n"
        text += "- Strengths: " + ("; ".join(c["strengths"]) or "-") + "\n"
        text += "- Gaps: " + ("; ".join(c["gaps"]) or "-") + "\n"
        text += "- Why: " + c["reason"] + "\n"
        if c["decision"] == "BORDERLINE":
            text += "- How to improve: " + c["improvement"] + "\n"

    if old_ids:                                           # this is a re-ranking: explain what changed
        changes = ranking_changes(old_ids, shortlist)
        why = ask_llm("The recruiter changed the job requirements. New requirements: " + json.dumps(req) +
                      "\nRanking changes:\n" + changes + "\nExplain in 3 short sentences why the ranking changed.")
        text += "\n### What changed after your update\n" + changes + "\n\n" + why + "\n"
    return text


# ---------------- nodes ----------------
HELP_TEXT = (
    "\n---\nWhat next? You can: refine ('also require AWS', 'make Docker a must-have'), "
    "compare ('compare the top 3'), ask why ('why did John rank higher than Jane?'), "
    "or ask for interview questions ('interview questions for the top candidate')."
)


def parse_jd(state):
    """Step 1: save the job description and start the chat history."""
    text = state["user_input"].strip()
    return {
        "jd_text": text,
        "messages": state["messages"] + [{"role": "user", "content": text}],
        "old_ranking": [],
        "thoughts": ["Step 1 - Parse JD: saved the request (" + str(len(text)) + " characters)"],
    }


def extract_requirements_node(state):
    """Step 2: must-have vs nice-to-have (tool: extract_requirements)."""
    req = extract_requirements(state["jd_text"])
    note = ("Step 2 - Extract requirements: must-have=" + str(req["must_have"]) +
            ", nice-to-have=" + str(req["nice_to_have"]) + ", min years=" + str(req["min_years"]))
    return {"requirements": req, "thoughts": state["thoughts"] + [note]}


def search_resumes_node(state):
    """Step 3, Round 1: RAG search, keep the top 10 (tool: search_resumes)."""
    req = state["requirements"]
    query = req["job_title"] + " with skills " + ", ".join(req["must_have"] + req["nice_to_have"])
    if req["min_years"] > 0:
        query += ", " + str(int(req["min_years"])) + "+ years of experience"
    ids = search_resumes(query, k=SCREEN_SIZE)
    note = ("Round 1 (screen) - search '" + query + "': kept " + str(len(ids)) +
            " of " + str(len(list_resumes())) + " resumes")
    return {"screened_ids": ids, "thoughts": state["thoughts"] + [note]}


def rank_candidates(state):
    """Step 4, Round 2: score each of the 10 resumes and sort."""
    old_ids = [c["id"] for c in state["shortlist"]]       # remember the old ranking
    results = [analyse_resume(cid, state["requirements"]) for cid in state["screened_ids"]]
    results.sort(key=lambda c: c["score"], reverse=True)  # best score first

    note = "Round 2 (deep analysis) - no resumes found"
    if results:
        note = ("Round 2 (deep analysis) - scored " + str(len(results)) + " resumes. Best: " +
                results[0]["name"] + " (" + str(results[0]["score"]) + "/10)")
    return {"shortlist": results, "old_ranking": old_ids, "thoughts": state["thoughts"] + [note]}


def generate_report(state):
    """Step 5, Round 3: hire / no-hire for the top 3, build the report, save it with write_file."""
    req = state["requirements"]
    shortlist = state["shortlist"]
    for c in shortlist[:FINAL_SIZE]:
        final_recommendation(c, req)

    text = build_report(req, shortlist, state["old_ranking"])
    write_file(REPORT_FOLDER + "/latest_report.md", text)  # file system tool

    note = ("Round 3 (final) - top " + str(FINAL_SIZE) + ": " +
            ", ".join([c["name"] + "=" + c["decision"] for c in shortlist[:FINAL_SIZE]]) +
            ". Report saved to reports/latest_report.md")
    return {"shortlist": shortlist, "report": text, "answer": text, "thoughts": state["thoughts"] + [note]}


def ask_feedback(state):
    """Step 6: add the help text and save the answer in the history. Then the turn ends."""
    answer = state["answer"] + HELP_TEXT
    return {"answer": answer, "messages": state["messages"] + [{"role": "assistant", "content": answer}]}
