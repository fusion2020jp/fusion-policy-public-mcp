# fusion-policy-public-mcp (v2.1.2 Release Candidate)

日本のフュージョンエネルギー（核融合）政策に関する公開一次資料を検索・引用するための、ゼロ依存・読み取り専用・ステートレス MCP (Model Context Protocol) サーバーです。

> **非公式サービス・編集表記に関する明示**  
> 本プロジェクトおよび公開予定のMCPサーバーは独立した非公式の検索ツールであり、内閣府・文部科学省・経済産業省・財務省その他の公的機関が運営する公式サービスではありません。  
> `full_text` 資料は各府省庁の公式利用規約（公共データ利用規約第1.0版等）に基づき原典からテキストを抽出・整形して収録したものであり、原本そのものではなく図表・レイアウトの省略や抜粋を含む場合があります。重要な事実は必ず出典の公式URLをご確認ください。

## 公開方針・現在の状態

本リポジトリは自己ホスト型のコード・一次資料目録を提供するリリース候補です。公開ホスティングは提供していません。実際の検索には公開用SQLite DBが必要です。自己ホスト用配布アーカイブには監査済み公開用DBを同梱します。ソースコード用アーカイブおよびGit履歴にはDBを含めません。原本・内部調査資料はどちらにも収録しません。

---

## 収録データと権利区分（`data/rights_manifest.json`）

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

起動後、同一マシンに限り `http://127.0.0.1:8080/mcp` で接続できます。stdio対応MCPクライアントは `python fusion_public_mcp.py` をコマンドとし、同じ2つのDB環境変数を設定してください。トンネルやインターネット向け公開は行わないでください。ChatGPT公式ディレクトリには未登録です。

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

## Cloud Run（将来の検討事項・現在は未提供）

1. **ステージング先行（非公開起動）**: 初回デプロイは必ず `--no-allow-unauthenticated`（Cloud Run Invoker IAM 認証必須）で起動し、プロトコル・負荷・匿名アクセス拒否（403）を検証します。外部公開（`allUsers` への `roles/run.invoker` 付与）は別途明示承認後にのみ実施します。
2. **リソース制限（初期値候補）**: `--max-instances=3`, `--concurrency=16`, `--timeout=15s`, `--memory=512Mi`, `--cpu=1`（注: `max-instances` は瞬間的に超過することがあります。Cloud Billing の予算通知も課金のハード上限ではありません）。
3. **緊急停止手順（`--max-instances=0` は絶対に使用しない）**:
   - Cloud Run のサービスレベル `--max-instances=0` は**上限の解除（既定値への復帰）であり、サービス停止ではありません**。
   - 緊急時は以下のいずれかで**外部匿名アクセスを即時遮断**し、外部から 403 が返ることを確認します：
     ```bash
     # 匿名呼び出し権限を即時剥奪（非公開化）
     gcloud run services remove-iam-policy-binding fusion-policy-public-mcp \
       --region=<REGION> \
       --member="allUsers" \
       --role="roles/run.invoker"
     ```
   - 恒久停止が必要な場合は `gcloud run services delete` を実施し、残存する Artifact Registry イメージ等の保管課金も確認します。
4. **必須環境変数**: `EXPECTED_DB_SHA256`（本番必須・起動時にDBハッシュとスキーマを検証）、`OPENAI_APPS_CHALLENGE`（ドメイン検証時のみ注入、コード非コミット）。

---

## ライセンス

- 本リポジトリのコードおよびドキュメント: [MIT License](LICENSE)
- 収録一次資料の著作権・利用条件: 各資料の発行者に帰属します。詳細は `data/rights_manifest.json` および [TERMS.md](TERMS.md) を参照してください。
