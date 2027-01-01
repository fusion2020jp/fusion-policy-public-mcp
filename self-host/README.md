# 自己ホスト版 v2.7.0-r3（ローカル専用）

公開リモート版と同じ基礎データ（756文書、7,181頁、2,957発言、500用語）と公的資金25採択・22法人・15出典を収録する版です。投融資情報は調査・網羅性監査中のため非公開です。空の互換用 investment_events テーブルにはレコードがありません。GitにはDBや原本を収録しません。

Python 3.10以上（標準ライブラリのみ）。[自己ホスト版ZIP（SQLite DB同梱）](https://github.com/fusion2020jp/fusion-policy-public-mcp/releases/download/v2.7.0/fusion-policy-public-mcp-v2.7.0-self-host.zip) を展開し、DBとPythonファイルのあるフォルダで実行してください。

Windows PowerShell:
```powershell
$env:FUSION_PUBLIC_DB = (Resolve-Path .\fusion_public_v270_r3.db).Path
$env:EXPECTED_DB_SHA256 = "29f2757b273c13c1f50a6b28aac8d30a7b9339fce5e746e10eb058e853027360"
python http_server.py
```
macOS / Linux:
```bash
export FUSION_PUBLIC_DB="$PWD/fusion_public_v270_r3.db"
export EXPECTED_DB_SHA256=29f2757b273c13c1f50a6b28aac8d30a7b9339fce5e746e10eb058e853027360
python3 http_server.py
```
HTTP: http://127.0.0.1:8080/mcp 。stdio: 同じ環境変数で `python fusion_public_mcp.py`。
外部公開・トンネル接続は行わないでください。ローカル環境ではSQLite版の起動時DB監査と14ツール一覧を確認済みです。Workers版とはプロトコル・返却形式・検索順が異なる場合があります。
