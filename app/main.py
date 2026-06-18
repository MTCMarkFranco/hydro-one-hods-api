"""HODS API - FastAPI application."""

import json

from fastapi import FastAPI, HTTPException

from app.llm import DEPLOYMENT_NAME, SYSTEM_PROMPT, get_client
from app.models import (
    OptimizeHybridQueriesRequest,
    OptimizeHybridQueriesResponse,
    QueryRequest,
    QueryResponse,
)

app = FastAPI(title="Hydro One HODS API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Simple health check."""
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    """Accept a query with keywords and filters.

    For now this echoes the request back. Business logic will be added later.
    """
    return QueryResponse(
        query=request.query,
        keywords=request.keywords,
        filter=request.filter,
    )


@app.post("/OptimizeHybridQueries", response_model=OptimizeHybridQueriesResponse)
def optimize_hybrid_queries(
    request: OptimizeHybridQueriesRequest,
) -> OptimizeHybridQueriesResponse:
    """Clean a natural-language query and derive keywords using an LLM.

    Fixes spelling and word-spacing errors and returns both the optimized
    query and the extracted keywords.
    """
    response = get_client().chat.completions.create(
        model=DEPLOYMENT_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": request.text},
        ],
        response_format={"type": "json_object"},
    )

    raw = (response.choices[0].message.content or "").strip()

    try:
        data = json.loads(raw)
        optimized_query = data["OptimizedQuery"]
        keywords = data["keywords"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Model did not return valid optimized-query JSON.",
        ) from exc

    return OptimizeHybridQueriesResponse(
        OptimizedQuery=optimized_query,
        keywords=keywords,
    )
