# BharatIQ — Indian Equity Research & Analytics Platform

BharatIQ is a production-grade financial analytics API and interactive research dashboard built for Indian equity markets (NSE/BSE). It combines domain-aware financial ratio modeling, Redis-cached peer comparisons and stock screening, JWT-authenticated personal watchlists, and a SEBI-compliant Structured-RAG AI Financial Analyst.

---

## Key Features

* **Domain-Aware Financial Modeling (`general` vs. `banking`):** Automatically separates corporate accounting (ROE, ROCE, Operating Margin, Net Profit Margin, Debt-to-Equity) from banking metrics (NIM, GNPA, NNPA, CASA Ratio, CAR) and prevents invalid cross-domain peer comparisons (`422 Unprocessable Entity`).
* **Idempotent Data Ingestion & Automatic Cache Invalidation:** Atomic PostgreSQL upserts (`INSERT ... ON CONFLICT DO UPDATE`) ingest annual and quarterly filings without duplicates while automatically purging stale Redis analytics entries.
* **High-Speed Redis 7 Caching:** Async TTL caching accelerates peer comparisons and multi-filter stock screening with graceful fallback if Redis is unavailable.
* **SEBI-Compliant Structured-RAG AI Analyst:** Grounds Google Gemini responses strictly in verified database figures, enforces pre-flight guardrails blocking buy/sell/hold recommendations or price targets, and includes a deterministic offline fallback provider.
* **Modern JWT Auth & Personal Watchlists:** Stateless `HS256` JWT authentication (`pyjwt`) with memory-hard Argon2 password hashing (`pwdlib`) and user-scoped watchlists enforced by PostgreSQL composite uniqueness and `ON DELETE CASCADE`.
* **Interactive Research Dashboard:** Zero-build TailwindCSS frontend served directly by FastAPI at `/` for searching equities, inspecting 5-year ratios, comparing peers, querying the AI Analyst, and managing watchlists.

---

## System Architecture

```text
+-------------------------------------------------------------------+
|                   Browser Dashboard (/) & /docs                   |
+---------------------------------+---------------------------------+
                                  | HTTP / REST (JSON + OAuth2)
                                  v
+-------------------------------------------------------------------+
|                        FastAPI Application                        |
|  +-------------+  +--------------+  +------------+  +----------+  |
|  |  Companies  |  |  Financials  |  | Analytics  |  |   Auth   |  |
|  | & Ingestion |  | & Calculator |  | & Screener |  |& Watchlst|  |
|  +------+------+  +------+-------+  +-----+------+  +----+-----+  |
|         |                |                |              |        |
|         |                |     +----------+---+          |        |
|         |                |     | AI Analyst   |          |        |
|         |                |     | (Guardrails) |          |        |
|         |                |     +--+--------+--+          |        |
+---------+----------------+--------+--------+-------------+--------+
          |                |        |        |             |
          v                v        v        |             v
+-------------------------------------+      |    +-----------------+
|     PostgreSQL 16 (AsyncPG +        |      |    |    Redis 7      |
|     SQLAlchemy 2.0 + Alembic)       |      |    | (TTL Cache)     |
+-------------------------------------+      |    +-----------------+
                                             v
                                 +-----------------------+
                                 | Google Gemini API     |
                                 | (Structured Context)  |
                                 +-----------------------+