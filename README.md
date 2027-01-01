# fusion-policy-public-mcp (公開MCP v2.6.1 / 自己ホスト版 v2.1.3)

日本のフュージョンエネルギー（核融合）政策に関する公開一次資料を検索・引用する読み取り専用・ステートレス MCP (Model Context Protocol) サーバーです。公開リモート版は Cloudflare Workers + D1、従来の自己ホスト版は Python 標準ライブラリで動作します。

> **非公式サービス・編集表記に関する明示**  
> 本プロジェクトおよび各利用者が起動するMCPサーバーは独立した非公式の検索ツールであり、内閣府・文部科学省・経済産業省・財務省その他の公的機関が運営する公式サービスではありません。  
> `full_text` 資料は各府省庁の公式利用規約（公共データ利用規約第1.0版等）に基づき原典からテキストを抽出・整形して収録したものであり、原本そのものではなく図表・レイアウトの省略や抜粋を含む場合があります。重要な事実は必ず出典の公式URLをご確認ください。

## 公開方針・現在の状態

### 公開リモートMCP（無料・認証なし）

- MCP URL (ChatGPT・従来クライアント): `https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/mcp`
- Gemini向け接続URL: `https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/mcp/gemini`（MCP 2025-11-25、JSON TextContentのみ。サーバー側の本番テスト済み。Geminiアプリ上での接続は利用者のアカウント・提供地域にも依存。）
- 接続方式: Streamable HTTP / 認証なし（APIキー・OAuth不要）
- [稼働確認](https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/health) · [プライバシー](https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/privacy) · [利用条件](https://fusion-policy-public-mcp.fusion-policy-verification.workers.dev/terms) · [サポート](https://github.com/fusion2020jp/fusion-policy-public-mcp/issues)

Cloudflare Workers + D1 の無料枠で試験公開しています。全10ツールは読み取り専用です。大量アクセス対策のため、全体・接続元別の利用制限、検索負荷制限を適用しています。HTTP 429 の場合は Retry-After に従ってください。継続稼働は保証しません。ChatGPT公式ディレクトリには未登録です。

### Google Colabで検索（コードのコピー不要）

[**Google Colabで検索ノートブックを開く**](https://colab.research.google.com/github/fusion2020jp/fusion-policy-public-mcp/blob/main/notebooks/fusion_policy_search.ipynb) · [ノートブックのソース](notebooks/fusion_policy_search.ipynb)

検索方法（議事録の発言・資料横断・公式用語集・IDから原文確認）とキーワード・件数を選び、検索セルの ▶ を押してください。初回はGoogleアカウントへのログインやランタイム接続が必要な場合があります。MCPの登録・APIキー・追加パッケージは不要です。生成AIの要約ではなく公開MCPの検索結果を直接表示します。Colabと公開MCPの無料枠の利用制限が適用されます。

2027-01-02：ChatGPTからの公開MCP検索、Geminiウェブ版のカスタムアプリ接続・検索、Google Colabの無料ランタイムからの検索を実機確認しました。同じ `search_utterances` 検索（`2030年代 発電実証`、上限3件）で同じ3発言を取得しました。Colabはアプリを識別するUser-Agentを送信するよう更新済みです。Cloudflareの保護・利用制限は変更していません。

### 標準出力（公開MCP v2.6.0）

標準出力は **時系列表・原文抜粋** の2部構成です。日付・種別、会議・資料名、発言者（所属・役職）、原文抜粋、公式出典URL・頁／索引単位を表示します。両方の欄で氏名の直後に所属・役職を併記します。概要・評価・利益相反判定は標準では行いません。

発言者の帰属は会議別の出席者名簿・議事録に照合しました。発言当時の所属・役職を表示し、会議役職のみの場合は所属未確認、帰属が未確認の場合はその旨を表示します（推測による割当は行いません）。v2.6.0で発言IDを再生成したため旧発言IDは再検索が必要です。原文抜粋は部分抽出であり、書誌情報のみの資料に原文はありません。HTMLの頁は索引単位です。`report_markdown` に標準出力を返しますが、最終的なチャット表示はクライアントの動作・指示に依存します。

### 公式用語集（公開リモート版 v2.6.0）

経産省・文科省・資源エネルギー庁・原子力委員会・QST等の公式用語説明を独立カテゴリ `official_glossary` に追加しました。通常の `search` または `search_documents` のカテゴリ指定で検索できます。用語、発行機関、資料名、公表・更新日、原文（公開可能な場合）、公式URL・頁／索引を返します。中核資料を優先し、補足資料も収録します。定義本文の非収録資料は索引・書誌情報のみです。検索結果がないことは、公式定義が存在しないことを意味しません。

| 公開リモート版 v2.6.1（2027-01-02 データ更新） | 収録数 |
|---|---:|
| 文書 | 756（全文抽出582・書誌のみ174） |
| 全文収録頁 | 7,181 |
| 議事録発言 | 2,957（帰属未確認61） |
| 公式用語資料 | 10（中核6・補足4） |
| 用語索引 | 500（原文定義373・書誌のみ127） |

**公開リモート版のコード・権利目録**: [remote-v2.6.0/](remote-v2.6.0/)、[JSON](remote-v2.6.0/rights_manifest.json)、[CSV](remote-v2.6.0/rights_manifest.csv) 。全文DB・PDF・非公開資料は公開Gitリポジトリに追加していません。

2027-01-02：公開リモート版から `market_announcements` の書誌情報6文書を除外しました。議事録・原文ページ・用語集・接続URLは変更ありません。公的資金・投融資情報の新規収録は監査中につき未公開です。

### 自己ホスト版（従来の配布物 v2.1.3）

利用者は自分のPCでローカル実行できます。ローカル検索には公開用SQLite DBが必要です。自己ホスト用配布アーカイブには監査済み公開用DBを同梱します。ソースコード用アーカイブおよびGit履歴にはDBを含めません。原本・内部調査資料はどちらにも収録しません。

---

## 従来の自己ホスト版 v2.1.3 の収録データと権利区分（`data/rights_manifest.json`）

公開目録（`data/rights_manifest.json`, `data/rights_manifest.csv`）には**採用文書のみ（全752文書・全件公式HTTPS URL確認済）**を収録しています。原典URL未確認文書および重複ファイルは公開初版から除外しました。

| 区分 | 文書数 | 本文収録頁数 / 発言数 | 扱い |
|---|---:|---:|---|
| `full_text`（全文抽出収録） | **578** | 7,144 頁 / 2,729 発言 | 現行の省庁公式利用規約（PDL 1.0等）の `.go.jp` 政府公表資料のうち、第三者権利表記・外部提出資料を含まないもの |
| `metadata_only`（書誌・URLのみ） | **174** | 0 頁（本文・FTS完全除外） | 民間企業・業界団体・執行団体（GIO等）・政党の資料、第三者権利表記・外部提出資料を含む政府会議配布資料 |

※`data/schema.sql` に公開DBの厳格なスキーマを定義しています。公開Gitリポジトリにはコード・テスト・スキーマ・権利目録のみを収録し、SQLiteバイナリ（`*.db`）や原本PDFは含めません。

---

## 提供ツール（全10種）

- 全ツールに `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true` を設定。
- `openWorldHint` は固定の同梱公開コーパスのみを検索し外部ネットワークアクセスを行わない設計のため既定 `false` としています（公開審査ガイドライン上「公開実体への検索」として `true` が推奨・要求される場合は環境変数 `MCP_OPEN_WORLD_HINT=true` で切替可能）。
- `search` / `fetch` は OpenAI MCP 互換の `structuredContent` と有効な JSON 文字列（`content[0].text`）の双方を返却します（JSON途中切断は行わず、本文フィールド単位で切り詰めフラグ付き制御）。

---

## 自己ホスト用配布アーカイブ（Windows PowerShell）

自己ホスト用ZIPを展開し、含まれている `fusion-policy-public-mcp` ディレクトリで以下を実行します。Python 3.10以上が必要です。

```powershell
$env:FUSION_PUBLIC_DB = (Resolve-Path .\data\fusion_public_v21.db).Path
$env:EXPECTED_DB_SHA256 = "08a1cb28e3b0bfff6db90516588eda194a770979bbc04a836ceec7bb759be61c"
python -O scripts/verify_public_db.py --db $env:FUSION_PUBLIC_DB --manifest data/rights_manifest.json --expected-sha256 $env:EXPECTED_DB_SHA256
$env:HOST = "127.0.0.1"
$env:PORT = "8080"
python http_server.py
```

起動後、同一マシンに限り `http://127.0.0.1:8080/mcp` で接続できます。stdio対応MCPクライアントは `python fusion_public_mcp.py` をコマンドとし、同じ2つのDB環境変数を設定してください。自己ホスト版をこのままトンネルやインターネットに公開しないでください。リモート接続には上記の公開MCPを使用できます。

## ローカル実行・検証

```bash
# 1. DB整合性・行単位マニフェスト監査（python -O でも無効化されない明示例外方式）
python -O scripts/verify_public_db.py \
  --db /path/to/fusion_public_v21.db \
  --manifest data/rights_manifest.json \
  --expected-sha256 <64-hex-sha256>

# 2. HTTPサーバー起動（本番既定は EXPECTED_DB_SHA256 必須・Origin厳格許可リスト）
FUSION_PUBLIC_DB=/path/to/fusion_public_v21.db \
EXPECTED_DB_SHA256=<64-hex-sha256> \
HOST=127.0.0.1 \
python http_server.py

# 3. 回帰・陰性テスト実行
FUSION_PUBLIC_DB=/path/to/fusion_public_v21.db \
python -m unittest discover -s tests -v
```

---



## ライセンス

- 本リポジトリのコードおよびドキュメント: [MIT License](LICENSE)
- 収録一次資料の著作権・利用条件: 各資料の発行者に帰属します。詳細は `data/rights_manifest.json` および [TERMS.md](TERMS.md) を参照してください。
