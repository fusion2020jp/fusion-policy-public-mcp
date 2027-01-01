# 自己ホスト版 v2.6.1（ローカル専用）

公開リモート版と同じ収録データ：756文書（全文582・書誌174）、7,181頁、2,957発言、公式用語500語。market_announcements 6文書は除外済み。公開資金・投融資の新規データは未収録。原本PDF、非公開資料は含まない。

Python 3.10以上。追加依存パッケージ不要。ソースのみのGitHubフォルダにはDBを含まないため、DB同梱の配布ZIPを入手して展開すること。

## Windows PowerShell
```powershell
$env:FUSION_PUBLIC_DB = (Resolve-Path .\data\fusion_public_v261.db).Path
$env:EXPECTED_DB_SHA256 = "86742fa5127f5f76a6a01205c4a3a690f2f8f16946ffc74bc4e21c27545d960a"
python http_server.py
```

## macOS / Linux
```bash
export FUSION_PUBLIC_DB="$PWD/data/fusion_public_v261.db"
export EXPECTED_DB_SHA256=86742fa5127f5f76a6a01205c4a3a690f2f8f16946ffc74bc4e21c27545d960a
python3 http_server.py
```

http://127.0.0.1:8080/mcp でローカル接続。stdioクライアントは同じ環境変数と `python fusion_public_mcp.py` を利用すること。この版はローカル専用。公開・トンネル接続に使用しないこと。

公開リモート版は Workers + D1、自己ホスト版は Python + SQLite。収録データと発言IDは一致するが、ツール数、返却形式、プロトコル対応、検索順序は実装上異なる場合がある。自己ホスト用 `search_glossary` は独立ツールとして提供。

検証：通常PythonモードでHTTP回帰5項目合格。D1 SQLテストは自己ホスト用配布物にSQLを含まないためスキップ。DBの整合性と公開目録に対する文書別の照合を確認済み。

非公式・独立の資料検索ツール。重要事項は原典を確認してください。
