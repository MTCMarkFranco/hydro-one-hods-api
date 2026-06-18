"""HODS API - FastAPI application."""

import json
from typing import Any

from fastapi import FastAPI, HTTPException

from app.llm import DEPLOYMENT_NAME, SYSTEM_PROMPT, get_client
from app.models import (
    OptimizeHybridQueriesRequest,
    OptimizeHybridQueriesResponse,
    QueryRequest,
)
from app.search_index import run_search

app = FastAPI(title="Hydro One HODS API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    """Simple health check."""
    return {"status": "ok"}


@app.post("/query")
def query(request: QueryRequest) -> dict[str, Any]:
    """Run a hybrid semantic query against the AI Search index.

    Forwards the query, derived keywords, and key/value filters to the Azure
    AI Search SDK and returns the search results to the calling UI.
    """
    return run_search(
        query=request.query,
        keywords=request.keywords,
        filters=request.filter,
        top=request.top,
        skip=request.skip,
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
