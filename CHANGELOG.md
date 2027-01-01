# Changelog

## [2.7.0] - 2027-01-02 (r3 public remote)
- Added 7 public-funding tables only: 25 awards, 22 organizations, 15 sources, 7 coverage records.
- Preserved the 756 documents, 7,181 pages, 2,957 utterances and 500 definitions/index terms. Kept market announcements and investment data out of the public service.
- 14 read-only tools; existing quota gates and endpoint URLs retained.
- Production D1 exact new-row verification and both HTTP endpoint smoke tests passed. Published remote and local source snapshots and funding source/coverage manifest. Self-host ZIP attached and SHA-256 verified. AI client UI confirmation pending.

## [2.6.1] - 2027-01-02 (Public remote / local self-host data sync)

- Removed 6 market_announcements metadata-only records; 756 documents, 7,181 pages, 2,957 utterances and 500 glossary terms.
- Updated data/ to match public remote; preserved earlier v2.1.3 release.
- Prepared Python/SQLite self-host v2.6.1 with loopback-only HTTP and updated common data; local tests passed (D1-only test skipped). DB-containing release ZIP not yet attached.
- Gemini compatibility endpoint and Colab notebook documented; remote hosting settings unchanged.

## [2.1.3] - 2026-12-30 (Self-hosted preview)

- Removed provider-specific deployment instructions and corrected privacy notices for self-hosting.
- HTTP defaults to loopback. Database and retrieval logic are unchanged.

## [2.1.2] - 2026-12-30 (Code-only release candidate)

- Fixed cross-bucket search limit overflow when limit=3.
- Added synthetic regression tests for all limits 1–25 and missing buckets.
- Documented self-hosting and loopback-only local startup; live hosting remains deferred. The database schema and rights manifest remain v2.1.1.

## [2.1.1] - 2026-12-29 (Release Candidate — Post-Audit P0/P1 Remediation)

### P0 Fixes
- **Rights & Manifest Governance**: Updated all `.go.jp` `terms_url` entries to current official agency terms pages + PDL 1.0 canonical reference; separated `site_host_publisher` and `document_author`; separated `source_page_count` and `indexed_page_count`; excluded all 11 unconfirmed-URL records from the v2.1.1 initial public release (0 unconfirmed URLs included); removed all `exclude` rows from public `data/rights_manifest.json` and `.csv`; added explicit extraction/editing attribution notices.
- **OpenAI MCP `search` / `fetch` JSON & `structuredContent`**: Removed mid-JSON string truncation; `fetch` now truncates only the `text` field with `truncated`, `original_char_length`, `returned_char_length`, and `page_range`; both `search` and `fetch` return MCP `structuredContent` alongside valid JSON in `content[0].text`; balanced cross-bucket recall in `search` across pages, utterances, and `metadata_only` titles; normalized `url` field to real URLs or `""` (never `"未確認"`); added `d.publication_level = 'full_text'` join guard in `get_timeline`.
- **Hardened DB Isolation Auditor (`scripts/verify_public_db.py`)**: Replaced `assert` with explicit `VerificationError` exceptions (safe under `python -O`); added strict `sqlite_master` object and column allowlists, `PRAGMA foreign_key_check` + explicit `LEFT JOIN` orphan checks, row-by-row `pages`/`utterances` <-> FTS content equality, row-by-row manifest verification, `freelist_count == 0` check, public `data/schema.sql`, and mandatory production startup checksum + schema verification (`REQUIRE_DB_CHECKSUM=1`).

### P1 Fixes
- **Strict Parameter & Date Validation**: `validate_tool_args` now explicitly rejects `null` for all non-nullable parameters; added real calendar date validation (rejects `2026-99-99`, `2026-02-30`) and `date_from <= date_to` enforcement.
- **Streamable HTTP 2025-06-18 & Transport Hardening**: Enforced single JSON-RPC message under `2025-06-18` (rejects batches with 400; allows legacy batch only when client declares `2025-03-26` or `2024-11-05`); production-strict explicit Origin allowlist (`ALLOW_LOCALHOST_ORIGIN=0` default); `Connection: close` on early unconsumed-body 4xx responses, `411 Length Required` on missing/chunked `Content-Length`, and `10.0s` socket read timeout.
- **Annotations & Policy Alignment**: Documented `openWorldHint` evaluation (`MCP_OPEN_WORLD_HINT` configurable); updated `/privacy` and `/terms` to distinguish application vs. hosting platform logs and document operator/contact placeholders pending public launch.

## [2.1.0] - 2026-12-28 (Initial Release Candidate)
- Initial rights-separated public release candidate derived from v2.0.0.
