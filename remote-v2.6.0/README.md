# Public remote MCP v2.6.1 (directory originally v2.6.0)

公開リモートMCP（2027-01-02データ更新）。現在のサービス: https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/mcp

- Cloudflare Workers + D1 の無料枠、認証なし、読み取り専用。
- `src/` は本番使用コード。 `wrangler.jsonc.example` は識別子を除いた設定例。
- `rights_manifest.json` と `rights_manifest.csv` は公開用756文書の権利・来歴目録。JSONは内容を変えずコンパクト化。
- `schema.sql` は元の公開SQLiteスキーマ、`scripts/export_d1.py` は監査済みSQLiteからD1向け許可テーブルのみをエクスポートする変換スクリプト（NFKC検索列を追加）。
- DB・原本・秘密情報・非公開資料は含みません。従来の自己ホスト版v2.1.3のDBとは互換ではありません。
- 現行権利目録は [data/](../data/) と同一。旧v2.6.0のSQLiteハッシュは旧リリースの値であり、v2.6.1やD1のハッシュとしては使用しない。
- 発言者名は会議別名簿で照合。不明な帰属・所属は未確認表示。議事録の抽出テキストはOCR・文字化け等の限界があり、必ず公式原典を確認してください。
- 全10ツールのローカル検証、D1投入後の件数・権利区分・修正例検証、本番Health・initialize・tools/list・発言者・旧ID拒否・公式用語・書誌のみの原文非収録のスモークテストを実施。
- 無料枠保護のため重み付き日次・分次・接続元別制限を設けています。上限時は利用停止・429応答となる場合があります。費用発生設定への変更は行っていません。

ライセンス・利用条件はリポジトリの [LICENSE](../LICENSE) と [TERMS.md](../TERMS.md) を参照。

## v2.6.1 互換性修正（本番反映済み）

- ChatGPT: 既存の `/mcp` と JSONテキスト + structuredContent を維持。
- Gemini: `https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/mcp/gemini`（認証不要）。Google側が structuredContent を未対応とするため、同じ検索結果を JSON TextContent のみで返す。既存URLも新プロトコルに対応する。
- MCP 2025-11-25 を追加し、従来のプロトコルを保持。公開MCPのみ Gemini の明示Originと限定CORSを許可。不明Origin、非公開モードの認証、クォータは維持する。
- 互換性修正では検索・証拠出力を維持。2027-01-02のデータ更新で market_announcements 6文書を除外し、756文書に変更。
- DBなしの互換性回帰テスト: `node tests/compat.mjs`、`node tests/quota.mjs`。
- Geminiアカウント・提供地域に起因する制限まではサーバーで解消できない。
