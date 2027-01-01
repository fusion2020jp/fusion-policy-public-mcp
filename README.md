# Fusion Policy Public MCP — v2.6.1

日本のフュージョンエネルギー（核融合）政策の公開一次資料を検索・引用する、独立した非公式の読み取り専用MCPです。政府の公式サービスではありません。政策判断・評価の前に一次資料を確認するための検索基盤です。

## すぐに検索する

- **[Google Colabで検索を始める](https://colab.research.google.com/github/fusion2020jp/fusion-policy-public-mcp/blob/main/notebooks/fusion_policy_search.ipynb)**：コードのコピー、MCP登録、APIキー不要。検索方法、キーワード、最大件数を指定して実行。
- **ChatGPT**：[Plugins](https://chatgpt.com/plugins) の追加メニューからカスタムMCPサーバーを追加。接続タイプ「サーバーURL」、認証「認証なし」。新規チャットで @ から選択。利用可否はアカウント・ワークスペース設定によります。[公式手順](https://developers.openai.com/api/docs/guides/custom-mcp-server)
  - URL: `https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/mcp`
- **Gemini**：ウェブ版の設定 → Connected Apps → Custom apps で下記URLを指定（認証情報不要）。接続後、チャットで @ から選択。提供地域、年齢、アカウント、履歴設定等の条件があります。Googleの公式案内では米国・英語対応等の制限があるため、日本から利用できるとは限りません。[公式手順](https://support.google.com/gemini/answer/17209137)
  - URL: `https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/mcp/gemini`

ChatGPT・Gemini・Colabで2027-01-02に検索を実機確認した記録があります。同じ議事録検索（2030年代 発電実証、上限3件）で同じ3発言を取得しました。ChatGPT公式アプリディレクトリへの登録・審査は未実施です。

[稼働確認](https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/health) · [プライバシー](https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/privacy) · [利用条件](https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/terms) · [お問い合わせ・訂正](https://github.com/fusion2020jp/fusion-policy-public-mcp/issues)

## 現行の公開データ（v2.6.1）

| 項目 | 収録数 |
|---|---:|
| 文書 | 756 |
| 全文抽出文書 | 582 |
| 書誌・公式URLのみ | 174 |
| 全文収録頁 | 7,181 |
| 議事録発言 | 2,957（帰属未確認61） |
| 公式用語資料 | 10（中核6・補足4） |
| 用語索引 | 500（原文定義373・書誌のみ127） |
| カテゴリ | 16 |

2027-01-02：企業等の市場発表カテゴリ `market_announcements` 6文書を公開対象から除外。既存の原文ページ、発言・発言ID、用語集は維持。公的資金・投融資の構造化データは調査・監査中であり未公開。

**[現行データ目録](data/)** · [JSON](data/rights_manifest.json) · [CSV](data/rights_manifest.csv) · [スキーマ](data/schema.sql)

`data/` は公開リモート版v2.6.1と自己ホスト版v2.6.1の共通目録です。`remote-v2.6.0/` は公開リモート実装の既存パス（v2.6.1更新済み）です。権利目録のschema_version 2.6.0はデータ構造のバージョンで、サービス版数とは別です。

## 検索例

「2030年代の核融合発電実証に関する政府有識者会議の発言を、時系列で、発言者（当時の所属・役職）、原文抜粋、公式URLとページ番号付きで示してください。」

「原型炉」「Q値」「SBIR」は公式用語集の検索にも使えます。

標準出力：時系列表、原文抜粋、該当する公式用語集。会議開催日・政策決定日・公表日・予定日を区別します。発言者は会議別名簿等で照合し、会議役職しか確認できない場合は所属未確認と表示します。HTMLは索引単位で、PDFのページとは異なります。AIの回答に示される体裁はクライアントと指示に依存します。

## 公開リモート版

Cloudflare Workers + D1の無料枠で認証なしのStreamable HTTP MCPを提供しています。全10ツールは読み取り専用。接続元別・全体の負荷制限を適用しており、HTTP 429の場合は Retry-After に従ってください。無料のMCP利用と各AIサービスの利用条件・料金は別です。稼働は保証しません。

[公開リモートコード・検証手順](remote-v2.6.0/)

## 自己ホスト版（v2.6.1）

[自己ホスト版コードと手順](self-host-v2.6.1/) 。Python 3.10以上、SQLite、追加依存パッケージ不要。公開リモート版と同じ756文書、7,181頁、2,957発言、500用語の収録データに同期済みです。データベースを含む新版配布ZIPは準備済みですが、GitHub Releasesへの添付はまだ行っていません。ソースのみでは検索できません。公開リモート版と実装・ツールの返却形式は異なる場合があります。

自己ホスト版は同一PC上のローカル接続専用です。直接インターネット公開しないでください。旧v2.1.3は[旧リリース](https://github.com/fusion2020jp/fusion-policy-public-mcp/releases/tag/v2.1.3)に固定し、旧版DBには旧版の目録を使用してください。ルートの従来Pythonコード・検証スクリプトは旧版向けで、新規利用者は上記の自己ホスト版フォルダを参照してください。

## 資料の権利・注意事項

`full_text` は利用条件を確認した資料から抽出・整形したテキストで、原本ではありません。図表やレイアウト、省略された箇所があります。`metadata_only` は書誌情報と公式URLのみで、本文や定義を含めません。検索結果にないことは、資料や定義が存在しないことを意味しません。必ず公式原典を確認してください。本ツールは事実・合法性の最終判定を行いません。

公開Gitリポジトリはコード、スキーマ、権利目録のみを収録します。SQLite DB、原本、非公開調査資料、秘密情報はGit履歴に追加しません。

コード・文書：[MIT License](LICENSE)。一次資料の権利・利用条件は各発行者に帰属します。[現行目録](data/rights_manifest.json)。
