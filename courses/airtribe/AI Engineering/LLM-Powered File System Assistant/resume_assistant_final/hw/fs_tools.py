# fs_tools.py
# File tools: read, list, write and search files.
# These are normal Python functions. They do not use any LLM code.

import os
from datetime import datetime

from pypdf import PdfReader
from docx import Document


def read_file(filepath):
    """Read a PDF, TXT or DOCX file and return its text and some info."""
    # check that the file exists
    if not os.path.exists(filepath):
        return {"status": "error", "message": "File not found: " + filepath}

    # get the extension, for example ".pdf"
    extension = os.path.splitext(filepath)[1].lower()

    try:
        if extension == ".txt":
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

        elif extension == ".pdf":
            reader = PdfReader(filepath)
            content = ""
            for page in reader.pages:
                content = content + page.extract_text() + "\n"

        elif extension == ".docx":
            doc = Document(filepath)
            content = ""
            for paragraph in doc.paragraphs:
                content = content + paragraph.text + "\n"

        else:
            return {"status": "error", "message": "File type not supported: " + extension}

    except Exception as e:
        # for example a corrupted file
        return {"status": "error", "message": "Could not read file: " + str(e)}

    return {
        "status": "success",
        "content": content,
        "metadata": {
            "filename": os.path.basename(filepath),
            "file_type": extension,
            "size_bytes": os.path.getsize(filepath),
            "characters": len(content),
        },
    }


def list_files(directory, extension=None):
    """List the files in a folder. Can filter by extension like .pdf"""
    if not os.path.isdir(directory):
        return [{"status": "error", "message": "Directory not found: " + directory}]

    # make sure the extension starts with a dot and is lowercase
    if extension:
        extension = extension.lower()
        if not extension.startswith("."):
            extension = "." + extension

    result = []
    for name in os.listdir(directory):
        path = os.path.join(directory, name)

        # skip folders
        if not os.path.isfile(path):
            continue

        # skip files that do not match the extension
        if extension and not name.lower().endswith(extension):
            continue

        modified = datetime.fromtimestamp(os.path.getmtime(path))
        result.append({
            "name": name,
            "size_bytes": os.path.getsize(path),
            "modified": modified.strftime("%Y-%m-%d %H:%M"),
        })

    return result


def write_file(filepath, content):
    """Write text to a file. Creates the folder if it does not exist."""
    try:
        folder = os.path.dirname(filepath)
        if folder:
            os.makedirs(folder, exist_ok=True)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        return {"status": "success", "message": "File saved: " + filepath}
    except Exception as e:
        return {"status": "error", "message": "Could not write file: " + str(e)}


def search_in_file(filepath, keyword):
    """Search for a keyword in a file (ignores upper/lower case)."""
    result = read_file(filepath)
    if result["status"] == "error":
        return result

    text = result["content"]
    text_lower = text.lower()
    keyword_lower = keyword.lower()

    matches = []
    start = 0
    while True:
        index = text_lower.find(keyword_lower, start)
        if index == -1:
            break

        # take 50 characters before and after the match
        before = max(0, index - 50)
        after = min(len(text), index + len(keyword) + 50)
        matches.append(text[before:after].replace("\n", " "))

        start = index + len(keyword_lower)

    return {
        "status": "success",
        "keyword": keyword,
        "match_count": len(matches),
        "matches": matches,
    }
