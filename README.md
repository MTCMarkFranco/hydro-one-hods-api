# Hydro One HODS API

A FastAPI service that exposes:

- `POST /query` — submit a query with keywords and key/value filters.
- `POST /OptimizeHybridQueries` — clean up a natural-language query (spelling /
  word-spacing fixes) and derive keywords for hybrid search, powered by an
  Azure OpenAI model.

## Requirements

- Python 3.12+
- An Azure OpenAI / Foundry resource with a chat model deployment
- An Entra identity with the **Cognitive Services OpenAI User** role on that
  resource (auth uses RBAC / Entra ID — no API keys)

## Setup

Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Configuration

Configuration is read from environment variables (loaded from a `.env` file via
`python-dotenv`). Copy `.env.example` to `.env` and set your values:

```powershell
Copy-Item .env.example .env
```

| Variable                        | Description                                            |
| ------------------------------- | ------------------------------------------------------ |
| `AZURE_OPENAI_BASE_URL`         | Foundry v1 endpoint, e.g. `https://<res>.services.ai.azure.com/openai/v1/`. |
| `AZURE_OPENAI_API_VERSION`      | API version, e.g. `preview`.                           |
| `AZURE_OPENAI_DEPLOYMENT_NAME`  | Chat model deployment name, e.g. `gpt-5.4-nano`.       |
| `AZURE_OPENAI_TOKEN_SCOPE`      | Optional. Defaults to `https://cognitiveservices.azure.com/.default`. |

`.env` is gitignored and must not be committed.

Authentication uses `DefaultAzureCredential`, so locally sign in with
`az login` (or use a managed identity when hosted). A fresh Entra bearer token
is sent with every model call.

## Run

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The API starts at `http://127.0.0.1:8000`.

Interactive API docs (Swagger UI) are available at `http://127.0.0.1:8000/docs`.

## Endpoints

| Method | Path                     | Description                                                  |
| ------ | ------------------------ | ----------------------------------------------------------- |
| GET    | `/health`                | Health check. Returns `{"status": "ok"}`.                   |
| POST   | `/query`                 | Submit a query with keywords and filters.                   |
| POST   | `/OptimizeHybridQueries` | Clean a natural-language query and derive keywords via LLM. |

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

## `POST /OptimizeHybridQueries`

Sends the input text to an Azure OpenAI model that fixes spelling and
word-spacing errors (e.g. `"ahydro plant"` -> `"a hydro plant"`) and extracts
search keywords.

### Request body

| Field  | Type     | Description                          |
| ------ | -------- | ------------------------------------ |
| `text` | `string` | The natural-language query to clean. |

### Sample request

```json
{
  "text": "ahydro plant near multiple transfomers"
}
```

### Example: curl

```bash
curl -X POST "http://127.0.0.1:8000/OptimizeHybridQueries" \
  -H "Content-Type: application/json" \
  -d '{ "text": "ahydro plant near multiple transfomers" }'
```

### Example: PowerShell

```powershell
$body = @{ text = "ahydro plant near multiple transfomers" } | ConvertTo-Json

Invoke-RestMethod -Uri "http://127.0.0.1:8000/OptimizeHybridQueries" -Method Post `
    -ContentType "application/json" -Body $body
```

### Sample response

```json
{
  "OptimizedQuery": "a hydro plant near multiple transformers",
  "keywords": ["hydro", "plant", "multiple", "transformers"]
}
```

## Project structure

```
app/
  __init__.py    Package marker
  main.py        FastAPI app and route definitions
  models.py      Pydantic request/response models
  llm.py         Azure OpenAI client (Entra auth) and system prompt
.env.example     Template for required environment variables
requirements.txt
```
