# rag_pipeline.py
# Part A: turn a folder of company documents into a searchable index.
#
#   documents -> chunks -> Cohere embeddings -> ChromaDB
#   question + role -> access filter -> semantic search + BM25 -> RRF -> top 5 chunks
#
# Usage:  python rag_pipeline.py ingest
#         python rag_pipeline.py search "meal limit" --role employee

import argparse
import json
import os
import re
import time

import chromadb
import cohere
from dotenv import load_dotenv
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter
from rank_bm25 import BM25Okapi

from fs_tools import list_files, read_file

load_dotenv()                                        # reads COHERE_API_KEY from the .env file
co = cohere.ClientV2(api_key=os.getenv("COHERE_API_KEY"))

EMBED_MODEL = "embed-v4.0"
RERANK_MODEL = "rerank-v3.5"

ROLES = ["intern", "employee", "hr", "finance", "engineering", "legal", "it", "exec", "admin"]
SENSITIVITIES = ["public", "internal", "confidential", "restricted"]


# ---------------------------------------------------------------------------
# 1. Load the documents and their access rules
# ---------------------------------------------------------------------------

def load_documents(folder="documents"):
    """Read every file with the Milestone 1 tools and add the metadata from manifest.json."""
    manifest = {}
    manifest_path = os.path.join(folder, "manifest.json")
    if os.path.exists(manifest_path):
        manifest = json.load(open(manifest_path, encoding="utf-8"))

    documents = []
    for file in list_files(folder):
        name = file.get("name")
        if name is None or name == "manifest.json":
            continue

        result = read_file(os.path.join(folder, name))
        if result["status"] == "error":
            print("Skipping", name, "-", result["message"])
            continue

        info = manifest.get(name)
        if info is None:
            # no access rules declared: use the MOST restrictive setting, never public
            print("WARNING:", name, "has no access rules -> restricted, admin only")
            info = {"sensitivity": "restricted", "allowed_roles": ["admin"]}

        documents.append({
            "doc_id": info.get("doc_id", os.path.splitext(name)[0]),
            "title": info.get("title", name),
            "department": info.get("department", "Unknown"),
            "sensitivity": info.get("sensitivity", "restricted"),
            "allowed_roles": info.get("allowed_roles") or ["admin"],
            "last_updated": info.get("last_updated", "unknown"),
            "file_type": result["metadata"]["file_type"],
            "text": result["content"],
        })
    return documents


# ---------------------------------------------------------------------------
# 2. Chunking (LangChain text splitters)
# ---------------------------------------------------------------------------
# fs_tools turned every file into markdown, so we can split it at the headings.

# cuts the text at every "#", "##" and "###" and puts the headings in the metadata
header_splitter = MarkdownHeaderTextSplitter(headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3")])

# it only cuts sections that are longer than 800 characters
size_splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=0)

# the fixed-size splitter from the notebooks (500 / 50), only used to compare with the structure version
fixed_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)


def make_chunk(doc, number, heading_path, text):
    """One chunk = the text + the information we need for citations and access control."""
    chunk = {
        "chunk_id": doc["doc_id"] + ":" + str(number),
        "doc_id": doc["doc_id"],
        "title": doc["title"],
        "department": doc["department"],
        "sensitivity": doc["sensitivity"],
        "allowed_roles": doc["allowed_roles"],
        "last_updated": doc["last_updated"],
        "heading_path": heading_path,
        "text": text,
    }
    # for searching we put the heading path in front of the text
    if heading_path:
        chunk["embed_text"] = heading_path + "\n" + text
    else:
        chunk["embed_text"] = text
    return chunk


def chunk_by_structure(doc):
    """Split at the headings first, then cut only the sections that are too long."""
    sections = header_splitter.split_text(doc["text"])        # Documents with h1, h2, h3 in the metadata
    parts = size_splitter.split_documents(sections)

    chunks = []
    for part in parts:
        headings = []
        for level in ["h1", "h2", "h3"]:
            if level in part.metadata:
                headings.append(part.metadata[level])
        heading_path = " > ".join(headings)                   # for example "Travel Policy > Meals"
        chunks.append(make_chunk(doc, len(chunks), heading_path, part.page_content))
    return chunks


def chunk_fixed(doc):
    """Fixed-size chunks like in the LangChain notebooks. No headings."""
    texts = fixed_splitter.split_text(doc["text"])
    chunks = []
    for text in texts:
        chunks.append(make_chunk(doc, len(chunks), "", text))
    return chunks


# ---------------------------------------------------------------------------
# 3. Embeddings and ChromaDB
# ---------------------------------------------------------------------------
def embed_texts(texts, input_type):
    """Cohere embeddings. input_type is 'search_document' for chunks and 'search_query' for questions."""
    vectors = []
    for start in range(0, len(texts), 96):               # Cohere accepts up to 96 texts per call
        response = co.embed(
            texts=texts[start:start + 96],
            model=EMBED_MODEL,
            input_type=input_type,
            embedding_types=["float"],
        )
        vectors.extend(response.embeddings.float_)
    return vectors


def build_index(documents, chunking="structure", collection_name="company_docs", db_path="chroma_db"):
    """Chunk -> embed -> store in ChromaDB. Returns the index = {"chunks": ..., "collection": ...}."""
    chunks = []
    for doc in documents:
        if chunking == "structure":
            chunks.extend(chunk_by_structure(doc))
        else:
            chunks.extend(chunk_fixed(doc))

    texts = [c["embed_text"] for c in chunks]
    vectors = embed_texts(texts, "search_document")

    client = chromadb.PersistentClient(path=db_path)
    try:
        client.delete_collection(collection_name)         # start fresh if it already exists
    except Exception:
        pass
    collection = client.create_collection(collection_name, metadata={"hnsw:space": "cosine"})

    # Chroma metadata cannot hold a list, so every role gets its own True/False label,
    # for example "can_finance": True. We use it to filter inside the search.
    metadatas = []
    for c in chunks:
        meta = {"doc_id": c["doc_id"], "title": c["title"], "sensitivity": c["sensitivity"]}
        for role in ROLES:
            meta["can_" + role] = role in c["allowed_roles"]
        metadatas.append(meta)

    for start in range(0, len(chunks), 500):
        end = start + 500
        collection.add(
            ids=[c["chunk_id"] for c in chunks[start:end]],
            documents=[c["text"] for c in chunks[start:end]],
            embeddings=vectors[start:end],
            metadatas=metadatas[start:end],
        )
    return {"chunks": chunks, "collection": collection}


def save_chunks(index, db_path="chroma_db"):
    """BM25 needs the chunks in memory, so we also save them in a file."""
    os.makedirs(db_path, exist_ok=True)
    with open(os.path.join(db_path, "chunks.json"), "w", encoding="utf-8") as f:
        json.dump(index["chunks"], f)


def load_index(collection_name="company_docs", db_path="chroma_db"):
    with open(os.path.join(db_path, "chunks.json"), encoding="utf-8") as f:
        chunks = json.load(f)
    client = chromadb.PersistentClient(path=db_path)
    return {"chunks": chunks, "collection": client.get_collection(collection_name)}


# ---------------------------------------------------------------------------
# 4. Hybrid search: semantic + BM25 + RRF
# ---------------------------------------------------------------------------
def tokenize(text):
    """Lowercase words without punctuation"""
    return re.findall(r"\w+", text.lower())


def reciprocal_rank_fusion(rankings, k=100):
    """rankings = lists of chunk ids, best first."""
    fused_scores = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking):
            fused_scores[chunk_id] = fused_scores.get(chunk_id, 0.0) + 1.0 / (k + rank + 1)
    return fused_scores


def search(index, query, user_role, k=5, mode="hybrid", use_rerank=False):
    """Find the k best chunks this role may read. Returns (chunks, timings).
    mode can be "hybrid", "semantic" or "keyword" (the other two are for the experiments)."""
    timings = {}
    if user_role not in ROLES:
        return [], timings                                # unknown role: nothing can be read

    semantic_ids, semantic_scores = [], {}
    keyword_ids, keyword_scores = [], {}

    # --- semantic search. The access filter is part of the Chroma query ---
    if mode in ("hybrid", "semantic"):
        start = time.time()
        query_vector = embed_texts([query], "search_query")[0]
        timings["embed_query"] = time.time() - start

        start = time.time()
        result = index["collection"].query(
            query_embeddings=[query_vector],
            n_results=20,
            where={"can_" + user_role: True},             # <-- only chunks this role may read
        )
        semantic_ids = result["ids"][0]                   # best first
        for chunk_id, distance in zip(result["ids"][0], result["distances"][0]):
            semantic_scores[chunk_id] = 1 - distance      # cosine distance -> similarity
        timings["semantic_search"] = time.time() - start

    # --- keyword search with BM25, only over the chunks this role may read ---
    if mode in ("hybrid", "keyword"):
        start = time.time()
        allowed = [c for c in index["chunks"] if user_role in c["allowed_roles"]]
        if len(allowed) > 0:
            bm25 = BM25Okapi([tokenize(c["embed_text"]) for c in allowed])
            scores = bm25.get_scores(tokenize(query))
            best_first = sorted(range(len(allowed)), key=lambda i: scores[i], reverse=True)
            for i in best_first[:20]:
                if scores[i] > 0:                         # 0 = no word of the question was found
                    keyword_ids.append(allowed[i]["chunk_id"])
                    keyword_scores[allowed[i]["chunk_id"]] = float(scores[i])
        timings["keyword_search"] = time.time() - start

    # --- combine the rankings with RRF ---
    if mode == "hybrid":
        fused = reciprocal_rank_fusion([semantic_ids, keyword_ids])
    elif mode == "semantic":
        fused = reciprocal_rank_fusion([semantic_ids])
    else:
        fused = reciprocal_rank_fusion([keyword_ids])
    ranked_ids = sorted(fused, key=fused.get, reverse=True)

    chunks_by_id = {c["chunk_id"]: c for c in index["chunks"]}

    # --- optional: rerank the best 20 with Cohere ---
    rerank_scores = {}
    if use_rerank and len(ranked_ids) > 0:
        start = time.time()
        candidates = ranked_ids[:20]
        response = co.rerank(
            model=RERANK_MODEL,
            query=query,
            documents=[chunks_by_id[chunk_id]["embed_text"] for chunk_id in candidates],
            top_n=min(k, len(candidates)),
        )
        ranked_ids = []
        for item in response.results:                     # best first
            chunk_id = candidates[item.index]
            ranked_ids.append(chunk_id)
            rerank_scores[chunk_id] = item.relevance_score
        timings["rerank"] = time.time() - start

    # --- the k best chunks, with their scores (the trace needs them) ---
    results = []
    for chunk_id in ranked_ids[:k]:
        chunk = dict(chunks_by_id[chunk_id])              # a copy, so the index stays unchanged
        chunk["semantic_score"] = semantic_scores.get(chunk_id)
        chunk["keyword_score"] = keyword_scores.get(chunk_id)
        chunk["rrf_score"] = fused.get(chunk_id)
        chunk["rerank_score"] = rerank_scores.get(chunk_id)
        results.append(chunk)
    return results, timings


# ---------------------------------------------------------------------------
# Run from the terminal
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["ingest", "search"])
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--role", default="employee")
    parser.add_argument("--docs", default="documents")
    args = parser.parse_args()

    if args.command == "ingest":
        documents = load_documents(args.docs)
        index = build_index(documents)
        save_chunks(index)
        print("Indexed", len(documents), "documents into", len(index["chunks"]), "chunks")
    else:
        index = load_index()
        results, _ = search(index, args.query, args.role)
        for c in results:
            print(c["chunk_id"], "|", c["heading_path"], "| rrf =", round(c["rrf_score"], 4))