# UI Pagination — React Implementation Guide

Wire pagination into the React UI against the updated `/query` API. The UI defaults to **30 records per page**.

## API contract

**Request body** (`POST /query`):

```json
{
  "query": "transformer maintenance",
  "keywords": [],
  "filter": [],
  "top": 30,
  "skip": 0
}
```

- `top` — page size. Default `30` from the UI.
- `skip` — offset = `(pageNumber - 1) * top`.

**Response** (relevant fields):

```json
{
  "count": 247,
  "answers": [],
  "results": []
}
```

- `count` is the **total** match count (use it to compute total pages).
- `results.length` is the current page slice.

## Page math

```ts
const PAGE_SIZE = 30;

const skip = (page - 1) * PAGE_SIZE;          // page is 1-based
const totalPages = Math.ceil(count / PAGE_SIZE);
```

> Note: Azure AI Search caps `skip` at 100,000, so `totalPages` is effectively limited to ~3,333 pages at size 30. Not a concern for normal use, but don't let users jump past that.

## State to add

```ts
const PAGE_SIZE = 30;

const [page, setPage] = useState(1);     // 1-based current page
const [count, setCount] = useState(0);   // total results from API
const [results, setResults] = useState([]);
const [loading, setLoading] = useState(false);

const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE));
```

## The fetch call

Pass the page in so it isn't captured stale from closure:

```ts
async function runSearch(query, keywords, filter, page) {
  setLoading(true);
  try {
    const res = await fetch("/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        keywords,
        filter,
        top: PAGE_SIZE,
        skip: (page - 1) * PAGE_SIZE,
      }),
    });
    if (!res.ok) throw new Error(`Search failed: ${res.status}`);

    const data = await res.json();
    setResults(data.results ?? []);
    setCount(data.count ?? 0);
  } finally {
    setLoading(false);
  }
}
```

## Two behaviors to get right

1. **New search → reset to page 1.** When the query, keywords, or filters change, set `page` back to `1` before fetching. Otherwise a user on page 5 of an old query lands on page 5 of a new (possibly shorter) result set.

2. **Page change → refetch.** Each page button triggers a new request with the new `skip`. Drive both off an effect so you don't duplicate fetch logic:

```ts
// New search: reset page, then the effect below fetches page 1
function onSubmitSearch() {
  setPage(1);
  // trigger fetch via the effect by also updating the query/filter state
}

useEffect(() => {
  runSearch(query, keywords, filter, page);
}, [page, query, keywords, filter]); // page changes refetch the right slice
```

If you prefer explicit control over an effect, call `runSearch(..., newPage)` directly inside the page-button handler and inside the submit handler.

## Pagination controls (minimal)

```tsx
function Pagination({ page, totalPages, onPageChange, disabled }) {
  return (
    <div className="pagination">
      <button
        onClick={() => onPageChange(page - 1)}
        disabled={disabled || page <= 1}
      >
        Previous
      </button>

      <span>Page {page} of {totalPages}</span>

      <button
        onClick={() => onPageChange(page + 1)}
        disabled={disabled || page >= totalPages}
      >
        Next
      </button>
    </div>
  );
}
```

Wired up:

```tsx
<Pagination
  page={page}
  totalPages={totalPages}
  disabled={loading}
  onPageChange={(p) => setPage(p)}
/>
```

## Optional niceties

- **Result range label:** `Showing {(page-1)*PAGE_SIZE + 1}–{Math.min(page*PAGE_SIZE, count)} of {count}`.
- **Page-size selector:** if you later want 30/50/100, store `PAGE_SIZE` in state and reset to page 1 whenever it changes. The API allows `top` up to 1000.
- **Scroll to top** on page change for long lists.
- **Disable controls while `loading`** (already shown) to prevent rapid double-fetches.

## Checklist

- [ ] Send `top: 30` and `skip: (page-1)*30` in the `/query` body.
- [ ] Read `count` from the response for total pages.
- [ ] Reset to page 1 on any new search/filter change.
- [ ] Refetch on page change.
- [ ] Disable Prev on page 1, Next on last page.
