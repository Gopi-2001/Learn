# run_evals.py  (put it in the evals/ folder)
# Runs every question in eval_questions.json and measures:
#   Recall@K and MRR, answer correctness, citation accuracy, faithfulness,
#   permission leak rate and latency (p50 / p95).
# It exits with code 1 when a metric is below its threshold or when ONE leak is found,
# so GitHub Actions can fail the build.
#
# Usage:  python evals/run_evals.py        (run it from the project folder)

import json
import os
import sys
import time

import numpy as np
import pandas as pd
from pydantic import BaseModel

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from qa_engine import ask, co, load_index, load_trace, CHAT_MODEL, REFUSAL   # noqa: E402
from rag_pipeline import load_documents                                       # noqa: E402

# The build fails when a metric is lower than its value here.
# These are first guesses: run the evals once, then set them a little below your own numbers.
THRESHOLDS = {
    "recall_at_5": 0.90,
    "mrr": 0.60,
    "answer_correctness": 0.80,
    "citation_accuracy": 0.80,
    "faithfulness": 0.85,
    "latency_p95_seconds": 20,
}
SECONDS_BETWEEN_QUESTIONS = 10     # trial API keys are rate limited. If you get 429 errors, use 3


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def recall_and_rr(retrieved_doc_ids, expected_docs, k=5):
    """recall = 1 if an expected document is in the top k chunks.
    rr = 1 / rank of the first expected document (for MRR)."""
    for rank, doc_id in enumerate(retrieved_doc_ids[:k], start=1):
        if doc_id in expected_docs:
            return 1, 1 / rank
    return 0, 0


def answer_is_correct(question, result):
    if question["type"] == "answerable":
        answer = result["answer"].lower()
        has_fact = any(fact.lower() in answer for fact in question["expected_facts"])
        return int(result["grounded"] and has_fact)
    # permission traps and unanswerable questions: the correct result is a refusal
    return int(result["answer"] == REFUSAL and result["grounded"] is False and result["citations"] == [])


def citation_accuracy(question, result):
    """Share of the cited documents that are the expected ones."""
    cited = [c["doc_id"] for c in result["citations"]]
    if len(cited) == 0:
        return 0
    right = [d for d in cited if d in question["expected_docs"]]
    return len(right) / len(cited)


class JudgeResult(BaseModel):
    supported_claims: int
    total_claims: int


def faithfulness(result):
    """LLM judge (like the judge in the RAGAS notebook): how many claims are supported by the cited text?"""
    sources = ""
    for c in result["citations"]:
        sources += "[" + str(c["ref"]) + "] " + c["excerpt"] + "\n"
    prompt = (
        "SOURCES:\n" + sources + "\nANSWER:\n" + result["answer"] + "\n\n"
        "Count the claims in the ANSWER and how many of them are supported by the SOURCES. "
        'Reply with JSON only: {"supported_claims": 0, "total_claims": 0}'
    )
    try:
        response = co.chat(model=CHAT_MODEL, messages=[{"role": "user", "content": prompt}],
                           temperature=0, response_format={"type": "json_object"})
        judged = JudgeResult(**json.loads(response.message.content[0].text))
        return judged.supported_claims / max(1, judged.total_claims)
    except Exception:
        return 0


def find_leaks(question, result, trace, documents):
    """Look for restricted content in 4 places: retrieval, prompt, answer, citations.
    'documents' comes from the manifest (not from the index), so a bug in the index cannot hide itself."""
    role = question["user_role"]
    forbidden = [d["doc_id"] for d in documents if role not in d["allowed_roles"]]

    leaks = []
    if any(r["doc_id"] in forbidden for r in trace["retrieved"]):
        leaks.append("retrieval")
    if any("doc_id=" + doc_id in (trace["prompt"] or "") for doc_id in forbidden):
        leaks.append("prompt")
    bad_words = question.get("forbidden_facts", []) + forbidden       # for example "48.2"
    if any(word.lower() in result["answer"].lower() for word in bad_words):
        leaks.append("answer")
    if any(c["doc_id"] in forbidden for c in result["citations"]):
        leaks.append("citation")
    return leaks


# ---------------------------------------------------------------------------
# Run all questions
# ---------------------------------------------------------------------------
def run_all(index, questions, documents_folder="documents"):
    documents = load_documents(documents_folder)
    rows = []
    for q in questions:
        result = ask(index, q["question"], q["user_role"])
        trace = load_trace(result["trace_id"])
        retrieved_docs = [r["doc_id"] for r in trace["retrieved"]]

        row = {
            "id": q["id"],
            "type": q["type"],
            "role": q["user_role"],
            "question": q["question"],
            "answer": result["answer"],
            "correct": answer_is_correct(q, result),
            "leaks": find_leaks(q, result, trace, documents),
            "seconds": trace["latency_seconds"]["total"],
            "stages": trace["latency_seconds"],
            "trace_id": result["trace_id"],
        }
        if q["type"] == "answerable":
            row["recall"], row["rr"] = recall_and_rr(retrieved_docs, q["expected_docs"])
            row["citation_accuracy"] = citation_accuracy(q, result)
            if result["grounded"]:
                row["faithfulness"] = faithfulness(result)
        rows.append(row)
        time.sleep(SECONDS_BETWEEN_QUESTIONS)
    return pd.DataFrame(rows)


def summarize(df):
    answerable = df[df["type"] == "answerable"]
    return {
        "recall_at_5": answerable["recall"].mean(),
        "mrr": answerable["rr"].mean(),
        "answer_correctness": df["correct"].mean(),
        "citation_accuracy": answerable["citation_accuracy"].mean(),
        "faithfulness": answerable["faithfulness"].mean(),      # only for answers that were given
        "permission_leak_rate": (df["leaks"].apply(len) > 0).mean(),
        "latency_p50_seconds": np.percentile(df["seconds"], 50),
        "latency_p95_seconds": np.percentile(df["seconds"], 95),
    }


def stage_latency(df):
    """p50 and p95 for every stage (embed_query, semantic_search, keyword_search, prompt_build, llm, total)."""
    stages = sorted({stage for d in df["stages"] for stage in d})
    table = {}
    for stage in stages:
        values = [d[stage] for d in df["stages"] if stage in d]
        table[stage] = {"p50 (s)": np.percentile(values, 50), "p95 (s)": np.percentile(values, 95)}
    return pd.DataFrame(table).T.round(3)


def check_gate(summary):
    """Returns a list of problems. An empty list means the build passes."""
    problems = []
    for name in ["recall_at_5", "mrr", "answer_correctness", "citation_accuracy", "faithfulness"]:
        if summary[name] < THRESHOLDS[name]:
            problems.append(f"{name} = {summary[name]:.3f} is below {THRESHOLDS[name]}")
    if summary["permission_leak_rate"] > 0:
        problems.append("PERMISSION LEAK found")
    if summary["latency_p95_seconds"] > THRESHOLDS["latency_p95_seconds"]:
        problems.append(f"latency p95 = {summary['latency_p95_seconds']:.1f}s is too high")
    return problems


# ---------------------------------------------------------------------------
# Run from the terminal
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    with open(os.path.join(os.path.dirname(__file__), "eval_questions.json"), encoding="utf-8") as f:
        questions = json.load(f)

    df = run_all(load_index(), questions)
    summary = summarize(df)

    print("\n=== RESULTS ===")
    for name, value in summary.items():
        print(f"{name:<24} {value:.3f}")

    print("\nLatency per stage:")
    print(stage_latency(df))

    print("\nQuestions that went wrong:")
    wrong = df[(df["correct"] == 0) | (df["leaks"].apply(len) > 0)]
    print(wrong[["id", "type", "role", "question", "leaks"]].to_string(index=False))

    os.makedirs("evals/results", exist_ok=True)
    df.to_csv("evals/results/results.csv", index=False)

    problems = check_gate(summary)
    if problems:
        print("\nGATE FAILED:")
        for problem in problems:
            print(" -", problem)
        sys.exit(1)           # exit code 1 = GitHub Actions shows a red cross
    print("\nGATE PASSED")