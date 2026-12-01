# 設計の判断（承認済み）

対象: `docs/requirements.md`（やること管理アプリ。新規開発）

| 判断 | 承認された内容 | 理由と出典 | 承認日 |
|---|---|---|---|
| 技術選定 | 言語は Python 3.14、Web の枠組みは FastAPI（0.165.0）と uvicorn（0.55.0）、DB は SQLite（Python 標準の sqlite3）。画面は HTML・CSS・JavaScript で書き、ビルドの工程を持たない。実行形態は docker compose のコンテナ（イメージは `python:3.14-slim`）。SQLite のファイルは名前付きボリュームに置く | 1 画面・50 件程度・エンティティ 1 つの規模に合い、安定した部品だけで部品の数が最も少ない。Node.js 26 + Express 5 案は、Node 標準の `node:sqlite` が Release candidate（安定版ではない）のため次点。出典（確認日 2026-12-01）: https://peps.python.org/api/release-cycle.json（3.14 は bugfix、EOL 2030-10）、https://pypi.org/pypi/fastapi/json 、https://pypi.org/pypi/uvicorn/json 、https://www.sqlite.org/index.html 、https://nodejs.org/docs/latest-v26.x/api/sqlite.json 、https://registry.npmjs.org/express | 2026-12-01 |
| E2E の実行手段 | Playwright for Python（1.65.2）と pytest-playwright（0.10.0）で、本物のブラウザ（Chromium）を自動で動かし、要件定義書第 7 章のシナリオを試す。テスト用のサービスを docker compose に置き（イメージは `mcr.microsoft.com/playwright/python:v1.65.2-noble`）、通常起動では動かないプロファイルにする。結果は pytest の `--junitxml=e2e/results/e2e.xml` で出す | アプリと同じ言語で、受け入れ判定が読む JUnit XML をそのまま出せる。出典（確認日 2026-12-01）: https://pypi.org/pypi/playwright/json 、https://pypi.org/pypi/pytest-playwright/json 、https://mcr.microsoft.com/v2/playwright/python/tags/list | 2026-12-01 |
| 連携ライブラリの採否 | 該当なし（外部連携が無い） | 要件定義書 3-3「外部連携は無い」 | 2026-12-01 |
| モック方式 | 該当なし（外部連携が無い） | 要件定義書 3-3「外部連携は無い」 | 2026-12-01 |
