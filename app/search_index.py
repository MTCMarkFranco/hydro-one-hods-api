"""Azure AI Search client and hybrid semantic query against the HODS index.

Translates the portal "Hybrid Query with Semantic Reranking" payload into the
``azure-search-documents`` SDK equivalents:

    REST field             -> SDK argument
    --------------------------------------------------------------
    search                 -> search_text
    count                  -> include_total_count=True
    vectorQueries[kind=text]-> VectorizableTextQuery (server-side vectorizer)
    queryType=semantic     -> query_type=QueryType.SEMANTIC
    semanticConfiguration  -> semantic_configuration_name
    captions=extractive    -> query_caption=QueryCaptionType.EXTRACTIVE
    answers=extractive|count-3 -> query_answer + query_answer_count
    queryLanguage=en-us    -> query_language=QueryLanguage.EN_US
    queryRewrites=generative-> query_rewrites="generative"
    select                 -> select=[...]
"""

import json
import os
from typing import Any

from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from azure.search.documents.models import (
    QueryLanguage,
    QueryType,
    VectorizableTextQuery,
)
from dotenv import load_dotenv

load_dotenv()

# Search service configuration (index name externalized to .env as requested).
SEARCH_ENDPOINT = os.environ["AZURE_SEARCH_ENDPOINT"]
SEARCH_INDEX_NAME = os.environ["AZURE_SEARCH_INDEX_NAME"]
SEMANTIC_CONFIG_NAME = os.environ["AZURE_SEARCH_SEMANTIC_CONFIGURATION"]

# Data-plane scope for Azure AI Search (RBAC / Entra ID — no API key).
SEARCH_TOKEN_SCOPE = os.environ.get(
    "AZURE_SEARCH_TOKEN_SCOPE", "https://search.azure.com/.default"
)

# Fields projected back to the caller, mirroring the portal "select".
SELECT_FIELDS = ["chunk", "title", "Prefix", "ContentType"]

# Vector field on the index that the azureOpenAI vectorizer populates.
VECTOR_FIELD = "text_vector"

# Filterable fields on the index, keyed by lowercased name for case-insensitive
# matching. Value is (canonical field name, is_collection). Collection fields
# (Collection(Edm.String)) must be filtered with an any()/all() lambda, not eq.
FILTERABLE_FIELDS: dict[str, tuple[str, bool]] = {
    "prefix": ("Prefix", False),
    "contenttype": ("ContentType", True),
    "parent_id": ("parent_id", False),
}

# Number of nearest neighbors to retrieve for the vector leg of the hybrid query.
DEFAULT_K_NEAREST_NEIGHBORS = 50

# Number of extractive answers to request (REST: answers="extractive|count-3").
ANSWER_COUNT = 3

_credential = DefaultAzureCredential()
_client = SearchClient(
    endpoint=SEARCH_ENDPOINT,
    index_name=SEARCH_INDEX_NAME,
    credential=_credential,
    audience="https://search.azure.com",
)


def get_client() -> SearchClient:
    """Return the shared Azure AI Search client."""
    return _client


def _build_filter(filters: list[Any]) -> str | None:
    """Build an OData ``$filter`` from a list of key/value pairs.

    Known filterable fields are canonicalized case-insensitively. Collection
    fields (e.g. ``ContentType``) use an ``any()`` lambda; scalar fields use
    ``eq``. Pairs are AND-ed together and single quotes are escaped per OData
    rules. Returns ``None`` when there are no filters.
    """
    clauses: list[str] = []
    for pair in filters:
        field, is_collection = FILTERABLE_FIELDS.get(
            pair.key.lower(), (pair.key, False)
        )
        value = pair.value.replace("'", "''")
        if is_collection:
            clauses.append(f"{field}/any(c: c eq '{value}')")
        else:
            clauses.append(f"{field} eq '{value}'")
    return " and ".join(clauses) if clauses else None


def run_search(
    query: str,
    keywords: list[str] | None = None,
    filters: list[Any] | None = None,
    top: int = 50,
    skip: int = 0,
) -> dict[str, Any]:
    """Run a hybrid (keyword + vector) semantic query against the index.

    Parameters come from the ``/query`` endpoint. The raw SDK results are
    serialized into a plain dict suitable for returning to the calling UI.

    ``top`` and ``skip`` map to the Search SDK's page-size and offset arguments
    (REST ``$top``/``$skip``) to page through results.
    """
    keywords = keywords or []
    filters = filters or []

    # BM25 (keyword) leg: combine the query with any derived keywords.
    search_text = " ".join([query, *keywords]).strip() or "*"

    # Vector leg: server-side vectorization of the natural-language query via
    # the index's azureOpenAI vectorizer (REST vectorQueries[kind="text"]).
    vector_query = VectorizableTextQuery(
        text=query or "*",
        k_nearest_neighbors=DEFAULT_K_NEAREST_NEIGHBORS,
        fields=VECTOR_FIELD,
    )

    results = get_client().search(
        search_text=search_text,
        vector_queries=[vector_query],
        query_type=QueryType.SEMANTIC,
        semantic_configuration_name=SEMANTIC_CONFIG_NAME,
        # Plain strings (not the QueryCaptionType/QueryAnswerType enums): the SDK
        # builds the answers string with an f-string, and on Python 3.12 a str
        # enum formats as "queryanswertype.extractive", which the service rejects.
        # highlight-true is spelled out (instead of query_caption_highlight_enabled=True)
        # because that flag serializes the bool as "highlight-True" (capitalized).
        query_caption="extractive|highlight-true",
        query_answer="extractive",
        query_answer_count=ANSWER_COUNT,
        query_language=QueryLanguage.EN_US,
        query_rewrites="generative",
        filter=_build_filter(filters),
        select=SELECT_FIELDS,
        include_total_count=True,
        top=top,
        skip=skip,
    )

    documents: list[dict[str, Any]] = []
    for result in results:
        captions = [
            {"text": caption.text, "highlights": caption.highlights}
            for caption in (result.get("@search.captions") or [])
        ]
        documents.append(
            {
                "chunk": result.get("chunk"),
                "title": result.get("title"),
                "Prefix": result.get("Prefix"),
                "ContentType": result.get("ContentType"),
                "score": result.get("@search.score"),
                "reranker_score": result.get("@search.reranker_score"),
                "captions": captions,
            }
        )

    answers = [
        {
            "key": answer.key,
            "text": answer.text,
            "highlights": answer.highlights,
            "score": answer.score,
        }
        for answer in (results.get_answers() or [])
    ]

    response = {
        "count": results.get_count(),
        "answers": answers,
        "results": documents,
    }

    # print(json.dumps(response, indent=2, default=str), flush=True)

    return response
