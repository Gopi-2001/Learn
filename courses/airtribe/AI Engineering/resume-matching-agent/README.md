# Resume Matching Agent (LangGraph + Cohere)

Paste a job description (or type "Find me candidates with React and 3+ years experience").
The agent screens the resumes in 3 rounds, ranks them, writes a report, and then lets you
refine, compare, and ask "why".

## Files

| File | What it does |
|---|---|
| `config.py` | Settings, the Cohere client, `ask_llm` / `ask_json` and two tiny helpers |
| `fs_tools.py` | Milestone 1 file tools: read_file, list_files, write_file, search_in_file |
| `rag_search.py` | Milestone 2 RAG tool: Cohere embeddings, ChromaDB, BM25, RRF |
| `tools.py` | Resume file tools (list_resumes, read_resume) + new tools (extract_requirements, compare_candidates, generate_interview_questions) |
| `nodes_pipeline.py` | The main pipeline nodes, the scoring rounds and the report text |
| `nodes_feedback.py` | The feedback loop: understand, refine, compare, explain, interview, chat |
| `matching_agent.py` | The agent state and the LangGraph graph |
| `chat_cli.py` | CLI chat, and the 6 test conversations (`python chat_cli.py test`) |

## Setup
```
python -m venv venv
source venv/bin/activate          (Windows: venv\Scripts\activate)
pip install -r requirements.txt
```
Copy `.env.example` to `.env` and put your Cohere key in it.

## Run
```
python rag_search.py ingest       # builds the search index (re-run it when the resumes change)
python chat_cli.py                # CLI chat
python chat_cli.py test           # 6 test flows -> test_results.md
python matching_agent.py          # state diagram -> state_diagram.mmd / .png (created by this command)
```
