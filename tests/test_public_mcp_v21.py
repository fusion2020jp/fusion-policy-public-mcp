#!/usr/bin/env python3
"""
Comprehensive unittest suite for Fusion Policy Public MCP v2.1.1.

Structured into two independent suites:
  1. TestStandaloneUnitAndNegativeDB:
     Runs with ZERO external DB dependency (builds temporary synthetic DBs from data/schema.sql).
     Executes cleanly even in code-only audit environments! Covers all P0/P1 regressions and
     5 synthetic negative DB tests for verify_public_db.py.
  2. TestLivePublicDBv21:
     Runs full end-to-end tests against the real audited fusion_public_v21.db + rights_manifest.json.

Run with:
  FUSION_PUBLIC_DB=/path/to/fusion_public_v21.db python -O -m unittest discover -s tests -v
"""

from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

RC_ROOT = Path(__file__).resolve().parent.parent
HTTP_SERVER = RC_ROOT / "http_server.py"
MANIFEST_JSON = RC_ROOT / "data" / "rights_manifest.json"
SCHEMA_SQL = RC_ROOT / "data" / "schema.sql"
sys.path.insert(0, str(RC_ROOT))
sys.path.insert(0, str(RC_ROOT / "scripts"))

import fusion_public_mcp as mcp  # noqa: E402
import verify_public_db  # noqa: E402


def resolve_db_path() -> Path:
    env_p = os.environ.get("FUSION_PUBLIC_DB", "").strip()
    if env_p:
        return Path(env_p)
    local_candidate = RC_ROOT.parent / "local_private" / "fusion_public_v21.db"
    if local_candidate.exists():
        return local_candidate
    return RC_ROOT / "data" / "fusion_public_v21.db"


def http_req(
    url: str,
    method: str = "GET",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 10.0,
) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def mcp_post(
    base_url: str,
    payload: Any,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], Any]:
    hdrs = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if headers:
        hdrs.update(headers)
    raw_body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    status, resp_hdrs, raw = http_req(f"{base_url}/mcp", method="POST", body=raw_body, headers=hdrs)
    if not raw:
        return status, resp_hdrs, None
    ct = resp_hdrs.get("Content-Type", "")
    if "application/json" in ct:
        return status, resp_hdrs, json.loads(raw.decode("utf-8"))
    return status, resp_hdrs, raw.decode("utf-8")


def _build_synthetic_db(db_path: Path, manifest_path: Path, long_body_len: int = 40_000) -> dict[str, str]:
    """Build a valid minimal v2.1.1 synthetic DB + manifest for standalone & negative testing."""
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA journal_mode=DELETE;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))

    sha1 = "a" * 64
    sha2 = "b" * 64
    pid1 = f"pub-{sha1[:12]}"
    pid2 = f"pub-{sha2[:12]}"

    # Doc 1: full_text with 5 pages (page 1 has 40,000 chars to test JSON-safe truncation)
    conn.execute(
        """
        INSERT INTO documents (
            public_id, category, doc_type, is_minutes, title, site_host_publisher, document_author,
            date_iso, date_type, source_page_count, indexed_page_count,
            source_url, sha256, byte_size, publication_level, terms_url, license_type,
            rights_reviewed_at, permitted_scope
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            pid1, "cabinet_decisions", "pdf", 0, "合成テスト政府資料 発電実証",
            "内閣府 (Cabinet Office, Japan)", "内閣府（事務局・省庁公表資料）",
            "2025-06-01", "decision_date", 5, 5,
            "https://www8.cao.go.jp/example.pdf", sha1, 12345, "full_text",
            "https://www.cao.go.jp/notice/rule.html", "PDL1.0",
            "2026-12-29", "extracted_text_with_attribution",
        ),
    )
    doc1_id = conn.execute("SELECT id FROM documents WHERE public_id = ?", (pid1,)).fetchone()[0]

    for pnum in range(1, 6):
        txt = ("発電実証テスト本文" + ("X" * long_body_len)) if pnum == 1 else f"発電実証 ページ{pnum} 本文"
        conn.execute("INSERT INTO pages (doc_id, public_id, page_num, text) VALUES (?, ?, ?, ?)", (doc1_id, pid1, pnum, txt))
        conn.execute(
            "INSERT INTO pages_fts (public_id, category, date_iso, page_num, text) VALUES (?, ?, ?, ?, ?)",
            (pid1, "cabinet_decisions", "2025-06-01", pnum, txt),
        )

    conn.execute(
        """
        INSERT INTO utterances (
            public_utt_id, doc_id, doc_public_id, category, date_iso, meeting_date,
            page_start, page_end, canonical_name, affiliation, text
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        ("utt-1", doc1_id, pid1, "cabinet_decisions", "2025-06-01", "2025-06-01", 1, 1, "テスト委員", "テスト大学", "発電実証に関する発言テスト"),
    )
    conn.execute(
        "INSERT INTO utterances_fts (public_utt_id, doc_public_id, date_iso, canonical_name, text) VALUES (?, ?, ?, ?, ?)",
        ("utt-1", pid1, "2025-06-01", "テスト委員", "発電実証に関する発言テスト"),
    )

    # Doc 2: metadata_only (0 indexed pages, 0 FTS)
    conn.execute(
        """
        INSERT INTO documents (
            public_id, category, doc_type, is_minutes, title, site_host_publisher, document_author,
            date_iso, date_type, source_page_count, indexed_page_count,
            source_url, sha256, byte_size, publication_level, terms_url, license_type,
            rights_reviewed_at, permitted_scope
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            pid2, "market_announcements", "html", 0, "合成テスト民間発表 発電実証",
            "民間企業テスト", "民間企業テスト",
            "2025-06-02", "publication_date", 1, 0,
            "https://example.com/press.html", sha2, 5000, "metadata_only",
            "https://example.com/terms", "著作権留保",
            "2026-12-29", "metadata_citation_only",
        ),
    )

    conn.commit()
    conn.execute("VACUUM;")
    conn.close()

    manifest = {
        "schema_version": "2.1.1",
        "documents": [
            {
                "public_id": pid1, "category": "cabinet_decisions", "title": "合成テスト政府資料 発電実証",
                "site_host_publisher": "内閣府 (Cabinet Office, Japan)", "document_author": "内閣府（事務局・省庁公表資料）",
                "doc_type": "pdf", "source_page_count": 5, "indexed_page_count": 5,
                "source_url": "https://www8.cao.go.jp/example.pdf", "sha256": sha1, "byte_size": 12345,
                "publication_level": "full_text", "terms_url": "https://www.cao.go.jp/notice/rule.html",
                "license_type": "PDL1.0", "rights_reviewed_at": "2026-12-29", "permitted_scope": "extracted_text_with_attribution",
            },
            {
                "public_id": pid2, "category": "market_announcements", "title": "合成テスト民間発表 発電実証",
                "site_host_publisher": "民間企業テスト", "document_author": "民間企業テスト",
                "doc_type": "html", "source_page_count": 1, "indexed_page_count": 0,
                "source_url": "https://example.com/press.html", "sha256": sha2, "byte_size": 5000,
                "publication_level": "metadata_only", "terms_url": "https://example.com/terms",
                "license_type": "著作権留保", "rights_reviewed_at": "2026-12-29", "permitted_scope": "metadata_citation_only",
            },
        ],
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"pid1": pid1, "pid2": pid2, "sha": hashlib.sha256(db_path.read_bytes()).hexdigest()}


class TestStandaloneUnitAndNegativeDB(unittest.TestCase):
    """Zero-dependency P0/P1 regression & synthetic negative-DB suite (always runs, no 76MB DB needed)."""

    tmpdir: tempfile.TemporaryDirectory[str]
    syn_db: Path
    syn_manifest: Path
    syn_info: dict[str, str]
    proc: subprocess.Popen[bytes]
    base_url: str
    port: int = 18831

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmpdir = tempfile.TemporaryDirectory()
        root = Path(cls.tmpdir.name)
        cls.syn_db = root / "synthetic_v211.db"
        cls.syn_manifest = root / "synthetic_manifest.json"
        cls.syn_info = _build_synthetic_db(cls.syn_db, cls.syn_manifest, long_body_len=40_000)

        cls.base_url = f"http://127.0.0.1:{cls.port}"
        env = os.environ.copy()
        env["HOST"] = "127.0.0.1"
        env["PORT"] = str(cls.port)
        env["FUSION_PUBLIC_DB"] = str(cls.syn_db)
        env["EXPECTED_DB_SHA256"] = cls.syn_info["sha"]
        env["REQUIRE_DB_CHECKSUM"] = "1"
        env["ALLOW_LOCALHOST_ORIGIN"] = "0"

        cls.proc = subprocess.Popen([sys.executable, str(HTTP_SERVER)], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for _ in range(40):
            try:
                st, _, _ = http_req(f"{cls.base_url}/health")
                if st == 200:
                    return
            except Exception:
                time.sleep(0.15)
        cls.proc.terminate()
        raise RuntimeError("Synthetic v2.1.1 HTTP server failed to start")

    @classmethod
    def tearDownClass(cls) -> None:
        if getattr(cls, "proc", None):
            cls.proc.terminate()
            try:
                cls.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.proc.kill()
            if cls.proc.stdout:
                cls.proc.stdout.close()
            if cls.proc.stderr:
                cls.proc.stderr.close()
        cls.tmpdir.cleanup()

    def test_s01_p0_2_fetch_40k_chars_stays_valid_json_with_structured_content(self) -> None:
        """P0-2: 40,000-char synthetic page must NOT break JSON; must return valid JSON + structuredContent."""
        st, _, resp = mcp_post(
            self.base_url,
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "fetch", "arguments": {"id": f"{self.syn_info['pid1']}:p1"}}},
        )
        self.assertEqual(st, 200)
        res = resp["result"]
        self.assertFalse(res["isError"])
        # Valid JSON in content[0].text
        parsed = json.loads(res["content"][0]["text"])
        # Identical structuredContent
        self.assertEqual(res["structuredContent"], parsed)
        self.assertIs(parsed["truncated"], True)
        self.assertGreater(parsed["original_char_length"], 40_000)
        self.assertEqual(parsed["returned_char_length"], mcp.MAX_FETCH_TEXT_CHARS)
        self.assertEqual(parsed["page_range"], "p.1/5")
        self.assertTrue(parsed["url"].startswith("https://"))
        self.assertIn("source_attribution", parsed)

    def test_s02_p0_2_search_cross_bucket_guarantees_utterances_and_metadata_only(self) -> None:
        """P0-2: Even when pages (5) >= limit (4), search must include utterances and metadata_only."""
        st, _, resp = mcp_post(
            self.base_url,
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "search", "arguments": {"query": "発電実証", "limit": 4}}},
        )
        self.assertEqual(st, 200)
        res = resp["result"]
        parsed = json.loads(res["content"][0]["text"])
        self.assertEqual(res["structuredContent"], parsed)
        source_types = {item["source_type"] for item in parsed["results"]}
        self.assertIn("document_page", source_types)
        self.assertIn("meeting_utterance", source_types)
        self.assertIn("catalog_metadata_only", source_types)

    def test_s02b_search_limit_and_missing_buckets(self) -> None:
        """Exercise the real search merge with multiple utterances and each bucket combination."""
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "synthetic.db"
            manifest = Path(tmp) / "manifest.json"
            _build_synthetic_db(db, manifest, long_body_len=100)
            conn = sqlite3.connect(str(db))
            try:
                conn.execute("""INSERT INTO utterances
                    (public_utt_id, doc_id, doc_public_id, category, date_iso, meeting_date,
                     page_start, page_end, canonical_name, affiliation, text)
                    SELECT 'utt-2', doc_id, doc_public_id, category, date_iso, meeting_date,
                     page_start, page_end, canonical_name, affiliation, text FROM utterances
                    WHERE public_utt_id='utt-1'""")
                conn.commit()
            finally:
                conn.close()
            from unittest.mock import patch
            def open_db():
                c = sqlite3.connect(str(db))
                c.row_factory = sqlite3.Row
                import unicodedata
                c.create_function("nfkc", 1, lambda v: unicodedata.normalize("NFKC", v or ""))
                return c
            with patch.object(mcp, "get_conn", side_effect=open_db):
                for query in ("発電実証", "テスト委員", "民間発表", "ページ", "存在しない"):
                    for limit in range(1, 26):
                        with self.subTest(query=query, limit=limit):
                            result = mcp.tool_search({"query": query, "limit": limit})
                            self.assertLessEqual(len(result["results"]), limit)
                            self.assertEqual(len(result["results"]), min(limit, sum(result["bucket_hits"].values())))
                            if query == "発電実証" and limit >= 3:
                                self.assertEqual({r["source_type"] for r in result["results"]},
                                    {"document_page", "meeting_utterance", "catalog_metadata_only"})

    def test_s03_p1_5_null_arguments_and_invalid_calendar_dates_rejected(self) -> None:
        """P1-5: Optional null params, 2026-99-99, 2026-02-30, and date_from > date_to must all be rejected."""
        null_cases = [
            ("search", {"query": "発電", "limit": None}),
            ("search", {"query": None}),
            ("get_document_page", {"public_id": self.syn_info["pid1"], "page_start": None}),
        ]
        for tool_name, args in null_cases:
            st, _, resp = mcp_post(
                self.base_url,
                {"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": tool_name, "arguments": args}},
            )
            self.assertEqual(st, 200)
            self.assertEqual(resp["error"]["code"], -32602, f"Null param not rejected: {tool_name}({args})")

        bad_date_cases = [
            {"query": "発電", "date_from": "2026-99-99"},
            {"query": "発電", "date_to": "2026-02-30"},
            {"query": "発電", "date_from": "2026-05-01", "date_to": "2025-01-01"},
        ]
        for args in bad_date_cases:
            st, _, resp = mcp_post(
                self.base_url,
                {"jsonrpc": "2.0", "id": 11, "method": "tools/call", "params": {"name": "search_documents", "arguments": args}},
            )
            self.assertEqual(st, 200)
            self.assertTrue(resp["result"]["isError"], f"Invalid date not rejected: {args}")

    def test_s04_p1_6_batch_version_policy_strict_origin_and_connection_close(self) -> None:
        """P1-6: Batch rejected on 2025-06-18, allowed on 2025-03-26; localhost Origin rejected in prod; early 413 closes conn."""
        batch = [{"jsonrpc": "2.0", "id": 1, "method": "ping"}]
        # 2025-06-18 (and default) -> 400
        st, _, resp = mcp_post(self.base_url, batch, headers={"MCP-Protocol-Version": "2025-06-18"})
        self.assertEqual(st, 400)
        self.assertEqual(resp["error"]["code"], -32600)

        # Legacy 2025-03-26 -> 200
        st, _, resp = mcp_post(self.base_url, batch, headers={"MCP-Protocol-Version": "2025-03-26"})
        self.assertEqual(st, 200)
        self.assertEqual(resp, [{"jsonrpc": "2.0", "id": 1, "result": {}}])

        # Production strict Origin: localhost and Host-match MUST be rejected (403 + Connection: close)
        for origin in ("http://localhost:3000", f"http://127.0.0.1:{self.port}", "https://evil.example.com"):
            st, hdrs, _ = mcp_post(self.base_url, {"jsonrpc": "2.0", "id": 1, "method": "ping"}, headers={"Origin": origin})
            self.assertEqual(st, 403, f"Origin should be rejected in prod mode: {origin}")
            self.assertEqual(hdrs.get("Connection", "").lower(), "close")

        # Early 413 must send Connection: close
        big = b'{"jsonrpc":"2.0","id":1,"method":"ping","pad":"' + (b"A" * 70_000) + b'"}'
        st, hdrs, _ = mcp_post(self.base_url, big)
        self.assertEqual(st, 413)
        self.assertEqual(hdrs.get("Connection", "").lower(), "close")

    def test_s05_p0_3_production_startup_requires_expected_checksum(self) -> None:
        """P0-3: Without EXPECTED_DB_SHA256 in default prod mode, server must refuse to start."""
        env = os.environ.copy()
        env["FUSION_PUBLIC_DB"] = str(self.syn_db)
        env["REQUIRE_DB_CHECKSUM"] = "1"
        env.pop("EXPECTED_DB_SHA256", None)
        res = subprocess.run([sys.executable, str(HTTP_SERVER)], env=env, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(res.returncode, 0)

    def test_s06_p0_3_negative_db_audits_all_5_must_fail(self) -> None:
        """P0-3: Synthetic negative DB suite — orphan, metadata_only text, FTS diff, manifest swap, hidden table MUST FAIL."""
        # Baseline clean synthetic DB passes
        ok = verify_public_db.audit_db(self.syn_db, self.syn_manifest)
        self.assertEqual(ok["status"], "PASS")

        def _clone(name: str) -> Path:
            dst = Path(self.tmpdir.name) / name
            shutil.copy2(self.syn_db, dst)
            return dst

        # Negative 1: Orphan page + orphan FTS + orphan utterance (with matching counts!)
        db1 = _clone("neg_orphan.db")
        c = sqlite3.connect(str(db1))
        c.execute("PRAGMA foreign_keys=OFF;")
        c.execute("INSERT INTO pages (doc_id, public_id, page_num, text) VALUES (9999, 'pub-deadbeef0000', 1, 'orphan')")
        c.execute("INSERT INTO pages_fts (public_id, category, date_iso, page_num, text) VALUES ('pub-deadbeef0000', 'cabinet_decisions', '2025-01-01', 1, 'orphan')")
        c.execute("INSERT INTO utterances (public_utt_id, doc_id, doc_public_id, category, date_iso, meeting_date, page_start, page_end, canonical_name, affiliation, text) VALUES ('utt-9999', 9999, 'pub-deadbeef0000', 'cabinet_decisions', '2025-01-01', '2025-01-01', 1, 1, 'X', 'Y', 'orphan')")
        c.execute("INSERT INTO utterances_fts (public_utt_id, doc_public_id, date_iso, canonical_name, text) VALUES ('utt-9999', 'pub-deadbeef0000', '2025-01-01', 'X', 'orphan')")
        c.commit(); c.execute("VACUUM;"); c.close()
        with self.assertRaises(verify_public_db.VerificationError):
            verify_public_db.audit_db(db1, self.syn_manifest)

        # Negative 2: metadata_only doc has injected page & FTS
        db2 = _clone("neg_meta_leak.db")
        c = sqlite3.connect(str(db2))
        doc2_id = c.execute("SELECT id FROM documents WHERE public_id = ?", (self.syn_info["pid2"],)).fetchone()[0]
        c.execute("INSERT INTO pages (doc_id, public_id, page_num, text) VALUES (?, ?, 1, 'leaked')", (doc2_id, self.syn_info["pid2"]))
        c.execute("INSERT INTO pages_fts (public_id, category, date_iso, page_num, text) VALUES (?, 'market_announcements', '2025-06-02', 1, 'leaked')", (self.syn_info["pid2"],))
        c.commit(); c.execute("VACUUM;"); c.close()
        with self.assertRaises(verify_public_db.VerificationError):
            verify_public_db.audit_db(db2, self.syn_manifest)

        # Negative 3: pages_fts text differs from pages text (same row count!)
        db3 = _clone("neg_fts_diff.db")
        c = sqlite3.connect(str(db3))
        c.execute("UPDATE pages_fts SET text = 'TAMPERED TEXT' WHERE page_num = 2")
        c.commit(); c.execute("VACUUM;"); c.close()
        with self.assertRaises(verify_public_db.VerificationError):
            verify_public_db.audit_db(db3, self.syn_manifest)

        # Negative 4: Manifest row tampered while keeping exact same total counts
        bad_manifest = Path(self.tmpdir.name) / "neg_manifest.json"
        mdata = json.loads(self.syn_manifest.read_text(encoding="utf-8"))
        mdata["documents"][0]["source_url"] = "https://tampered.example.com/fake.pdf"
        bad_manifest.write_text(json.dumps(mdata), encoding="utf-8")
        with self.assertRaises(verify_public_db.VerificationError):
            verify_public_db.audit_db(self.syn_db, bad_manifest)

        # Negative 5: Hidden extra table
        db5 = _clone("neg_hidden_table.db")
        c = sqlite3.connect(str(db5))
        c.execute("CREATE TABLE secret_notes (id INTEGER PRIMARY KEY, note TEXT)")
        c.commit(); c.execute("VACUUM;"); c.close()
        with self.assertRaises(verify_public_db.VerificationError):
            verify_public_db.audit_db(db5, self.syn_manifest)


class TestLivePublicDBv21(unittest.TestCase):
    """End-to-end tests against the real audited fusion_public_v21.db + rights_manifest.json."""

    db_path: Path
    proc: subprocess.Popen[bytes]
    base_url: str
    port: int = 18821
    full_text_pub_id: str
    metadata_only_pub_id: str

    @classmethod
    def setUpClass(cls) -> None:
        cls.db_path = resolve_db_path()
        if not cls.db_path.exists():
            raise unittest.SkipTest(f"Live public DB not present at {cls.db_path}")

        conn = sqlite3.connect(f"file:{cls.db_path.as_posix()}?mode=ro", uri=True)
        try:
            cls.full_text_pub_id = conn.execute(
                "SELECT public_id FROM documents WHERE publication_level='full_text' AND indexed_page_count >= 5 LIMIT 1"
            ).fetchone()[0]
            cls.metadata_only_pub_id = conn.execute(
                "SELECT public_id FROM documents WHERE publication_level='metadata_only' LIMIT 1"
            ).fetchone()[0]
        finally:
            conn.close()

        cls.base_url = f"http://127.0.0.1:{cls.port}"
        env = os.environ.copy()
        env["HOST"] = "127.0.0.1"
        env["PORT"] = str(cls.port)
        env["FUSION_PUBLIC_DB"] = str(cls.db_path)
        env["EXPECTED_DB_SHA256"] = hashlib.sha256(cls.db_path.read_bytes()).hexdigest()
        env["REQUIRE_DB_CHECKSUM"] = "1"
        env["ALLOW_LOCALHOST_ORIGIN"] = "0"
        env.pop("OPENAI_APPS_CHALLENGE", None)

        cls.proc = subprocess.Popen([sys.executable, str(HTTP_SERVER)], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for _ in range(40):
            try:
                st, _, _ = http_req(f"{cls.base_url}/health")
                if st == 200:
                    return
            except Exception:
                time.sleep(0.15)
        cls.proc.terminate()
        raise RuntimeError("Live v2.1.1 HTTP server failed to start")

    @classmethod
    def tearDownClass(cls) -> None:
        if getattr(cls, "proc", None):
            cls.proc.terminate()
            try:
                cls.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.proc.kill()
            if cls.proc.stdout:
                cls.proc.stdout.close()
            if cls.proc.stderr:
                cls.proc.stderr.close()

    def _assert_no_trace_leak(self, text: str) -> None:
        for bad in ("Traceback (most recent call last)", 'File "', "C:\\Users\\", "/Users/"):
            self.assertNotIn(bad, text)

    def test_01_live_db_hardened_audit_and_manifest_parity(self) -> None:
        res = verify_public_db.audit_db(self.db_path, MANIFEST_JSON)
        self.assertEqual(res["status"], "PASS")
        self.assertEqual(res["full_text_documents"], 578)
        self.assertEqual(res["metadata_only_documents"], 174)
        self.assertEqual(res["full_text_indexed_pages"], 7144)
        self.assertEqual(res["utterances"], 2729)

    def test_02_static_pages_health_and_challenge(self) -> None:
        st, hdrs, body = http_req(f"{self.base_url}/")
        self.assertEqual(st, 200)
        self.assertIn("公式サービスではありません", body.decode("utf-8"))

        for path in ("/privacy", "/terms"):
            st, _, _ = http_req(f"{self.base_url}{path}")
            self.assertEqual(st, 200)

        st, _, _ = http_req(f"{self.base_url}/support")
        self.assertEqual(st, 404)

        st, _, _ = http_req(f"{self.base_url}/.well-known/openai-apps-challenge")
        self.assertEqual(st, 404)

        st, _, body = http_req(f"{self.base_url}/health")
        health = json.loads(body.decode("utf-8"))
        self.assertEqual(health["version"], mcp.SERVER_VERSION)
        self.assertEqual(health["schema_version"], mcp.DB_SCHEMA_VERSION)
        self.assertTrue(health["checksum_verified"])

    def test_03_openai_challenge_set_exact_text(self) -> None:
        port2 = 18822
        token = "openai-verify-token-v211-test"
        env = os.environ.copy()
        env["HOST"] = "127.0.0.1"
        env["PORT"] = str(port2)
        env["FUSION_PUBLIC_DB"] = str(self.db_path)
        env["EXPECTED_DB_SHA256"] = hashlib.sha256(self.db_path.read_bytes()).hexdigest()
        env["OPENAI_APPS_CHALLENGE"] = token
        p2 = subprocess.Popen([sys.executable, str(HTTP_SERVER)], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for _ in range(30):
                try:
                    st, _, _ = http_req(f"http://127.0.0.1:{port2}/health")
                    if st == 200:
                        break
                except Exception:
                    time.sleep(0.15)
            st, hdrs, body = http_req(f"http://127.0.0.1:{port2}/.well-known/openai-apps-challenge")
            self.assertEqual(st, 200)
            self.assertIn("text/plain", hdrs.get("Content-Type", ""))
            self.assertEqual(body.decode("utf-8"), token)
        finally:
            p2.terminate()
            p2.wait(timeout=5)
            if p2.stdout:
                p2.stdout.close()
            if p2.stderr:
                p2.stderr.close()

    def test_04_all_10_tools_live_and_rights_enforcement(self) -> None:
        # tools/list
        st, _, resp = mcp_post(self.base_url, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        self.assertEqual(st, 200)
        self.assertEqual(len(resp["result"]["tools"]), 10)

        # search + structuredContent + fetch
        st, _, resp = mcp_post(self.base_url, {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "search", "arguments": {"query": "2030年代 発電実証", "limit": 6}}})
        self.assertEqual(st, 200)
        parsed = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(resp["result"]["structuredContent"], parsed)
        self.assertTrue(parsed["results"])
        first_id = parsed["results"][0]["id"]

        st, _, resp = mcp_post(self.base_url, {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "fetch", "arguments": {"id": first_id}}})
        self.assertEqual(st, 200)
        fetched = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(resp["result"]["structuredContent"], fetched)
        self.assertTrue(fetched["url"].startswith("https://"))

        # fetch metadata_only -> no body, valid https URL
        st, _, resp = mcp_post(self.base_url, {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "fetch", "arguments": {"id": self.metadata_only_pub_id}}})
        self.assertEqual(st, 200)
        fm = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(fm["metadata"]["publication_level"], "metadata_only")
        self.assertEqual(fm["metadata"]["indexed_page_count"], 0)
        self.assertTrue(fm["url"].startswith("https://"))

        # Remaining tools
        for idx, (name, args) in enumerate(
            [
                ("list_categories", {}),
                ("get_document_page", {"public_id": self.full_text_pub_id, "page_start": 1, "page_end": 2}),
                ("get_source_metadata", {"public_id": self.metadata_only_pub_id}),
                ("search_documents", {"query": "発電実証", "category": "cabinet_decisions", "limit": 5}),
                ("search_utterances", {"query": "2030年代", "limit": 5}),
                ("list_speakers", {"name_query": "小西"}),
                ("get_timeline", {"topic": "NEDO", "pivot_date": "2025-01-01", "limit": 10}),
                ("verify_claim", {"keywords": "2030年代 発電実証", "limit": 5}),
            ],
            start=10,
        ):
            st, _, resp = mcp_post(self.base_url, {"jsonrpc": "2.0", "id": idx, "method": "tools/call", "params": {"name": name, "arguments": args}})
            self.assertEqual(st, 200)
            self.assertFalse(resp["result"]["isError"], f"{name} failed: {resp}")
            self._assert_no_trace_leak(resp["result"]["content"][0]["text"])

    def test_05_concurrent_20_requests_and_sqli_traversal(self) -> None:
        # Path traversal & SQLi
        for bad_id in ("../secret.db", "/etc/passwd", "pub-000000000000' OR '1'='1"):
            st, _, resp = mcp_post(self.base_url, {"jsonrpc": "2.0", "id": 30, "method": "tools/call", "params": {"name": "fetch", "arguments": {"id": bad_id}}})
            self.assertEqual(st, 200)
            self.assertTrue(resp.get("error") or resp["result"]["isError"])

        def _worker(i: int) -> int:
            if i % 3 == 0:
                return http_req(f"{self.base_url}/health")[0]
            if i % 3 == 1:
                return mcp_post(self.base_url, {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": "list_categories", "arguments": {}}})[0]
            return mcp_post(self.base_url, {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": "search", "arguments": {"query": "発電実証", "limit": 5}}})[0]

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            statuses = list(ex.map(_worker, range(20)))
        self.assertEqual(statuses, [200] * 20)


if __name__ == "__main__":
    unittest.main(verbosity=2)
