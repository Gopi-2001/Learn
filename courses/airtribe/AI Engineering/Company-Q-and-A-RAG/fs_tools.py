# fs_tools.py
# File tools from Milestone 1: read, list, write and search files.
# These are normal Python functions. They do not use any LLM code.
#
# New in Milestone 2: every file is turned into text that looks like MARKDOWN,
#   headings -> "# Title", "## Section"      tables -> "| a | b |" rows
# so that rag_pipeline.py can split the text by headings.
#
# Libraries:
#   PyPDFLoader   (used in the LangChain notebooks) -> reads PDF files
#   python-docx   (Milestone 1)                     -> reads Word files

import os
import re
from datetime import datetime

from docx import Document
from docx.text.paragraph import Paragraph
from langchain_community.document_loaders import PyPDFLoader


def read_docx(filepath):
    """Read a Word file. Headings become '# ...' and tables become '| ... |' rows."""
    doc = Document(filepath)
    lines = []

    # iter_inner_content() gives the paragraphs AND the tables, in the order of the document
    for block in doc.iter_inner_content():
        if isinstance(block, Paragraph):
            text = block.text.strip()
            style = block.style.name                  # for example "Title", "Heading 1", "Normal"
            if text == "":
                continue
            if style == "Title":
                lines.append("# " + text)
            elif style.startswith("Heading "):
                level = int(style.split(" ")[1]) + 1  # "Heading 1" -> "##"
                lines.append("#" * level + " " + text)
            else:
                lines.append(text)
        else:                                         # it is a table
            for number, row in enumerate(block.rows):
                cells = [cell.text.strip() for cell in row.cells]
                lines.append("| " + " | ".join(cells) + " |")
                if number == 0:
                    lines.append("|" + "---|" * len(cells))   # the line markdown puts under a table header
    return "\n".join(lines)


def add_markdown_headings(text):
    """TXT and PDF files have no '#'. The first line is the title and the headings look like '3. Meals'.
    Here we turn them into markdown headings."""
    text = text.strip()
    first_line, _, rest = text.partition("\n")
    # a line that starts with a number and a dot, then a capital letter, and has no '.' or ':' inside
    rest = re.sub(r"^\d+\.\s+([A-Z][^.:\n]*)$", r"## \1", rest, flags=re.MULTILINE)
    return "# " + first_line + "\n" + rest


def read_file(filepath):
    """Read a PDF, DOCX, TXT or MD file and return its text and some info."""
    # check that the file exists
    if not os.path.exists(filepath):
        return {"status": "error", "message": "File not found: " + filepath}

    # get the extension, for example ".pdf"
    extension = os.path.splitext(filepath)[1].lower()

    try:
        if extension == ".md":
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

        elif extension == ".txt":
            with open(filepath, "r", encoding="utf-8") as f:
                content = add_markdown_headings(f.read())

        elif extension == ".pdf":
            pages = PyPDFLoader(filepath).load()      # one Document per page
            text = ""
            for page in pages:
                text = text + page.page_content + "\n"
            content = add_markdown_headings(text)

        elif extension == ".docx":
            content = read_docx(filepath)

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