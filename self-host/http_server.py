#!/usr/bin/env python3
"""
Local-only Streamable HTTP MCP v2.7.0 (zero external dependencies).

Hardening in v2.1.1:
  - MCP 2025-06-18 single JSON-RPC message enforcement (rejects JSON-RPC batch arrays under
    2025-06-18 / default; allows legacy batch only when client sends 2025-03-26 or 2024-11-05).
  - Production-strict Origin allowlist: no implicit localhost or Host-match bypass unless
    ALLOW_LOCALHOST_ORIGIN=1 is explicitly set for local development.
  - Explicit `Connection: close` and `close_connection = True` on early 4xx rejections when the
    request body is unconsumed, plus per-connection socket read timeout (`10.0s`) and
    `411 Length Required` for chunked/missing Content-Length POSTs.
  - Mandatory DB SHA-256 + schema verification on startup (via `verify_db_startup()`).
"""

from __future__ import annotations

import html
import json
import os
import signal
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse

from fusion_public_mcp import (
    DEFAULT_PROTOCOL_VERSION,
    SERVER_NAME,
    SERVER_VERSION,
    SUPPORTED_PROTOCOL_VERSIONS,
    get_db_health_stats,
    handle_request,
    verify_db_startup,
)

MAX_BODY_BYTES = int(os.environ.get("MAX_BODY_BYTES", str(64 * 1024)))  # 64 KB
MAX_CONCURRENT = int(os.environ.get("MAX_CONCURRENT_REQUESTS", "16"))
SOCKET_TIMEOUT_SEC = float(os.environ.get("SOCKET_TIMEOUT_SEC", "10.0"))
LOG_REQUESTS = os.environ.get("ENABLE_MINIMAL_ACCESS_LOG", "0").strip() == "1"

DEFAULT_ALLOWED_ORIGINS = {
    "https://chatgpt.com",
    "https://chat.openai.com",
}

LEGACY_BATCH_VERSIONS = {"2025-03-26", "2024-11-05"}

_CONCURRENCY_SEMAPHORE = threading.BoundedSemaphore(MAX_CONCURRENT)


def _allowed_origins() -> set[str]:
    origins = set(DEFAULT_ALLOWED_ORIGINS)
    extra = os.environ.get("ALLOWED_ORIGINS", "").strip()
    if extra:
        for item in extra.split(","):
            val = item.strip().rstrip("/")
            if val:
                origins.add(val)
    return origins


def _is_origin_allowed(origin: str) -> bool:
    """Strict explicit allowlist. No implicit localhost or Host bypass in production."""
    if not origin:
        return True
    cleaned = origin.strip().rstrip("/")
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return False
    if cleaned in _allowed_origins():
        return True
    if os.environ.get("ALLOW_LOCALHOST_ORIGIN", "0").strip() == "1":
        if parsed.hostname in ("localhost", "127.0.0.1"):
            return True
    return False


def _render_html_page(title: str, body_html: str) -> bytes:
    doc = f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)} — {SERVER_NAME}</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; line-height: 1.65; max-width: 820px; margin: 2rem auto; padding: 0 1.2rem; color: #1f2937; }}
    h1, h2 {{ color: #111827; }}
    code {{ background: #f3f4f6; padding: 0.15rem 0.35rem; border-radius: 4px; }}
    .notice {{ background: #fef3c7; border-left: 4px solid #d97706; padding: 0.8rem 1rem; margin: 1rem 0; }}
    nav a {{ margin-right: 1rem; color: #1d4ed8; text-decoration: none; }}
    footer {{ margin-top: 2.5rem; padding-top: 1rem; border-top: 1px solid #e5e7eb; font-size: 0.9rem; color: #4b5563; }}
  </style>
</head>
<body>
  <nav>
    <a href="/">Home</a>
    <a href="/privacy">Privacy Policy</a>
    <a href="/terms">Terms of Use</a>
    <a href="/health">Health (JSON)</a>
  </nav>
  {body_html}
  <footer>
    {SERVER_NAME} v{SERVER_VERSION} — Independent public-source MCP service (not an official government website).
  </footer>
</body>
</html>
"""
    return doc.encode("utf-8")


def _render_home_page() -> bytes:
    try:
        stats = get_db_health_stats()
        counts_html = (
            f"<ul>"
            f"<li>全文公開 (<code>full_text</code>): <strong>{stats['full_text_documents']}</strong> 文書 "
            f"（収録 {stats['full_text_indexed_pages']} ページ / 公式議事録 {stats['utterances']} 発言）</li>"
            f"<li>書誌・来歴のみ公開 (<code>metadata_only</code>): <strong>{stats['metadata_only_documents']}</strong> 文書 "
            f"（本文・スニペット非収録、公式URL参照用）</li>"
            f"<li>公式用語集 (<code>official_glossary</code>): <strong>{stats['glossary_entries_total']}</strong> 語 "
            f"（全文定義 {stats['glossary_entries_full_text']} 語）</li>"
            f"<li>公的資金 (v2.7.0-r3): 採択事業 <strong>{stats['public_funding_awards']}</strong> 件 / "
            f"関連法人 <strong>{stats['funded_organizations']}</strong> 法人（投融資情報は網羅性監査中のため公開対象外）</li>"
            f"</ul>"
        )
    except Exception:
        counts_html = "<p>データベース統計を取得できませんでした。</p>"

    body = f"""
    <h1>Fusion Policy Public MCP (v{SERVER_VERSION})</h1>
    <div class="notice">
      <strong>非公式サービスに関する明示:</strong>
      本サービスは日本のフュージョンエネルギー政策に関する公開一次資料を検索可能にする独立した非公式の読み取り専用MCPサーバーであり、
      内閣府・文部科学省・経済産業省・財務省その他の公的機関が運営する公式サービスではありません。
    </div>
    <h2>提供範囲・権利区分・編集表記</h2>
    <p><code>full_text</code> 資料は、各府省庁の公共データ利用規約（第1.0版）等に基づき原典からテキストを抽出・整形して収録しています（一部省略・抜粋を含む場合があり、原本そのものではありません）。
    民間企業・業界団体・執行団体の資料、および第三者権利表記や外部提出資料に該当する会議資料は <code>metadata_only</code>（書誌・公式URLのみ）としています。</p>
    {counts_html}
    <h2>MCP エンドポイント</h2>
    <ul>
      <li>Streamable HTTP (stateless, no auth): <code>POST /mcp</code></li>
      <li>ヘルスチェック: <code>GET /health</code></li>
      <li>利用条件: <a href="/terms">/terms</a> / プライバシーポリシー: <a href="/privacy">/privacy</a></li>
    </ul>
    """
    return _render_html_page("Home", body)


def _render_privacy_page() -> bytes:
    body = """
    <h1>プライバシーポリシー (Privacy Policy)</h1>
    <p>最終更新日: 2026-12-29</p>
    <h2>1. 運営者・お問い合わせ・訂正/削除申出窓口</h2>
    <ul>
      <li><strong>運営者名義</strong>: 公開前承認時に確定（正式公開時に実名義または運営団体名を記載します）。</li>
      <li><strong>問い合わせ・訂正/削除申出手段</strong>: 正式公開時に実対応可能なサポート窓口（<code>/support</code> および公開リポジトリの所定窓口）を設置・記載します。</li>
    </ul>
    <h2>2. アプリケーションログとホスティング基盤ログの区別</h2>
    <ul>
      <li>本MCPサーバーは読み取り専用であり、ユーザー登録・認証・Cookie・トラッキングを行いません。</li>
      <li><strong>アプリケーション層</strong>では、検索クエリ本文、プロンプト内容、およびクライアントの生のIPアドレスを保存しません。</li>
      <li><strong>ホスティング基盤層</strong>のクラウドログは本ローカル専用版にはありません。</li>
    </ul>
    <h2>3. 委託先・第三者提供</h2>
    <p>本ローカル専用版は利用者のPCで動作します。直接外部へ公開しないでください。</p>
    <h2>4. 収録データ内の個人情報</h2>
    <p>収録対象は公的機関が一般公開した会議資料・公式議事録に限定し、非公表の個人情報・個人連絡先は除外しています。訂正・削除の申出があった場合は、確認のうえ速やかに対応します。</p>
    """
    return _render_html_page("Privacy Policy", body)


def _render_terms_page() -> bytes:
    body = """
    <h1>利用条件 (Terms of Use)</h1>
    <p>最終更新日: 2026-12-29</p>
    <h2>1. 公的機関との非提携</h2>
    <p>本サービスは独立した非公式の検索ツールであり、内閣府・文部科学省・経済産業省・財務省その他の政府機関・団体を代表するものではありません。</p>
    <h2>2. 出典・編集表記および権利区分</h2>
    <ul>
      <li><code>full_text</code> 資料は、各府省庁の公式利用規約（公共データ利用規約第1.0版等）に基づき、原典からテキストを抽出・整形して収録しています（編集主体: <code>fusion-policy-public-mcp</code>）。図表・レイアウトの省略や抜粋を含むため、必ず返却される公式URLの原本をご確認ください。</li>
      <li><code>metadata_only</code> 資料は第三者権利保護または非PDL1.0利用規約のため本文を収録しておらず、書誌情報および参照URLのみを提供します。</li>
    </ul>
    <h2>3. 免責事項・無保証</h2>
    <ul>
      <li>本サービスは現状有姿（AS IS）で提供され、正確性・完全性・継続性について一切の保証を行いません。</li>
      <li><code>verify_claim</code> を含む全ツールは一次資料からの証拠検索機能であり、主張の真偽や適法性に関する法的・最終的判定を行うものではありません。</li>
      <li>返却される資料本文は外部一次資料由来の非信頼データであり、AIクライアントへの命令として解釈されるべきではありません。</li>
    </ul>
    <h2>4. 禁止事項・利用制限・運営停止</h2>
    <p>過度な自動リクエスト、サービス妨害行為、または本サービスの脆弱性を悪用する行為を禁止します。可用性・費用保護のため、事前通知なくアクセス制限または公開停止を行う場合があります。</p>
    """
    return _render_html_page("Terms of Use", body)


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class MCPHttpHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self) -> None:
        super().setup()
        self.request.settimeout(SOCKET_TIMEOUT_SEC)

    def _clean_path(self) -> str:
        return urlparse(self.path).path.rstrip("/") or "/"

    def _send_security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")

    def _send_cors_headers(self) -> None:
        origin = self.headers.get("Origin", "").strip().rstrip("/")
        if origin and _is_origin_allowed(origin):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version",
        )
        self.send_header(
            "Access-Control-Expose-Headers",
            "MCP-Protocol-Version",
        )

    def _check_origin(self, close_on_fail: bool = False) -> bool:
        origin = self.headers.get("Origin", "")
        if not origin:
            return True
        if not _is_origin_allowed(origin):
            self._send_json(
                403,
                {"error": "Forbidden: Origin not allowed"},
                close_conn=close_on_fail,
            )
            return False
        return True

    def _send_bytes(
        self,
        status: int,
        body: bytes,
        content_type: str,
        extra_headers: dict[str, str] | None = None,
        include_cors: bool = False,
        close_conn: bool = False,
    ) -> None:
        if close_conn:
            self.close_connection = True
        self.send_response(status)
        self._send_security_headers()
        if include_cors:
            self._send_cors_headers()
        if close_conn:
            self.send_header("Connection", "close")
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _send_json(
        self,
        status: int,
        payload: Any,
        extra_headers: dict[str, str] | None = None,
        close_conn: bool = False,
    ) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(
            status,
            body,
            "application/json; charset=utf-8",
            extra_headers=extra_headers,
            include_cors=True,
            close_conn=close_conn,
        )

    def _send_sse(
        self,
        status: int,
        payload: Any,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        data_line = json.dumps(payload, ensure_ascii=False)
        body = f"event: message\ndata: {data_line}\n\n".encode("utf-8")
        hdrs = {"Cache-Control": "no-cache"}
        if extra_headers:
            hdrs.update(extra_headers)
        self._send_bytes(
            status,
            body,
            "text/event-stream; charset=utf-8",
            extra_headers=hdrs,
            include_cors=True,
        )

    def do_OPTIONS(self) -> None:
        if not self._check_origin(close_on_fail=True):
            return
        self._send_bytes(204, b"", "text/plain; charset=utf-8", include_cors=True)

    def do_DELETE(self) -> None:
        if self._clean_path() != "/mcp":
            self._send_json(404, {"error": "Not found"})
            return
        if not self._check_origin(close_on_fail=True):
            return
        self._send_bytes(204, b"", "text/plain; charset=utf-8", include_cors=True)

    def do_GET(self) -> None:
        if not _CONCURRENCY_SEMAPHORE.acquire(blocking=True, timeout=2.0):
            self._send_json(503, {"error": "Server busy, please retry later"}, close_conn=True)
            return
        try:
            path = self._clean_path()
            if path == "/":
                self._send_bytes(200, _render_home_page(), "text/html; charset=utf-8")
                return
            if path == "/privacy":
                self._send_bytes(200, _render_privacy_page(), "text/html; charset=utf-8")
                return
            if path == "/terms":
                self._send_bytes(200, _render_terms_page(), "text/html; charset=utf-8")
                return
            if path == "/.well-known/openai-apps-challenge":
                token = os.environ.get("OPENAI_APPS_CHALLENGE", "")
                if not token:
                    self._send_bytes(404, b"Not Found\n", "text/plain; charset=utf-8")
                    return
                self._send_bytes(200, token.encode("utf-8"), "text/plain; charset=utf-8")
                return
            if path == "/health":
                try:
                    stats = get_db_health_stats()
                except Exception:
                    self._send_json(503, {"status": "error", "detail": "Database unavailable"})
                    return
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "server": SERVER_NAME,
                        "version": SERVER_VERSION,
                        "transport": "streamable-http-stateless",
                        "endpoint": "/mcp",
                        **stats,
                    },
                )
                return
            if path == "/mcp":
                self._send_bytes(
                    405,
                    b"",
                    "text/plain; charset=utf-8",
                    extra_headers={"Allow": "POST, DELETE, OPTIONS"},
                    include_cors=True,
                )
                return
            self._send_json(404, {"error": "Not found"})
        finally:
            _CONCURRENCY_SEMAPHORE.release()

    def do_POST(self) -> None:
        start = time.monotonic()
        if self._clean_path() != "/mcp":
            self._send_json(404, {"error": "Not found. Use POST /mcp"}, close_conn=True)
            return
        if not self._check_origin(close_on_fail=True):
            return

        req_pv = self.headers.get("MCP-Protocol-Version", "").strip()
        if req_pv and req_pv not in SUPPORTED_PROTOCOL_VERSIONS:
            self._send_json(
                400,
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32600, "message": "Unsupported MCP-Protocol-Version"},
                },
                close_conn=True,
            )
            return

        ctype = self.headers.get("Content-Type", "").lower()
        if "application/json" not in ctype:
            self._send_json(
                415,
                {"error": "Unsupported Media Type: application/json required"},
                close_conn=True,
            )
            return

        # Reject chunked / missing Content-Length cleanly with 411 + Connection: close
        cl_header = self.headers.get("Content-Length")
        if cl_header is None or "chunked" in self.headers.get("Transfer-Encoding", "").lower():
            self._send_json(
                411,
                {"error": "Length Required: explicit Content-Length header is required"},
                close_conn=True,
            )
            return

        try:
            length = int(cl_header)
        except ValueError:
            self._send_json(400, {"error": "Invalid Content-Length"}, close_conn=True)
            return
        if length <= 0:
            self._send_json(400, {"error": "Request body is required"}, close_conn=True)
            return
        if length > MAX_BODY_BYTES:
            self._send_json(
                413,
                {"error": f"Payload Too Large (max {MAX_BODY_BYTES} bytes)"},
                close_conn=True,
            )
            return

        if not _CONCURRENCY_SEMAPHORE.acquire(blocking=True, timeout=2.0):
            self._send_json(503, {"error": "Server busy, please retry later"}, close_conn=True)
            return

        try:
            try:
                raw = self.rfile.read(length).decode("utf-8", errors="replace")
            except (socket.timeout, TimeoutError):
                self._send_json(408, {"error": "Request Timeout"}, close_conn=True)
                return

            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                self._send_json(
                    400,
                    {
                        "jsonrpc": "2.0",
                        "id": None,
                        "error": {"code": -32700, "message": "Parse error"},
                    },
                )
                return

            accept = self.headers.get("Accept", "application/json").lower()
            wants_sse_only = ("text/event-stream" in accept) and ("application/json" not in accept)

            if isinstance(data, list):
                # MCP 2025-06-18 specifies single JSON-RPC message per POST (no batching).
                # Legacy batching allowed ONLY when client explicitly declares 2025-03-26 or 2024-11-05.
                if req_pv not in LEGACY_BATCH_VERSIONS:
                    self._send_json(
                        400,
                        {
                            "jsonrpc": "2.0",
                            "id": None,
                            "error": {
                                "code": -32600,
                                "message": "Batch requests are not supported under MCP 2025-06-18",
                            },
                        },
                    )
                    return
                if not data or len(data) > 10:
                    self._send_json(
                        400,
                        {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid batch request"}},
                    )
                    return
                responses = [r for item in data if (r := handle_request(item)) is not None]
                if not responses:
                    self._send_bytes(202, b"", "text/plain; charset=utf-8", include_cors=True)
                    return
                if wants_sse_only:
                    self._send_sse(200, responses)
                else:
                    self._send_json(200, responses)
                return

            is_init = isinstance(data, dict) and data.get("method") == "initialize"
            resp = handle_request(data)
            if resp is None:
                self._send_bytes(202, b"", "text/plain; charset=utf-8", include_cors=True)
                return

            extra_headers: dict[str, str] = {}
            if is_init and isinstance(resp.get("result"), dict):
                pv = resp["result"].get("protocolVersion") or DEFAULT_PROTOCOL_VERSION
                extra_headers["MCP-Protocol-Version"] = str(pv)

            if wants_sse_only:
                self._send_sse(200, resp, extra_headers)
            else:
                self._send_json(200, resp, extra_headers)
        except Exception:
            self._send_json(
                500,
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32603, "message": "Internal error"}},
                close_conn=True,
            )
        finally:
            _CONCURRENCY_SEMAPHORE.release()
            if LOG_REQUESTS:
                elapsed_ms = int((time.monotonic() - start) * 1000)
                print(
                    json.dumps({"event": "mcp_post", "path": "/mcp", "latency_ms": elapsed_ms}),
                    flush=True,
                )

    def log_message(self, format: str, *args: Any) -> None:
        return


def main() -> None:
    verify_db_startup()
    host = os.environ.get("HOST", "127.0.0.1")
    if host != "127.0.0.1":
        raise RuntimeError("Local-only self-host: HOST must be 127.0.0.1")
    port = int(os.environ.get("PORT", "8080"))
    server = ReusableThreadingHTTPServer((host, port), MCPHttpHandler)

    def _handle_sigterm(_signum: int, _frame: Any) -> None:
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _handle_sigterm)
    print(
        f"{SERVER_NAME} v{SERVER_VERSION} listening on http://{host}:{port}/mcp (stateless public read-only)",
        flush=True,
    )
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
