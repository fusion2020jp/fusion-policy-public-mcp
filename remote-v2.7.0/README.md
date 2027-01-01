# 公開リモートMCP v2.7.0（r3）

2027-01-02、本番を更新しました。認証不要・読み取り専用。公開URLは従来どおりです。

- ChatGPT・汎用MCP: https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/mcp
- Gemini: https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/mcp/gemini
- Health: https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/health

`src/` は本番コードと同一。既存のD1基礎テーブルに7テーブル（公的資金のみ）を追加。投融資データ・検索ツール・専用ソースは非収録。認証・無料枠の利用制限は従来どおりです。

公開目録は [data/](../data/) を参照。既存資料の権利目録は不変、公的資金の出典・調査範囲は独立したファイルで収録しています。元のDB、デプロイ資格情報、研究用アーカイブは含めません。

本番D1の追加7テーブル全行全列照合と既存件数・公開権利区分確認、両HTTP MCP経路の14ツールとNEDO交付決定額検索テストに合格。AIクライアントの画面でのv2.7.0新機能実機確認は未実施です。
