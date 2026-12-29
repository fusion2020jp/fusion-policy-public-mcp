#!/usr/bin/env python3
"""
Hardened standalone integrity and rights-isolation auditor for fusion_public_v21.db (v2.1.1).

Uses explicit VerificationError exceptions (NEVER Python `assert`, so `python -O` cannot disable checks).

Verifies:
  1. Exact sqlite_master object allowlist (no extra tables, views, triggers, or attached DBs).
  2. Exact column allowlist per table (no rel_path, no stance, no extra columns).
  3. SQLite integrity_check=ok, journal_mode=delete, freelist_count=0, no WAL/SHM/journal sidecars.
  4. Foreign key check + explicit LEFT JOIN orphan detection for pages, pages_fts, utterances, utterances_fts.
  5. Exact row-by-row content equality between pages <-> pages_fts and utterances <-> utterances_fts.
  6. Strict rights isolation: metadata_only documents have indexed_page_count=0 and 0 rows in pages/FTS/utterances.
  7. Row-by-row verification against data/rights_manifest.json (public_id, sha256, publication_level,
     source_url, terms_url, category, title, source_page_count, indexed_page_count).
  8. Format/URL/SHA-256 validity and zero local path leaks.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any


class VerificationError(RuntimeError):
    """Raised whenever any DB or manifest invariant fails."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise VerificationError(message)


PUBLIC_ID_RE = re.compile(r"^pub-[0-9a-f]{12}$")
UTT_ID_RE = re.compile(r"^utt-[1-9][0-9]*$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
HTTPS_URL_RE = re.compile(r"^https://[^\s]+$")

FORBIDDEN_METADATA_PATTERNS = (
    "C:\\Users\\",
    "c:\\users\\",
    "/Users/",
    "/home/",
    "file:///",
)

ALLOWED_TABLES = {
    "metadata",
    "documents",
    "pages",
    "utterances",
    "sqlite_sequence",
    "pages_fts",
    "pages_fts_data",
    "pages_fts_idx",
    "pages_fts_content",
    "pages_fts_docsize",
    "pages_fts_config",
    "utterances_fts",
    "utterances_fts_data",
    "utterances_fts_idx",
    "utterances_fts_content",
    "utterances_fts_docsize",
    "utterances_fts_config",
}

ALLOWED_INDEXES = {
    "idx_documents_public_id",
    "idx_documents_cat_date",
    "idx_documents_pub_level",
    "idx_pages_doc_page",
    "idx_utterances_doc",
    "idx_utterances_cat_date",
}

EXPECTED_DOC_COLS = [
    "id",
    "public_id",
    "category",
    "doc_type",
    "is_minutes",
    "title",
    "site_host_publisher",
    "document_author",
    "date_iso",
    "date_type",
    "meeting_date",
    "decision_date",
    "publication_date",
    "scheduled_date",
    "source_page_count",
    "indexed_page_count",
    "source_url",
    "portal_url",
    "fetched_at",
    "sha256",
    "byte_size",
    "publication_level",
    "terms_url",
    "license_type",
    "rights_reviewed_at",
    "permitted_scope",
]

EXPECTED_PAGE_COLS = ["id", "doc_id", "public_id", "page_num", "text"]

EXPECTED_UTT_COLS = [
    "id",
    "public_utt_id",
    "doc_id",
    "doc_public_id",
    "category",
    "date_iso",
    "meeting_date",
    "page_start",
    "page_end",
    "canonical_name",
    "affiliation",
    "text",
]


def audit_db(
    db_path: Path,
    manifest_path: Path | None = None,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    _require(db_path.exists(), f"Database not found: {db_path}")

    for suffix in ("-wal", "-shm", "-journal"):
        sidecar = Path(str(db_path) + suffix)
        _require(not sidecar.exists(), f"Forbidden SQLite sidecar file exists: {sidecar.name}")

    actual_sha = hashlib.sha256(db_path.read_bytes()).hexdigest().lower()
    if expected_sha256:
        _require(
            actual_sha == expected_sha256.strip().lower(),
            f"DB SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}",
        )

    conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        # 1. SQLite integrity, journal mode, freelist, attached DBs
        ic = conn.execute("PRAGMA integrity_check").fetchone()[0]
        _require(ic == "ok", f"SQLite integrity_check failed: {ic}")

        jm = str(conn.execute("PRAGMA journal_mode").fetchone()[0]).lower()
        _require(jm == "delete", f"Expected journal_mode=delete, got {jm}")

        freelist = int(conn.execute("PRAGMA freelist_count").fetchone()[0])
        _require(freelist == 0, f"Expected freelist_count=0 (VACUUM required), got {freelist}")

        dbs = [r[1] for r in conn.execute("PRAGMA database_list").fetchall()]
        _require(set(dbs) <= {"main", "temp"}, f"Unexpected attached DBs: {dbs}")

        # 2. Exact sqlite_master allowlist (no extra tables, no views, no triggers)
        objs = conn.execute("SELECT type, name FROM sqlite_master").fetchall()
        for obj in objs:
            otype, oname = obj["type"], obj["name"]
            if otype == "table":
                _require(oname in ALLOWED_TABLES, f"Unexpected table in DB: {oname}")
            elif otype == "index":
                _require(
                    oname in ALLOWED_INDEXES or oname.startswith("sqlite_autoindex_"),
                    f"Unexpected index in DB: {oname}",
                )
            else:
                raise VerificationError(f"Forbidden SQLite object type {otype!r}: {oname}")

        # 3. Exact column allowlist
        doc_cols = [r[1] for r in conn.execute("PRAGMA table_info(documents)")]
        page_cols = [r[1] for r in conn.execute("PRAGMA table_info(pages)")]
        utt_cols = [r[1] for r in conn.execute("PRAGMA table_info(utterances)")]
        _require(doc_cols == EXPECTED_DOC_COLS, f"documents columns mismatch: {doc_cols}")
        _require(page_cols == EXPECTED_PAGE_COLS, f"pages columns mismatch: {page_cols}")
        _require(utt_cols == EXPECTED_UTT_COLS, f"utterances columns mismatch: {utt_cols}")

        # 4. Foreign key check + explicit LEFT JOIN orphan checks (catches orphan rows even if counts match!)
        fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()
        _require(len(fk_violations) == 0, f"Foreign key violations found: {len(fk_violations)}")

        orphan_pages = conn.execute(
            """
            SELECT COUNT(*) FROM pages p
            LEFT JOIN documents d ON p.doc_id = d.id AND p.public_id = d.public_id
            WHERE d.id IS NULL
            """
        ).fetchone()[0]
        _require(orphan_pages == 0, f"Found {orphan_pages} orphan or mismatched-public_id rows in pages!")

        orphan_pages_fts = conn.execute(
            """
            SELECT COUNT(*) FROM pages_fts f
            LEFT JOIN documents d ON f.public_id = d.public_id
            WHERE d.id IS NULL
            """
        ).fetchone()[0]
        _require(orphan_pages_fts == 0, f"Found {orphan_pages_fts} orphan rows in pages_fts!")

        orphan_utts = conn.execute(
            """
            SELECT COUNT(*) FROM utterances u
            LEFT JOIN documents d ON u.doc_id = d.id AND u.doc_public_id = d.public_id
            WHERE d.id IS NULL
            """
        ).fetchone()[0]
        _require(orphan_utts == 0, f"Found {orphan_utts} orphan or mismatched-public_id rows in utterances!")

        orphan_utts_fts = conn.execute(
            """
            SELECT COUNT(*) FROM utterances_fts f
            LEFT JOIN utterances u ON f.public_utt_id = u.public_utt_id AND f.doc_public_id = u.doc_public_id
            WHERE u.id IS NULL
            """
        ).fetchone()[0]
        _require(orphan_utts_fts == 0, f"Found {orphan_utts_fts} orphan rows in utterances_fts!")

        # 5. Strict rights isolation: metadata_only must have ZERO pages, ZERO FTS, ZERO utterances
        non_full_pages = conn.execute(
            """
            SELECT COUNT(*) FROM pages p
            JOIN documents d ON p.doc_id = d.id
            WHERE d.publication_level != 'full_text'
            """
        ).fetchone()[0]
        _require(non_full_pages == 0, f"Found {non_full_pages} pages belonging to non-full_text docs!")

        non_full_fts = conn.execute(
            """
            SELECT COUNT(*) FROM pages_fts f
            JOIN documents d ON f.public_id = d.public_id
            WHERE d.publication_level != 'full_text'
            """
        ).fetchone()[0]
        _require(non_full_fts == 0, f"Found {non_full_fts} pages_fts rows belonging to non-full_text docs!")

        non_full_utts = conn.execute(
            """
            SELECT COUNT(*) FROM utterances u
            JOIN documents d ON u.doc_id = d.id
            WHERE d.publication_level != 'full_text'
            """
        ).fetchone()[0]
        _require(non_full_utts == 0, f"Found {non_full_utts} utterances belonging to non-full_text docs!")

        bad_meta_idx_cnt = conn.execute(
            "SELECT COUNT(*) FROM documents WHERE publication_level = 'metadata_only' AND indexed_page_count != 0"
        ).fetchone()[0]
        _require(bad_meta_idx_cnt == 0, f"Found {bad_meta_idx_cnt} metadata_only docs with indexed_page_count != 0!")

        # 6. Exact row-by-row content parity: pages <-> pages_fts and utterances <-> utterances_fts
        pages_rows = conn.execute(
            "SELECT public_id, page_num, text FROM pages ORDER BY public_id ASC, page_num ASC"
        ).fetchall()
        fts_pages_rows = conn.execute(
            "SELECT public_id, CAST(page_num AS INTEGER) AS page_num, text FROM pages_fts ORDER BY public_id ASC, CAST(page_num AS INTEGER) ASC"
        ).fetchall()
        _require(
            len(pages_rows) == len(fts_pages_rows),
            f"Row count mismatch: pages={len(pages_rows)} vs pages_fts={len(fts_pages_rows)}",
        )
        for pr, fr in zip(pages_rows, fts_pages_rows):
            _require(
                pr["public_id"] == fr["public_id"]
                and pr["page_num"] == fr["page_num"]
                and pr["text"] == fr["text"],
                f"Content mismatch between pages and pages_fts at {pr['public_id']}:p{pr['page_num']}",
            )

        utt_rows = conn.execute(
            "SELECT public_utt_id, doc_public_id, canonical_name, text FROM utterances ORDER BY public_utt_id ASC"
        ).fetchall()
        fts_utt_rows = conn.execute(
            "SELECT public_utt_id, doc_public_id, canonical_name, text FROM utterances_fts ORDER BY public_utt_id ASC"
        ).fetchall()
        _require(
            len(utt_rows) == len(fts_utt_rows),
            f"Row count mismatch: utterances={len(utt_rows)} vs utterances_fts={len(fts_utt_rows)}",
        )
        for ur, fur in zip(utt_rows, fts_utt_rows):
            _require(UTT_ID_RE.match(ur["public_utt_id"]) is not None, f"Invalid public_utt_id: {ur['public_utt_id']}")
            _require(
                ur["public_utt_id"] == fur["public_utt_id"]
                and ur["doc_public_id"] == fur["doc_public_id"]
                and ur["canonical_name"] == fur["canonical_name"]
                and ur["text"] == fur["text"],
                f"Content mismatch between utterances and utterances_fts at {ur['public_utt_id']}",
            )

        # 7. Per-document field integrity, indexed_page_count match, URL/SHA-256 check, zero path leaks
        page_counts_by_doc = dict(
            conn.execute("SELECT doc_id, COUNT(*) FROM pages GROUP BY doc_id").fetchall()
        )
        db_docs_by_pub_id: dict[str, sqlite3.Row] = {}
        for r in conn.execute("SELECT * FROM documents"):
            pid = r["public_id"]
            _require(PUBLIC_ID_RE.match(pid) is not None, f"Invalid public_id: {pid}")
            _require(SHA256_RE.match(r["sha256"]) is not None, f"Invalid sha256 for {pid}")
            _require(HTTPS_URL_RE.match(r["source_url"] or "") is not None, f"Invalid or missing source_url for {pid}")
            _require(HTTPS_URL_RE.match(r["terms_url"] or "") is not None, f"Invalid or missing terms_url for {pid}")
            _require(r["publication_level"] in ("full_text", "metadata_only"), f"Invalid publication_level for {pid}")
            actual_p = page_counts_by_doc.get(r["id"], 0)
            _require(
                actual_p == r["indexed_page_count"],
                f"indexed_page_count mismatch for {pid}: column={r['indexed_page_count']} actual={actual_p}",
            )
            blob = " ".join(str(r[k] or "") for k in r.keys())
            for pat in FORBIDDEN_METADATA_PATTERNS:
                _require(pat not in blob, f"Forbidden path pattern {pat!r} found in document {pid}")
            db_docs_by_pub_id[pid] = r

        # 8. Row-by-row verification against public rights_manifest.json (if provided)
        if manifest_path is not None:
            _require(manifest_path.exists(), f"Manifest not found: {manifest_path}")
            mraw = manifest_path.read_text(encoding="utf-8")
            for pat in FORBIDDEN_METADATA_PATTERNS:
                _require(pat not in mraw, f"Forbidden path pattern {pat!r} found in manifest!")
            mdata = json.loads(mraw)
            mdocs = mdata.get("documents", [])
            _require(
                len(mdocs) == len(db_docs_by_pub_id),
                f"Manifest doc count ({len(mdocs)}) != DB doc count ({len(db_docs_by_pub_id)})",
            )
            seen_manifest_ids: set[str] = set()
            for entry in mdocs:
                pid = entry["public_id"]
                _require(pid not in seen_manifest_ids, f"Duplicate public_id in manifest: {pid}")
                seen_manifest_ids.add(pid)
                _require(
                    entry["publication_level"] in ("full_text", "metadata_only"),
                    f"Manifest must not include non-public level {entry['publication_level']!r} ({pid})",
                )
                _require(pid in db_docs_by_pub_id, f"Manifest public_id missing from DB: {pid}")
                db_row = db_docs_by_pub_id[pid]
                for field in (
                    "category",
                    "title",
                    "site_host_publisher",
                    "document_author",
                    "doc_type",
                    "source_page_count",
                    "indexed_page_count",
                    "source_url",
                    "sha256",
                    "byte_size",
                    "publication_level",
                    "terms_url",
                    "license_type",
                    "rights_reviewed_at",
                    "permitted_scope",
                ):
                    _require(
                        entry[field] == db_row[field],
                        f"Manifest/DB mismatch on {pid}.{field}: manifest={entry[field]!r} db={db_row[field]!r}",
                    )

        full_docs = sum(1 for r in db_docs_by_pub_id.values() if r["publication_level"] == "full_text")
        meta_docs = sum(1 for r in db_docs_by_pub_id.values() if r["publication_level"] == "metadata_only")

        cats = [
            dict(r)
            for r in conn.execute(
                """
                SELECT category,
                       COUNT(*) AS total_docs,
                       SUM(CASE WHEN publication_level='full_text' THEN 1 ELSE 0 END) AS full_text_docs,
                       SUM(CASE WHEN publication_level='metadata_only' THEN 1 ELSE 0 END) AS metadata_only_docs,
                       SUM(indexed_page_count) AS indexed_pages
                FROM documents
                GROUP BY category
                ORDER BY total_docs DESC, category ASC
                """
            ).fetchall()
        ]

        return {
            "status": "PASS",
            "db_sha256": actual_sha,
            "db_bytes": db_path.stat().st_size,
            "full_text_documents": full_docs,
            "metadata_only_documents": meta_docs,
            "total_documents": full_docs + meta_docs,
            "full_text_indexed_pages": len(pages_rows),
            "utterances": len(utt_rows),
            "categories": cats,
        }
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Hardened auditor for fusion_public_v21.db.")
    parser.add_argument("--db", required=True, type=Path, help="Path to SQLite DB")
    parser.add_argument("--manifest", type=Path, default=None, help="Optional path to rights_manifest.json")
    parser.add_argument("--expected-sha256", type=str, default=None, help="Optional expected DB SHA-256")
    args = parser.parse_args()
    try:
        result = audit_db(args.db, args.manifest, args.expected_sha256)
    except VerificationError as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, ensure_ascii=False, indent=2), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
