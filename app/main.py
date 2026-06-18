"""HODS API - FastAPI application."""

from fastapi import FastAPI

from app.models import QueryRequest, QueryResponse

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
