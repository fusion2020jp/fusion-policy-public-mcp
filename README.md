# Fusion Policy Public MCP — v2.7.0（r3）

日本のフュージョンエネルギー（核融合）政策の公開一次資料を検索・引用する、独立した非公式の読み取り専用MCPです。政府の公式サービスではありません。政策判断・評価の前に一次資料を確認するための検索基盤です。

## すぐに検索する

- **[Google Colabで検索を始める](https://colab.research.google.com/github/fusion2020jp/fusion-policy-public-mcp/blob/main/notebooks/fusion_policy_search.ipynb)**：コードのコピー、MCP登録、APIキー不要。検索方法、キーワード、最大件数を指定して実行。
- **ChatGPT**：[Plugins](https://chatgpt.com/plugins) の追加メニューからカスタムMCPサーバーを追加。接続タイプ「サーバーURL」、認証「認証なし」。新規チャットで @ から選択。利用可否はアカウント・ワークスペース設定によります。[公式手順](https://developers.openai.com/api/docs/guides/custom-mcp-server)
  - URL: `https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/mcp`
- **Gemini**：ウェブ版の設定 → Connected Apps → Custom apps で下記URLを指定（認証情報不要）。接続後、チャットで @ から選択。提供地域、年齢、アカウント、履歴設定等の条件があります。Googleの公式案内では米国・英語対応等の制限があるため、日本から利用できるとは限りません。[公式手順](https://support.google.com/gemini/answer/17209137)
  - URL: `https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/mcp/gemini`

v2.6.1でChatGPT・Gemini・Colabの検索を実機確認した記録があります。v2.7.0の両MCP HTTP経路は本番検証済みですが、3クライアントの画面上での新機能実機確認は未実施です。同じ議事録検索（2030年代 発電実証、上限3件）で同じ3発言を取得しました。ChatGPT公式アプリディレクトリへの登録・審査は未実施です。

[稼働確認](https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/health) · [プライバシー](https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/privacy) · [利用条件](https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/terms) · [お問い合わせ・訂正](https://github.com/fusion2020jp/fusion-policy-public-mcp/issues)

## 現行の公開データ（v2.7.0）

| 項目 | 収録数 |
|---|---:|
| 文書 | 756 |
| 全文抽出文書 | 582 |
| 書誌・公式URLのみ | 174 |
| 全文収録頁 | 7,181 |
| 議事録発言 | 2,957（帰属未確認61） |
| 公式用語資料 | 10（中核6・補足4） |
| 用語索引 | 500（原文定義373・書誌のみ127） |
| 一次資料カテゴリ | 16 |
| 公的資金採択 | 25 |
| 関連法人 | 22 |
| 公的資金出典 | 15 |
| 制度別カバレッジ | 7 |

2027-01-02：企業等の市場発表カテゴリ `market_announcements` 6文書を公開対象から除外。既存の原文ページ、発言・発言ID、用語集は維持。v2.7.0では公的資金の構造化データを追加しました。公的投融資は網羅性監査中のため引き続き公開対象外です。企業公式発表と行政確認済み情報、概算・確定、交付上限・交付決定額・実支出を区別します。

**[現行データ目録](data/)** · [JSON](data/rights_manifest.json) · [CSV](data/rights_manifest.csv) · [SQLiteスキーマ](data/schema-v2.7.0.sql) · [資金出典](data/funding_sources.json) · [制度別カバレッジ](data/funding_coverage.csv)

`data/` は公開目録です。既存の756文書の権利目録は変更していません。新規資金の出典・カバレッジは独立ファイルに収録しています。

## 検索例

「2030年代の核融合発電実証に関する政府有識者会議の発言を、時系列で、発言者（当時の所属・役職）、原文抜粋、公式URLとページ番号付きで示してください。」

「原型炉」「Q値」「SBIR」は公式用語集の検索にも使えます。

新機能の例：「NEDOの核融合関連の公的資金について、交付決定額と金額種別、出典、行政確認状況を示し、非公表は0円としないでください。」　検索ツール：`search_public_funding`、`get_organization_funding`、`get_funding_coverage`、`search_glossary`。

標準出力：時系列表、原文抜粋、該当する公式用語集。会議開催日・政策決定日・公表日・予定日を区別します。発言者は会議別名簿等で照合し、会議役職しか確認できない場合は所属未確認と表示します。HTMLは索引単位で、PDFのページとは異なります。AIの回答に示される体裁はクライアントと指示に依存します。

## 公開リモート版

Cloudflare Workers + D1の無料枠で認証なしのStreamable HTTP MCPを提供しています。全14ツールは読み取り専用。接続元別・全体の負荷制限を適用しており、HTTP 429の場合は Retry-After に従ってください。無料のMCP利用と各AIサービスの利用条件・料金は別です。稼働は保証しません。

[公開リモートコード・検証手順](remote/)

## 自己ホスト版（v2.7.0-r3）

[自己ホスト版ZIP（SQLite DB同梱）](https://github.com/fusion2020jp/fusion-policy-public-mcp/releases/download/v2.7.0/fusion-policy-public-mcp-v2.7.0-self-host.zip) をダウンロードし、展開してから [起動手順](self-host/) を参照してください。Python 3.10以上で動作します。GitHubが自動生成する Source code にはDBが含まれません。

ZIPのSHA-256は `20b40810ebc77250366f8e09fff0d7a6dd87235c15036f2b2b6dd1c078e55d68` です。

自己ホスト版は同一PC上のローカル接続専用です。直接インターネット公開・トンネル起動は行わないでください。公開リモート版との返却形式等の差異があります。

## 資料の権利・注意事項

`full_text` は利用条件を確認した資料から抽出・整形したテキストで、原本ではありません。図表やレイアウト、省略された箇所があります。`metadata_only` は書誌情報と公式URLのみで、本文や定義を含めません。検索結果にないことは、資料や定義が存在しないことを意味しません。必ず公式原典を確認してください。本ツールは事実・合法性の最終判定を行いません。

公開Gitリポジトリはコード、スキーマ、権利目録のみを収録します。SQLite DB、原本、非公開調査資料、秘密情報はGit履歴に追加しません。

コード・文書：[MIT License](LICENSE)。一次資料の権利・利用条件は各発行者に帰属します。[現行目録](data/rights_manifest.json)。
