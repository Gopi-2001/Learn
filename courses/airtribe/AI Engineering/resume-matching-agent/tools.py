"""tools.py - all tools of the agent that are not in fs_tools.py or rag_search.py.
 1. file system tools on the resumes folder: list_resumes, read_resume
 2. new tools: extract_requirements, compare_candidates, generate_interview_questions"""
import os

from config import RESUME_FOLDER, ask_llm, ask_json, as_list, to_number
from fs_tools import list_files, read_file, SUPPORTED


# ---------------- file system tools (Milestone 1) ----------------
def find_resume_files():
    """Returns {candidate_id: file name}. The id is the file name without extension."""
    files = {}
    for file in list_files(RESUME_FOLDER):
        name = file.get("name", "")
        if os.path.splitext(name)[1].lower() in SUPPORTED:
            files[os.path.splitext(name)[0]] = name
    return files


def list_resumes():
    """Tool: ids of all resumes, for example ['R001', 'R002']."""
    return sorted(find_resume_files().keys())


def read_resume(candidate_id):
    """Tool: the full text of one resume."""
    name = find_resume_files().get(candidate_id)
    if name is None:
        return "Resume not found: " + candidate_id
    result = read_file(os.path.join(RESUME_FOLDER, name))
    if result["status"] == "error":
        return "Could not read resume: " + result["message"]
    return result["content"]


def get_name(resume_text, default="Unknown"):
    """The candidate name = the first line, for example 'Name: John Smith'."""
    for line in resume_text.split("\n"):
        line = line.replace("Name:", "").strip("# ").strip()
        if line:
            return line
    return default


# ---------------- new tools ----------------
def extract_requirements(jd):
    """Tool: read a job description (or a recruiter request) and split it into must-have and nice-to-have."""
    prompt = (
        "Read the job description or recruiter request below.\n"
        "Return ONLY a JSON object in exactly this shape:\n"
        '{"job_title": "...", "must_have": ["skill"], "nice_to_have": ["skill"], "min_years": 0}\n'
        "Rules:\n"
        "- must_have = skills that are required (words like must, required, need, with)\n"
        "- nice_to_have = skills that are a bonus (words like nice to have, plus, preferred, bonus)\n"
        "- min_years = minimum years of experience as a number, 0 if not mentioned\n\n"
        "Text:\n" + jd
    )
    req = ask_json(prompt, {})
    return {                                              # make sure all keys exist
        "job_title": str(req.get("job_title", "Candidate")),
        "must_have": as_list(req.get("must_have")),
        "nice_to_have": as_list(req.get("nice_to_have")),
        "min_years": to_number(req.get("min_years", 0)),
    }


def compare_candidates(candidate_ids, requirements=""):
    """Tool: head-to-head comparison (a table + the best fit)."""
    resumes = ""
    for cid in candidate_ids:
        resumes += "\n--- Candidate " + cid + " ---\n" + read_resume(cid)
    prompt = (
        "You are a recruiter. Compare these candidates side by side.\n"
        "Job requirements: " + requirements + "\n"
        "Resumes:" + resumes + "\n\n"
        "Write: 1) a markdown table with one column per candidate and rows for experience, "
        "matching skills and missing skills; 2) two sentences saying who is the best fit and why."
    )
    return ask_llm(prompt)


def generate_interview_questions(candidate_id, requirements=""):
    """Tool: 5 screening questions for one candidate."""
    prompt = (
        "You are a recruiter. Write 5 short screening interview questions for this candidate.\n"
        "3 questions test the skills they have. 2 questions are about the gaps "
        "(skills in the job requirements that are missing in the resume).\n"
        "Job requirements: " + requirements + "\n"
        "Resume:\n" + read_resume(candidate_id)
    )
    return ask_llm(prompt)
