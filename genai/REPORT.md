# A MercadoLibre-Inspired Item Detail Prototype with a JSON-Backed REST API

**Technical test report — GenAI evaluation**

---

## Abstract

This report documents the design and implementation of a prototype item detail (product detail page, PDP) experience inspired by MercadoLibre, together with a supporting REST API. The system presents product imagery, title and description, price, payment methods, seller information, and ancillary details such as ratings and available stock. Persistence uses a local JSON file rather than a relational database, in accordance with the assignment constraints. The application is packaged as a single FastAPI process that serves both the API and a static HTML/CSS/JavaScript frontend. Automated tests cover the Python application layer at full statement coverage under `pytest-cov`, satisfying the requirement of at least 80% coverage. Checkout flows and recommendation modules are intentionally omitted as out of scope.

## 1. Introduction

Marketplace item pages concentrate heterogeneous information—media, commercial terms, seller reputation, and fulfillment promises—into a single decision surface for buyers. The GenAI evaluation asks candidates to reproduce that surface as a time-bounded prototype and to expose the underlying data through a documented REST API with robust error handling.

The objectives of this work were therefore fourfold: (1) deliver a responsive PDP that visually recalls MercadoLibre; (2) provide a primary endpoint that returns full product details; (3) persist catalog data without a real database; and (4) accompany the code with runnable instructions, design rationale, and automated tests meeting the coverage bar.

## 2. Requirements mapping

| Requirement | Realization in this prototype |
|-------------|-------------------------------|
| Product images | Thumbnail strip and main image with client-side switching |
| Title and description | Buy-box title; dedicated description panel |
| Price | Localized ARS formatting in the buy box |
| Payment methods | Dedicated panel with installment highlight |
| Seller information | Nickname, location, transaction count, official-store badge |
| Ratings, reviews, stock | Rating summary, short review blurb, available quantity |
| No recommendations / checkout | UI CTAs are non-mutating; no recs module |
| REST API for product details | `GET /api/items/{item_id}` |
| JSON/CSV persistence | `data/items.json` |
| Error handling, docs, ≥80% coverage | HTTP 404 on missing ids; `run.md` + this report; pytest coverage 100% on `app/` |

## 3. System architecture

The deployment unit is a single ASGI application:

```
Client (browser)
        │
        ├── GET /              → index.html
        ├── GET /static/*      → CSS / JS assets
        └── GET /api/items...  → JSON
                │
                ▼
           FastAPI app
                │
                ▼
        data/items.json  (Store)
```

Separating `/api/*` from static assets preserves a clean HTTP contract inspectable via OpenAPI (`/docs`), while co-locating UI and API on one origin avoids cross-origin configuration during local demonstration.

An application factory (`create_app`) accepts an optional data path so that tests can inject ephemeral JSON fixtures without mutating seed data.

## 4. Backend design

### 4.1 Persistence model

Catalog records are stored as a JSON array. On load, each element is validated with Pydantic models and indexed by `id` in memory. JSON was preferred to CSV because the domain object is inherently nested (seller, payment methods, shipping, attributes, and image lists). Flattening those structures into columnar form would complicate both validation and rendering.

The store exposes two read operations: list summaries for the catalog view, and fetch-by-id for the PDP. The prototype is read-only with respect to stock and purchases; write semantics were deferred to keep the submission focused on the required detail-fetch path.

### 4.2 API contract

Two endpoints support the UI:

- `GET /api/items` returns lightweight summaries (`id`, `title`, `price`, `currency`, `thumbnail`, `condition`).
- `GET /api/items/{item_id}` returns the full item document used by the detail page. This is the primary endpoint required by the brief.

Nested fields in the detail payload (`images`, `seller`, `payment_methods`, `shipping`, `rating`, `attributes`) mirror the sectional composition of a marketplace PDP and prevent the client from inventing structure absent from the API.

### 4.3 Error handling

Unknown identifiers raise a domain-specific not-found error that is translated to HTTP **404** with a descriptive `detail` string. A missing data file or a non-list JSON root fails during store initialization with explicit exceptions, preventing silent empty catalogs caused by misconfiguration. The frontend surfaces API error messages on the detail route and offers navigation back to the catalog.

## 5. Frontend design

### 5.1 Technology choice

The interface is implemented as static HTML, CSS, and vanilla JavaScript served by FastAPI. The assignment permits any frontend stack; this choice minimizes toolchain overhead (no Node.js or bundler) while still producing a responsive, MeLi-like page. Client routing uses URL hashes (`#/` and `#/item/{id}`) so navigation does not require server-side path rewriting.

### 5.2 Visual language

Styling follows recognizable MercadoLibre cues: a yellow header, gray canvas, white content panels, blue call-to-action and link colors, and green accents for free shipping and installment messaging. Copy is in Spanish to match the Argentine marketplace context suggested by the reference product in the brief. Desktop layout places the gallery and informational panels in a primary column and a sticky purchase panel on the right; below approximately 900px width, columns stack and the purchase panel becomes static.

### 5.3 Interaction scope

Image thumbnails update the main figure on click. Catalog cards link to detail hashes. Purchase buttons are present for visual completeness but do not invoke checkout logic, consistent with the stated exclusions.

## 6. Verification

Automated verification uses `pytest` with `pytest-cov`, configured to fail if coverage falls below 80%. Tests exercise listing and detail retrieval, not-found responses, HTML shell delivery at `/`, and store edge cases (absent file, invalid JSON root, empty catalog, and missing thumbnails). Measured coverage on the `app` package is **100%**.

Manual verification consists of starting the server per `run.md`, opening the UI, and confirming that the sample Galaxy A55–style listing (`MLA123456789`) renders images, price, payments, seller block, and stock/rating fields from the API.

## 7. Challenges and mitigations

**Scope versus fidelity.** A production MercadoLibre PDP includes substantial peripheral chrome. Under a time constraint, development prioritized the information types enumerated in the brief and a recognizable visual system, rather than exhaustive UI parity with the reference screenshot.

**Nested data without a database.** JSON preserved nested commercial and seller structures that CSV would flatten awkwardly. The corresponding limitation is that concurrent writes would require additional file-locking logic; the prototype therefore remains read-oriented.

**Coverage without a dual toolchain.** Introducing a separate JavaScript test stack would reintroduce Node dependencies. Concentrating automated tests on the FastAPI and store layers met the coverage requirement with a single Python environment while still exercising the HTTP surface used by the UI.

**Local integration friction.** Serving UI and API from the same host eliminated CORS configuration that commonly appears when a Vite (or similar) dev server proxies a separate backend.

**Media assets.** Remote image URLs keep the repository small. Offline reviewers may prefer vendored images; that remains a straightforward extension under `static/`.

## 8. Limitations and future work

Future iterations could vendor images locally, add constrained write operations (for example, stock decrements) still backed by JSON with locking, enlarge the seed catalog, and add a small set of end-to-end browser checks for gallery interaction and not-found handling.

## 9. Reproducibility

```bash
cd genai
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
pytest
```

Operational details are summarized in `run.md`. Source layout: `app/` (API and store), `data/items.json` (persistence), `static/` (frontend), `tests/` (automated suite).

## 10. Conclusion

The prototype satisfies the GenAI evaluation brief: a MercadoLibre-inspired, responsive item detail page backed by a JSON-persisted REST API with explicit error handling, runnable documentation, and test coverage above the mandated threshold. Architectural simplicity—one process, static UI, nested JSON documents—was chosen to maximize clarity and reliability within a constrained delivery window while preserving an explainable separation between presentation and data access.
