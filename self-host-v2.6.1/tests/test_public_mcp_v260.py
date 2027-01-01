#!/usr/bin/env python3
"""
Comprehensive v2.6.0 verification & regression test suite:
  1. 8 required glossary search terms (Section 7)
  2. Rights isolation (metadata_only definition_text='' & 0 pages)
  3. Utterance speaker/affiliation regression (若山 慎司, 坂本 隆一/宜照, 近藤 正聡, 0 roster leaks)
  4. Cloudflare D1 SQL clean import verification
  5. Streamable HTTP MCP v2.6.0 protocol, structuredContent, & security checks
"""

from __future__ import annotations

import hashlib
import json
import os
import re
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

PKG_ROOT = Path(__file__).resolve().parent.parent
DELIV_ROOT = PKG_ROOT.parent
HTTP_SERVER = PKG_ROOT / "http_server.py"
DEFAULT_DB = DELIV_ROOT / "local_db" / "fusion_public_v260.db"
D1_SQL = DELIV_ROOT / "d1_export" / "fusion_public_v260_d1.sql"


def http_req(
    url: str,
    method: str = "GET",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, data=body, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers.items()), err.read()


def mcp_post(base_url: str, payload: Any, headers: dict[str, str] | None = None) -> tuple[int, dict[str, str], Any]:
    hdrs = {"Content-Type": "application/json", "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    raw_body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    st, rh, raw = http_req(f"{base_url}/mcp", method="POST", body=raw_body, headers=hdrs)
    return st, rh, (json.loads(raw.decode("utf-8")) if raw else None)


class TestPublicMCPv260(unittest.TestCase):
    db_path: Path
    proc: subprocess.Popen[bytes]
    base_url: str
    port: int = 18860

    @classmethod
    def setUpClass(cls) -> None:
        env_db = os.environ.get("FUSION_PUBLIC_DB", "").strip()
        cls.db_path = Path(env_db) if env_db else DEFAULT_DB
        if not cls.db_path.exists():
            raise unittest.SkipTest(f"v2.6.0 DB not found at {cls.db_path}")

        cls.base_url = f"http://127.0.0.1:{cls.port}"
        env = os.environ.copy()
        env["HOST"] = "127.0.0.1"
        env["PORT"] = str(cls.port)
        env["FUSION_PUBLIC_DB"] = str(cls.db_path)
        env["EXPECTED_DB_SHA256"] = hashlib.sha256(cls.db_path.read_bytes()).hexdigest()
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
        raise RuntimeError("v2.6.0 HTTP server failed to start")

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

    def test_01_rights_isolation_and_schema_integrity(self) -> None:
        conn = sqlite3.connect(f"file:{self.db_path.as_posix()}?mode=ro", uri=True)
        try:
            self.assertEqual(conn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(conn.execute("PRAGMA freelist_count").fetchone()[0], 0)
            self.assertEqual(len(conn.execute("PRAGMA foreign_key_check").fetchall()), 0)
            # Zero pages for metadata_only documents
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM pages p JOIN documents d ON p.doc_id=d.id WHERE d.publication_level!='full_text'").fetchone()[0],
                0,
            )
            # Zero definition_text for metadata_only glossary entries
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM glossary_entries WHERE publication_level!='full_text' AND definition_text != ''").fetchone()[0],
                0,
            )
            # Zero legacy private columns
            doc_cols = {r[1] for r in conn.execute("PRAGMA table_info(documents)")}
            utt_cols = {r[1] for r in conn.execute("PRAGMA table_info(utterances)")}
            self.assertNotIn("rel_path", doc_cols)
            self.assertNotIn("stance", utt_cols)
        finally:
            conn.close()

    def test_02_utterance_speaker_attribution_regression(self) -> None:
        conn = sqlite3.connect(f"file:{self.db_path.as_posix()}?mode=ro", uri=True)
        try:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM utterances").fetchone()[0], 2957)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM utterances WHERE canonical_name LIKE '%若山 滋%'").fetchone()[0], 0)
            self.assertGreaterEqual(conn.execute("SELECT COUNT(*) FROM utterances WHERE canonical_name = '若山 慎司'").fetchone()[0], 7)
            self.assertGreaterEqual(conn.execute("SELECT COUNT(*) FROM utterances WHERE canonical_name = '坂本 隆一'").fetchone()[0], 90)
            self.assertGreaterEqual(conn.execute("SELECT COUNT(*) FROM utterances WHERE canonical_name = '坂本 宜照'").fetchone()[0], 80)
            self.assertGreaterEqual(conn.execute("SELECT COUNT(*) FROM utterances WHERE canonical_name = '近藤 正聡'").fetchone()[0], 50)
            # Zero roster/footer leaks
            leaks = sum(
                1 for (t,) in conn.execute("SELECT text FROM utterances")
                if re.search(r"出席者名簿|【政府関係者】|（別紙）|お問合せ先|ページの先頭に戻る", t)
            )
            self.assertEqual(leaks, 0)
        finally:
            conn.close()

        # Verify simplified chronological table output via MCP search_utterances
        st, _, resp = mcp_post(
            self.base_url,
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "search_utterances", "arguments": {"speaker": "若山 慎司", "limit": 5}}},
        )
        self.assertEqual(st, 200)
        txt = resp["result"]["content"][0]["text"]
        self.assertIn("| 会議開催日 | 発言者（発言当時の所属・役職） | 原文抜粋 | 公式出典URL・頁 |", txt)
        self.assertIn("若山 慎司（内閣府大臣政務官(座長代理)）", txt)

    def test_03_required_8_glossary_terms_search(self) -> None:
        required_terms = [
            "原型炉",
            "発電実証",
            "エネルギー増倍率",
            "Q値",
            "自己点火条件",
            "所内消費電力",
            "送電端電力",
            "SBIR",
            "ステージゲート",
        ]
        for idx, term in enumerate(required_terms, start=10):
            st, _, resp = mcp_post(
                self.base_url,
                {"jsonrpc": "2.0", "id": idx, "method": "tools/call", "params": {"name": "search_glossary", "arguments": {"query": term, "limit": 5}}},
            )
            self.assertEqual(st, 200)
            self.assertFalse(resp["result"]["isError"])
            txt = resp["result"]["content"][0]["text"]
            if term in ("原型炉", "エネルギー増倍率", "Q値", "自己点火条件", "所内消費電力", "送電端電力", "SBIR"):
                self.assertIn("| 用語 | 発行機関 | 公表日 | 定義・説明の原文 | 公式出典URL・頁 |", txt, f"Expected glossary table for {term}")
            else:
                self.assertEqual(txt.strip(), "該当する公式定義なし", f"Expected explicit no-definition notice for {term}, got: {txt[:120]}")

    def test_04_cross_search_and_fetch_gls_and_utt(self) -> None:
        st, _, resp = mcp_post(
            self.base_url,
            {"jsonrpc": "2.0", "id": 30, "method": "tools/call", "params": {"name": "search", "arguments": {"query": "エネルギー増倍率", "limit": 6}}},
        )
        self.assertEqual(st, 200)
        parsed = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(resp["result"]["structuredContent"], parsed)
        gls_ids = [r["id"] for r in parsed["results"] if r["id"].startswith("gls-")]
        self.assertTrue(gls_ids, "Expected at least one gls-* hit in cross-search")

        st, _, resp = mcp_post(
            self.base_url,
            {"jsonrpc": "2.0", "id": 31, "method": "tools/call", "params": {"name": "fetch", "arguments": {"id": gls_ids[0]}}},
        )
        self.assertEqual(st, 200)
        fetched = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(resp["result"]["structuredContent"], fetched)
        self.assertTrue(fetched["url"].startswith("https://"))

    def test_05_security_and_protocol_regression(self) -> None:
        # 2025-06-18 batch rejected
        st, _, _ = mcp_post(self.base_url, [{"jsonrpc": "2.0", "id": 1, "method": "ping"}], headers={"MCP-Protocol-Version": "2025-06-18"})
        self.assertEqual(st, 400)
        # Strict Origin rejected
        st, _, _ = mcp_post(self.base_url, {"jsonrpc": "2.0", "id": 1, "method": "ping"}, headers={"Origin": "http://localhost:3000"})
        self.assertEqual(st, 403)
        # Null param rejected
        st, _, resp = mcp_post(self.base_url, {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "search", "arguments": {"query": "原型炉", "limit": None}}})
        self.assertEqual(resp["error"]["code"], -32602)
        # Invalid calendar date rejected
        st, _, resp = mcp_post(self.base_url, {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "search_documents", "arguments": {"query": "原型炉", "date_from": "2026-99-99"}}})
        self.assertTrue(resp["result"]["isError"])

    def test_06_d1_sql_export_imports_cleanly(self) -> None:
        if not D1_SQL.exists():
            self.skipTest("D1 SQL file not present")
        with tempfile.TemporaryDirectory() as td:
            tmp_db = Path(td) / "d1_check.db"
            conn = sqlite3.connect(str(tmp_db))
            try:
                conn.executescript(D1_SQL.read_text(encoding="utf-8"))
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0], 762)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0], 7181)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM utterances").fetchone()[0], 2957)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM glossary_entries").fetchone()[0], 500)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM glossary_entries_fts").fetchone()[0], 500)
            finally:
                conn.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
