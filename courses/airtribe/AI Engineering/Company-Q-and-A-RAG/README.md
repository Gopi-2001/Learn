# Production RAG Q&A over Company Documents

A question-answering system over company documents. Search combines keywords (BM25) and meaning (Cohere embeddings),
every answer cites its sources, permissions are enforced inside the search, and an eval suite runs in GitHub Actions.

## Files

| File | What it does |
|---|---|
| `fs_tools.py` | Milestone 1 file tools (now also reads `.md` and keeps DOCX tables) |
| `rag_pipeline.py` | **Part A**: load documents, chunk, embed (Cohere), store (ChromaDB), hybrid search (BM25 + RRF) |
| `qa_engine.py` | **Part B**: `ask(index, question, user_role)` gives a cited answer, a refusal, and a trace |
| `evals/eval_questions.json` | 44 eval questions (29 answerable, 9 permission traps, 6 unanswerable) |
| `evals/run_evals.py` | Runs the questions, prints the metrics, fails when a threshold is missed or a leak is found |
| `.github/workflows/evals.yml` | GitHub Action that runs the evals on every pull request |
| `notebook/rag_experiments.ipynb` | Experiments (chunking, search modes, rerank) and the metrics table |
| `documents/` | 36 sample documents + `manifest.json` (access rules). `make_documents/` can recreate them |

## Setup

```
python -m venv venv
venv\Scripts\activate            (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
```
Copy `.env.example` to `.env` and put your Cohere key in it.

## 1. Ingest the documents

```
python rag_pipeline.py ingest
```
Reads every PDF / DOCX / TXT / MD file in `documents/`, chunks it by headings and tables, creates Cohere embeddings and stores
everything in ChromaDB (folder `chroma_db/`). A file without access rules gets `restricted` + `admin only` and a warning is printed.

## 2. Ask a question

```
python qa_engine.py "What is the daily meal limit when travelling?" --role employee
python qa_engine.py "What was Q3 revenue?" --role intern        (refusal)
python qa_engine.py "What was Q3 revenue?" --role finance       (cited answer)
```
Roles: intern, employee, hr, finance, engineering, legal, it, exec (admin only owns files with no rules).
The result is the JSON from the assignment (`question, user_role, answer, citations, grounded, trace_id`).
The trace of every answer is saved in `traces/<trace_id>.json`.

## 3. Run the evals

```
python evals/run_evals.py
```
Results are printed and saved in `evals/results/`. Exit code 1 means the gate failed.
The thresholds are at the top of `evals/run_evals.py`. They are first guesses: run once, then set them a little below your own numbers.
Trial API keys have rate limits: if you see 429 errors, set `SECONDS_BETWEEN_QUESTIONS = 3` in `run_evals.py`.