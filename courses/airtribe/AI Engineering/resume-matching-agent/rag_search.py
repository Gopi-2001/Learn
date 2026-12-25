"""rag_search.py - Milestone 2 RAG search, simple version.
One resume = one chunk (resumes are short).
Search = semantic (Cohere + ChromaDB) + keyword (BM25), joined with RRF.

Build the index: python rag_search.py ingest   Try it: python rag_search.py search "React 3 years"
"""
import json
import os
import re
import sys

import chromadb
from rank_bm25 import BM25Okapi

from config import co, EMBED_MODEL, CHROMA_FOLDER
from tools import list_resumes, read_resume

_index = None                                             # we build / load the index only once
SAVED_TEXTS = os.path.join(CHROMA_FOLDER, "texts.json")   # BM25 needs the texts in memory


def embed_texts(texts, input_type):
    """input_type is 'search_document' for resumes and 'search_query' for the question."""
    vectors = []
    for start in range(0, len(texts), 96):                # Cohere accepts 96 texts per call
        response = co.embed(
            texts=texts[start:start + 96],
            model=EMBED_MODEL,
            input_type=input_type,
            embedding_types=["float"],
        )
        vectors.extend(response.embeddings.float_)
    return vectors


def build_index():
    ids = list_resumes()
    texts = [read_resume(i) for i in ids]
    vectors = embed_texts(texts, "search_document")

    client = chromadb.PersistentClient(path=CHROMA_FOLDER)
    try:
        client.delete_collection("resumes")               # start fresh
    except Exception:
        pass
    collection = client.create_collection("resumes", metadata={"hnsw:space": "cosine"})
    collection.add(ids=ids, documents=texts, embeddings=vectors)

    with open(SAVED_TEXTS, "w", encoding="utf-8") as f:
        json.dump({"ids": ids, "texts": texts}, f)
    return {"ids": ids, "texts": texts, "collection": collection}


def get_index():
    global _index
    if _index is None:
        if os.path.exists(SAVED_TEXTS):
            with open(SAVED_TEXTS, encoding="utf-8") as f:
                saved = json.load(f)
            collection = chromadb.PersistentClient(path=CHROMA_FOLDER).get_collection("resumes")
            _index = {"ids": saved["ids"], "texts": saved["texts"], "collection": collection}
        else:
            _index = build_index()
    return _index


def tokenize(text):
    return re.findall(r"\w+", text.lower())


def reciprocal_rank_fusion(rankings, k=60):
    """rankings = lists of ids, best first. Returns {id: score}."""
    scores = {}
    for ranking in rankings:
        for rank, item_id in enumerate(ranking):
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank + 1)
    return scores


def search_resumes(query, k=10):
    """Tool: the ids of the k resumes that match the query best."""
    index = get_index()

    # 1. semantic search (meaning)
    query_vector = embed_texts([query], "search_query")[0]
    result = index["collection"].query(query_embeddings=[query_vector], n_results=20)
    semantic_ids = result["ids"][0]

    # 2. keyword search (BM25)
    bm25 = BM25Okapi([tokenize(t) for t in index["texts"]])
    scores = bm25.get_scores(tokenize(query))
    best = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:20]
    keyword_ids = [index["ids"][i] for i in best if scores[i] > 0]

    fused = reciprocal_rank_fusion([semantic_ids, keyword_ids])
    return sorted(fused, key=fused.get, reverse=True)[:k]


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "ingest":
        index = build_index()
        print("Indexed", len(index["ids"]), "resumes")
    elif len(sys.argv) > 2:
        print(search_resumes(sys.argv[2]))
