"""config.py - settings, the Cohere client, and the small helpers every other file uses."""
import json
import os
import time

import cohere
from dotenv import load_dotenv

load_dotenv()                                         # reads COHERE_API_KEY from the .env file
co = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))

CHAT_MODEL = "command-a-03-2025"
EMBED_MODEL = "embed-v4.0"

RESUME_FOLDER = "resumes"       # R001.txt, R002.txt ... (pdf and docx also work)
CHROMA_FOLDER = "chroma_db"     # the saved vector index
REPORT_FOLDER = "reports"       # the agent saves its reports here

SCREEN_SIZE = 10                # Round 1: keep the top 10 resumes
FINAL_SIZE = 3                  # Round 3: hire / no-hire for the top 3
PAUSE = 1                       # seconds to wait before each LLM call (trial keys have rate limits)


def ask_llm(prompt, as_json=False):
    """Send a prompt to Cohere and return the text. Tries 3 times (for rate limit errors)."""
    extra = {"response_format": {"type": "json_object"}} if as_json else {}
    for attempt in range(3):
        try:
            time.sleep(PAUSE)
            response = co.chat(
                model=CHAT_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                **extra,
            )
            return response.message.content[0].text
        except Exception as error:
            print("LLM call failed, waiting 15 seconds:", error)
            time.sleep(15)
    raise Exception("The LLM call failed 3 times")


def ask_json(prompt, default):
    """Ask for a JSON object. If the answer is not valid JSON, return the default."""
    text = ask_llm(prompt, as_json=True)
    try:
        return json.loads(text)
    except Exception:
        return default


def as_list(value):
    """LLMs sometimes return a string instead of a list. Always give back a list."""
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str) and value.strip():
        return [value]
    return []


def to_number(value, default=0.0):
    try:
        return float(value)
    except Exception:
        return default
