"""fs_tools.py - Milestone 1 file tools (simple version).
Four normal Python functions: read_file, list_files, write_file, search_in_file."""
import os
from datetime import datetime

from docx import Document
from pypdf import PdfReader

SUPPORTED = [".txt", ".md", ".pdf", ".docx"]


def read_pdf(filepath):
    reader = PdfReader(filepath)
    return "\n".join([(page.extract_text() or "") for page in reader.pages])


def read_docx(filepath):
    doc = Document(filepath)
    lines = [p.text for p in doc.paragraphs if p.text.strip()]
    for table in doc.tables:                              # keep the tables too
        for row in table.rows:
            lines.append(" | ".join([cell.text.strip() for cell in row.cells]))
    return "\n".join(lines)


def read_file(filepath):
    """Read a PDF, DOCX, TXT or MD file. Returns the text and some info."""
    if not os.path.exists(filepath):
        return {"status": "error", "message": "File not found: " + filepath}

    extension = os.path.splitext(filepath)[1].lower()
    try:
        if extension in [".txt", ".md"]:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
        elif extension == ".pdf":
            content = read_pdf(filepath)
        elif extension == ".docx":
            content = read_docx(filepath)
        else:
            return {"status": "error", "message": "File type not supported: " + extension}
    except Exception as e:                                # for example a corrupted file
        return {"status": "error", "message": "Could not read file: " + str(e)}

    return {
        "status": "success",
        "content": content,
        "metadata": {"filename": os.path.basename(filepath), "file_type": extension, "characters": len(content)},
    }


def list_files(directory, extension=None):
    """List the files in a folder. Can filter by extension like '.pdf'."""
    if not os.path.isdir(directory):
        return [{"status": "error", "message": "Directory not found: " + directory}]

    if extension and not extension.startswith("."):
        extension = "." + extension

    result = []
    for name in os.listdir(directory):
        path = os.path.join(directory, name)
        if not os.path.isfile(path):                      # skip folders
            continue
        if extension and not name.lower().endswith(extension.lower()):
            continue
        modified = datetime.fromtimestamp(os.path.getmtime(path))
        result.append({"name": name, "size_bytes": os.path.getsize(path), "modified": modified.strftime("%Y-%m-%d %H:%M")})
    return result


def write_file(filepath, content):
    """Write text to a file. Creates the folder if needed."""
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
    """Find a keyword in a file (ignores upper/lower case). Returns short snippets."""
    result = read_file(filepath)
    if result["status"] == "error":
        return result

    text = result["content"]
    matches = []
    start = 0
    while True:
        index = text.lower().find(keyword.lower(), start)
        if index == -1:
            break
        matches.append(text[max(0, index - 50): index + len(keyword) + 50].replace("\n", " "))
        start = index + len(keyword)
    return {"status": "success", "keyword": keyword, "match_count": len(matches), "matches": matches}
