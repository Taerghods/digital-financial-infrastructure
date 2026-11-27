import re

from fastapi import APIRouter, HTTPException, Query

from app.database import get_connection
from app.schemas import DocumentCreate

router = APIRouter(
    prefix="/knowledge",
    tags=["Banking Knowledge Retrieval"],
)


def tokenize(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.lower()))


@router.post("/documents")
def add_document(document: DocumentCreate):
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO documents (title, content, category)
            VALUES (?, ?, ?)
            """,
            (
                document.title,
                document.content,
                document.category,
            ),
        )

    return {
        "document_id": cursor.lastrowid,
        "status": "stored",
    }


@router.get("/search")
def search_documents(
    q: str = Query(min_length=2),
    category: str | None = None,
    limit: int = Query(default=10, ge=1, le=50),
):
    with get_connection() as conn:
        if category:
            rows = conn.execute(
                """
                SELECT * FROM documents
                WHERE category = ?
                """,
                (category,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM documents"
            ).fetchall()

    query_terms = tokenize(q)
    results = []

    for row in rows:
        content_terms = tokenize(
            row["title"] + " " + row["content"]
        )

        matched = query_terms.intersection(content_terms)

        if matched:
            score = len(matched) / max(len(query_terms), 1)

            results.append({
                "document_id": row["id"],
                "title": row["title"],
                "category": row["category"],
                "score": round(score, 3),
                "matched_terms": sorted(matched),
                "excerpt": row["content"][:300],
            })

    results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    return {
        "query": q,
        "retrieval_method": "keyword_overlap",
        "results": results[:limit],
    }


@router.get("/documents/{document_id}")
def get_document(document_id: int):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM documents WHERE id = ?",
            (document_id,),
        ).fetchone()

    if not row:
        raise HTTPException(404, "Document not found")

    return dict(row)