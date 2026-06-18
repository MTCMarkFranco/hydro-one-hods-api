# Hydro One HODS API

A FastAPI service exposing a single `POST /query` endpoint for submitting a query
with keywords and key/value filters.

## Requirements

- Python 3.12+

## Setup

Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The API starts at `http://127.0.0.1:8000`.

Interactive API docs (Swagger UI) are available at `http://127.0.0.1:8000/docs`.

## Endpoints

| Method | Path      | Description                                  |
| ------ | --------- | -------------------------------------------- |
| GET    | `/health` | Health check. Returns `{"status": "ok"}`.    |
| POST   | `/query`  | Submit a query with keywords and filters.    |

## `POST /query`

### Request body

| Field      | Type                  | Description                                |
| ---------- | --------------------- | ------------------------------------------ |
| `query`    | `string`              | The free-text query.                       |
| `keywords` | `string[]`            | List of keywords to refine the query.      |
| `filter`   | `KeyValuePair[]`      | List of `{ "key": ..., "value": ... }`.    |

Each `KeyValuePair` has:

| Field   | Type     | Description        |
| ------- | -------- | ------------------ |
| `key`   | `string` | The filter name.   |
| `value` | `string` | The filter value.  |

### Sample request

```json
{
  "query": "tree falling near building near multiple transformers",
  "keywords": ["tree", "falling"],
  "filter": [
    {
      "key": "ContentType",
      "value": "[\"contenttype1\",\"contenttype2\"]"
    },
    {
      "key": "prefix",
      "value": "AL"
    }
  ]
}
```

### Example: curl

```bash
curl -X POST "http://127.0.0.1:8000/query" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "tree falling near building near multiple transformers",
    "keywords": ["tree", "falling"],
    "filter": [
      { "key": "ContentType", "value": "[\"contenttype1\",\"contenttype2\"]" },
      { "key": "prefix", "value": "AL" }
    ]
  }'
```

### Example: PowerShell

```powershell
$body = @{
    query    = "tree falling near building near multiple transformers"
    keywords = @("tree", "falling")
    filter   = @(
        @{ key = "ContentType"; value = '["contenttype1","contenttype2"]' }
        @{ key = "prefix";      value = "AL" }
    )
} | ConvertTo-Json -Depth 5

Invoke-RestMethod -Uri "http://127.0.0.1:8000/query" -Method Post `
    -ContentType "application/json" -Body $body
```

### Sample response

The endpoint currently validates and echoes the request back:

```json
{
  "query": "tree falling near building near multiple transformers",
  "keywords": ["tree", "falling"],
  "filter": [
    {
      "key": "ContentType",
      "value": "[\"contenttype1\",\"contenttype2\"]"
    },
    {
      "key": "prefix",
      "value": "AL"
    }
  ]
}
```

## Project structure

```
app/
  __init__.py    Package marker
  main.py        FastAPI app and route definitions
  models.py      Pydantic request/response models
requirements.txt
```
