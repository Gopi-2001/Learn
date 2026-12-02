# LLM-Powered File System Assistant

A Python program where an LLM can read, list, search and write resume files using tool calling.
The LLM is called through OpenRouter.

## How it works

1. The user asks a question, for example "Find resumes mentioning Python".
2. We send the question and a list of tools to the LLM.
3. The LLM tells us which tool to run (it cannot open files by itself).
4. Our program runs the function and sends the result back to the LLM.
5. This repeats until the LLM gives the final answer.

## Files

- `fs_tools.py` - the four file tools (Part A)
- `llm_file_assistant.py` - connects the tools to the LLM (Part B)
- `resumes/` - 9 sample files (7 resumes in .txt, .pdf and .docx, plus 1 empty file and 1 corrupted PDF to test errors)
- `requirements.txt` - libraries needed

## Tools

| Tool | What it does |
|---|---|
| `read_file(filepath)` | Reads a PDF, TXT or DOCX file and returns the text and metadata |
| `list_files(directory, extension=None)` | Lists files with name, size and modified date. Can filter by extension |
| `write_file(filepath, content)` | Writes text to a file and creates the folder if needed |
| `search_in_file(filepath, keyword)` | Finds a keyword (ignores case) and returns the text around each match |

Every tool returns `{"status": "success", ...}` or `{"status": "error", "message": ...}`,
so a bad file does not crash the program.

## Setup

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create a file named `.env` in this folder and add your OpenRouter key:

```
OPENROUTER_API_KEY=your-key-here
```

## Usage

```
python llm_file_assistant.py
```

Example questions:

- Read all resumes in the resumes folder
- Find resumes mentioning Python experience
- Create a summary file for resume_john_doe.pdf

The terminal prints each tool the LLM calls, for example `-> LLM called tool: list_files {'directory': 'resumes'}`.

## Limitations

- Only .txt, .pdf and .docx files are supported.
