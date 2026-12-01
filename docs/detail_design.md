# 詳細設計書: やること管理アプリ（Todo）

入力: `docs/requirements.md`（2026-12-01 確認済み）、`.history/20261201-todo-app/design_decisions.md`（2026-12-01 承認済み）

## 1. 言語・フレームワーク・アーキテクチャの選定

### 1-1. 判定日時

2026-12-01（技術選定の承認日。調査の確認日も同じ）

### 1-2. 技術制約の要約（要件定義書 1-1）

- 既存コードベースは無い
- この環境（アプリ開発用の環境）でアプリを動かし、自分だけが開ける URL をブラウザで開いて使う。この環境では docker と docker compose（v5）が使え、CPU は arm64
- チームの技術の制約は無い。無料で使えるものに限る
- 利用者は自分 1 人、手元の PC のブラウザ（Chrome・Edge の最新版）から使う。やることは一度に多くて 50 件程度

### 1-3. 判断軸ごとの該当

| 判断軸 | 該当 | 理由 |
|---|---|---|
| 既存資産との整合 | 無し | 作業フォルダは空 |
| チームの技術 | 無し | 制約は「特に無い」 |
| 配備先 | 有り | この環境の docker compose で動かし、基盤の関門で公開する。コンテナで動く候補に限る |
| 認証と認可の境界 | 無し | アプリはログインを持たず、基盤の関門に任せる（要件 1-2「アプリのログイン」） |
| 画面の規模 | 有り | 1 画面だけ。状態管理の枠組みやビルドの工程が要らない規模 |
| データの規模と構造 | 有り | エンティティ 1 つ、50 件程度、検索・集計・同時更新なし。サーバー側に保存が要るので、ファイルベースの DB が合う |
| 外部連携 | 無し | 外部連携は無い |
| ライセンスとコスト | 有り | 無料の OSS に限る |
| 保守性 | 有り | 保守されている安定版に限る |

### 1-4. 候補の比較

| 候補 | 配備先 | 画面の規模 | データ | ライセンス | 保守 | 出典 | 確認日 |
|---|---|---|---|---|---|---|---|
| Python 3.14 + FastAPI 0.165.0 + uvicorn 0.55.0 + SQLite（標準の sqlite3） | `python:3.14-slim` で arm64 でも動く | 静的な HTML・CSS・JavaScript を配るだけで足りる | 標準ライブラリの sqlite3 で追加の部品なし | PSF・MIT・BSD・パブリックドメイン | 3.14 は bugfix 期間、EOL 2030-10 | https://peps.python.org/api/release-cycle.json 、https://pypi.org/pypi/fastapi/json 、https://pypi.org/pypi/uvicorn/json 、https://www.sqlite.org/index.html | 2026-12-01 |
| Node.js 26 + Express 5 + `node:sqlite` | コンテナで動く | 同上 | `node:sqlite` が Release candidate（安定版ではない） | MIT | Node 26 は保守中 | https://nodejs.org/docs/latest-v26.x/api/sqlite.json 、https://registry.npmjs.org/express | 2026-12-01 |

### 1-5. 選定結果

| 項目 | 選定 | 理由（要件との対応） |
|---|---|---|
| 言語 | Python 3.14 | 1 画面・50 件程度・エンティティ 1 つの規模に合い、安定版の部品だけで部品の数が最も少ない |
| Web の枠組み | FastAPI 0.165.0、uvicorn 0.55.0 | API の入力チェックを宣言で書け、静的ファイルの配信も同じプロセスで行える |
| DB | SQLite（Python 標準の sqlite3） | サーバー側に残す要件（データ要件「サーバーに保存」）を、別の DB サーバー無しで満たす |
| 画面 | HTML・CSS・JavaScript（ビルドの工程を持たない） | 1 画面で、枠組みを足す理由が無い |
| 実行形態 | docker compose のコンテナ（イメージは `python:3.14-slim`）。SQLite のファイルは名前付きボリュームに置く | 配備先の前提。コンテナを作り直してもデータが残る |
| E2E の実行手段 | Playwright for Python 1.65.2、pytest-playwright 0.10.0（Chromium）。イメージは `mcr.microsoft.com/playwright/python:v1.65.2-noble` | アプリと同じ言語で、受け入れ判定が読む JUnit XML をそのまま出せる |

ユーザー承認の記録: 2026-12-01（`.history/20261201-todo-app/design_decisions.md`）。構成は、1 つのサーバーが画面（静的ファイル）と API の両方を配る形で、フロントエンドとバックエンドを分けない。

## 2. システム構成

### 2-1. コンポーネント一覧

| コンポーネント | 役割 | 根拠となる要件 |
|---|---|---|
| ブラウザの画面 | やること一覧画面を表示し、操作を API に送る | 画面一覧（やること一覧画面）、機能一覧 |
| アプリのサーバー（app コンテナ） | 画面の静的ファイルを配り、やることの API を受けて SQLite に読み書きする | 機能一覧、データ要件「サーバーに保存」 |
| SQLite のファイル（名前付きボリューム） | やることを残す | データ要件「サーバーに保存」「削除するまで残す」 |
| 基盤の関門 | 自分だけが開ける URL でアプリを公開する（アプリの外にある） | 非機能「自分だけが使う」、運用「自分だけの URL で公開」 |

### 2-2. システム全体構成図

```mermaid
flowchart LR
    U[利用者のブラウザ] -->|HTTPS| G[基盤の関門]
    G -->|HTTP 8000| A[アプリのサーバー]
    A -->|sqlite3| D[(SQLite のファイル)]
```

### 2-3. コンポーネント間インターフェースとデータフロー

- ブラウザは最初に `/` から画面（HTML・CSS・JavaScript）を受け取り、続けて一覧の API を呼んで一覧を描く。
- 登録・完了の切り替え・削除は、それぞれの API を呼び、成功の応答を受けてから画面を変える（保存できていない変更を画面に出さないため）。
- API の経路は `/api` で始める。データは JSON でやり取りする。

### 2-4. ネットワーク構成図

```mermaid
flowchart LR
    B[PC のブラウザ] -->|自分だけが開ける URL| GW[基盤の関門]
    subgraph ENV[この環境の Docker]
        APP[app コンテナ 0.0.0.0 の 8000 番]
        VOL[(名前付きボリューム todo-data)]
        APP --- VOL
    end
    GW -->|環境の 8000 番| APP
```

## 3. データ設計

### 3-1. データモデル

DB は必要（やることをサーバー側に残し、どのブラウザから開いても同じ一覧を見せるため）。製品は第 1 章で選んだ SQLite。

| DS-ID | テーブル / データ構造 | 内容 |
|---|---|---|
| `DS-SC-TASK` | テーブル `tasks` | やること 1 件を 1 行で持つ |
| `DS-SC-TASK-CREATE-REQUEST` | 登録の API の入力（データクラス `TaskCreate`） | 文 `text`（文字列）。前後の空白を取り除いたあと 1〜100 文字 |
| `DS-SC-TASK-UPDATE-REQUEST` | 完了の切り替えの API の入力（データクラス `TaskUpdate`） | 状態 `done`（真偽値。真が完了） |
| `DS-SC-TASK-RESPONSE` | API の出力（データクラス `TaskOut`） | `id`（整数）、`text`（文字列）、`done`（真偽値）。登録日時は画面に出さないので返さない |

テーブル `tasks` のカラム:

| カラム | 型 | 制約 | 要件定義書 4-2 との対応 |
|---|---|---|---|
| `id` | INTEGER | 主キー、自動採番 | （画面の行を API で指すための識別子） |
| `text` | TEXT | NOT NULL、文字数 1〜100 の CHECK 制約 | 文（必須、1〜100 文字、前後の空白を除いて 1 文字以上、重複を許すので UNIQUE を付けない） |
| `done` | INTEGER | NOT NULL、既定値 0、値は 0（未完了）か 1（完了）の CHECK 制約 | 状態（登録時は未完了） |
| `created_at` | TEXT | NOT NULL。UTC の ISO 8601（マイクロ秒まで） | 登録日時（登録時に決まり、変わらない。画面に出さない） |

- 一覧の並びは `created_at` の新しい順、同じ値なら `id` の大きい順。
- 索引は付けない（50 件程度のため）。
- エンティティは 1 つなので、リレーション図は次の 1 つだけになる。

```mermaid
erDiagram
    tasks {
        INTEGER id PK
        TEXT text
        INTEGER done
        TEXT created_at
    }
```

- エンティティと画面・API・クラスの対応: やることのテーブルは、やること一覧画面の一覧の行、4 つのタスク API、TaskRepository クラスが扱う。
- データの保持: 行は削除の API でだけ消す。自動で消す処理は持たない。

### 3-2. トランザクションと排他制御

トランザクション・排他制御が要る操作は無い（要件定義書 4-3 の備考のとおり。各操作は SQL 1 文で、文ごとにコミットする）。同じ画面を 2 つ開いたときも特別なことはせず、開き直すと最新の一覧になる。

- SQLite の記録方式は WAL（先行書き込みログ。書き込み中も読み込みが待たされない方式）にする。続けて書き込んだ直後の一覧の読み込みが「DB がロックされている」で失敗しないようにするため。設定は起動時のテーブルの作成で行い、DB ファイルに残る（DB ファイルと同じフォルダに補助のファイルが 2 つできる）。

### 3-3. 状態遷移

| 状態 | 持ち方 | 遷移を行う処理 |
|---|---|---|
| 未完了 | `tasks.done` が 0 | 登録（TaskRepository の追加）で未完了として作る |
| 完了 | `tasks.done` が 1 | 完了の切り替え（TaskRepository の完了の設定）で 0 と 1 を書き換える |

| 遷移前 | きっかけ | 遷移後 | 処理 |
|---|---|---|---|
| 未完了 | チェック欄を押す（画面が `done` を真にして送る） | 完了 | 完了の設定 |
| 完了 | チェック欄を押す（画面が `done` を偽にして送る） | 未完了 | 完了の設定 |
| 未完了・完了 | 削除ボタンを押す | （行が無くなる） | 削除 |

```mermaid
stateDiagram-v2
    [*] --> 未完了: 追加
    未完了 --> 完了: 完了の設定で真
    完了 --> 未完了: 完了の設定で偽
    未完了 --> [*]: 削除
    完了 --> [*]: 削除
```

- 許されない遷移は無い（どちらの状態からも切り替えと削除ができる）。今と同じ状態を送られたときは、そのまま同じ値を書いて成功を返す（2 つの画面から操作した場合のため）。
- 無いやることを指したときは「見つからない」（HTTP 404）を返し、画面は保存の失敗として扱う。

## 4. アーキテクチャ設計

### 4-1. 外部設計

#### 利用者向けインターフェース

| DS-ID | インターフェース | 形 |
|---|---|---|
| `DS-IF-TASK-LIST-SCREEN` | やること一覧画面 | GUI。`/` で開く 1 画面。`src/todo_app/static/` の `index.html`（画面の骨組み）、`style.css`（見た目と動き）、`app.js`（操作と API の呼び出し）で作る |

画面遷移は無い（画面は 1 つ）。画面イメージと要素は要件定義書 4-5 をそのまま使う。

```
+--------------------------------------------------------------+
|                                                              |
|                  やること                                    |
|                                                              |
|   ( 保存できませんでした。もう一度お試しください )  ← 失敗時だけ |
|                                                              |
|   +--------------------------------------------+  +--------+ |
|   | やることを入力（100 文字まで）             |  |  追加  | |
|   +--------------------------------------------+  +--------+ |
|                                                              |
|   +--------------------------------------------------------+ |
|   | ( ) 牛乳を買う                                    削除  | |
|   +--------------------------------------------------------+ |
|   | ( ) クリーニングを取りに行く                      削除  | |
|   +--------------------------------------------------------+ |
|   | (v) ~~電気代を払う~~                              削除  | |
|   +--------------------------------------------------------+ |
|                                                              |
|   ※ 1 件も無いときは、一覧の場所に「やることはありません」   |
+--------------------------------------------------------------+
```

要件定義書に無い実装上の詳細:

| 要素 | 実装上の詳細 |
|---|---|
| 見出し | 「やること」。ページの題名（タブの名前）も「やること」 |
| 失敗の文言 | 入力欄の上に置く。ふだんは隠し、保存に失敗したときに「保存できませんでした。もう一度お試しください」を出す。次に保存が成功した操作で隠す |
| 入力欄 | 1 行の入力欄。最大文字数 100（`maxlength`。貼り付けた文が長いときはブラウザが先頭の 100 文字だけを入れる）。プレースホルダは「やることを入力（100 文字まで）」。画面を開いたら入力欄にカーソルを置く |
| 追加ボタン | 入力欄の右。入力欄とボタンを 1 つのフォームにまとめ、Enter キーとボタンのどちらでも同じ登録の処理を呼ぶ |
| 一覧 | 各行は角の丸いカード。左に丸いチェック欄、中央に文、右に「削除」ボタン。完了の行は、チェック欄に印、文に打ち消し線、文の色を薄くする |
| 0 件の文言 | 一覧に行が 1 つも無いとき、一覧の場所に「やることはありません」を出す |
| 色 | 背景は明るいパステルの桃色（例 `#FFF4F8`）、カードは白に近い色、ボタンとチェック欄はパステルの紫・水色・黄緑などの淡い色。色は `style.css` の先頭に変数でまとめる |
| 角の丸み | カード・ボタン・入力欄・失敗の文言の枠の角を丸くする（半径 12px 以上。ボタンとチェック欄は丸） |
| 動き | 登録した行: 透明から現れて少し拡大して戻る「ふわっと現れる」動き（約 250 ミリ秒）。完了にしたとき: チェック欄が一度大きくなって戻る「弾む」動き（約 300 ミリ秒）。削除した行: 透明になりながら縮んで消える「ふわっと消える」動き（約 250 ミリ秒。終わったら行を取り除く。動きの終わりを受け取れないときも 400 ミリ秒後に取り除く）。動きは CSS のキーフレームで書き、行やチェック欄に動き用の印（クラス）を付けて始める |

#### Web API（画面とサーバーの間のインターフェース）

| DS-ID | パス | メソッド | 用途 |
|---|---|---|---|
| `DS-IF-LIST-TASKS-API` | `/api/tasks` | GET | やることを新しい順で全件返す |
| `DS-IF-CREATE-TASK-API` | `/api/tasks` | POST | やることを未完了で登録する |
| `DS-IF-UPDATE-TASK-API` | `/api/tasks/{id}` | PATCH | やることの状態（完了・未完了）を書き換える |
| `DS-IF-DELETE-TASK-API` | `/api/tasks/{id}` | DELETE | やることを削除する |

#### インターフェース仕様

| DS-ID | 入力とバリデーション | 出力 | エラー仕様 |
|---|---|---|---|
| `DS-IF-TASK-LIST-SCREEN` | 入力欄の文。最大 100 文字（入力欄が止める）。登録の前に前後の空白を取り除き、空なら API を呼ばずに何もしない（業務ルール「空のやることを登録しない」） | 一覧（文と状態の見た目）、0 件の文言、失敗の文言 | API の呼び出しが通信の失敗・10 秒の応答なし・成功以外の応答のどれかになったら、失敗の文言を出し、一覧は変えない。登録の失敗では入力欄の文を残す（業務ルール「保存の失敗を知らせる」）。画面を開いたときの一覧の読み込みに失敗したときは、一覧の場所を空のままにし、0 件の文言も失敗の文言も出さない（要件の失敗の文言は保存の失敗のためのものなので使わない） |
| `DS-IF-LIST-TASKS-API` | なし | 200。やることの出力の配列（並びは 3-1） | DB を読めないときは 500 |
| `DS-IF-CREATE-TASK-API` | JSON の `text`。前後の空白を取り除いてから、1〜100 文字かを確かめる（データ項目「文」、業務ルール「空のやることを登録しない」） | 201。登録したやることの出力（`done` は偽） | 空・空白だけ・100 文字を超える・`text` が無い・文字列でないときは 422。DB に書けないときは 500 |
| `DS-IF-UPDATE-TASK-API` | パスの `id`（整数）、JSON の `done`（真偽値） | 200。書き換えたあとのやることの出力 | `done` が無い・真偽値でないときは 422。`id` のやることが無いときは 404。DB に書けないときは 500 |
| `DS-IF-DELETE-TASK-API` | パスの `id`（整数） | 204（本文なし） | `id` のやることが無いときは 404。DB に書けないときは 500 |

#### 外部システム連携

外部システム連携は無い（要件定義書 3-3）。

#### 外部 DB 連携

外部 DB 連携は無い（SQLite のファイルはアプリの内部データ）。

### 4-2. 内部設計

#### 処理フロー

```mermaid
sequenceDiagram
    participant B as ブラウザの画面
    participant S as API
    participant R as TaskRepository
    participant D as SQLite
    B->>S: 一覧の取得
    S->>R: 全件を新しい順で読む
    R->>D: SELECT
    S-->>B: 一覧
    B->>B: 一覧を描く
    B->>B: 入力の前後の空白を取り除き、空なら終わる
    B->>S: 登録
    S->>S: 文の前後の空白を取り除き、1 から 100 文字かを確かめる
    S->>R: 未完了で追加
    R->>D: INSERT
    S-->>B: 登録したやること
    B->>B: 一番上に行を足し、入力欄を空にする
```

#### 各処理の役割

| 処理 | 役割 |
|---|---|
| 一覧の読み込み（画面） | 画面を開いたときに一覧の API を呼び、一覧を描く |
| 登録（画面） | 入力の前後の空白を取り除き、空なら何もしない。空でなければ登録の API を呼ぶ。成功したら一覧の一番上に「ふわっと現れる」行を足し、入力欄を空にして失敗の文言を隠す。失敗したら失敗の文言を出し、入力欄の文を残す |
| 完了の切り替え（画面） | 押された行の今の状態の逆を、完了の切り替えの API に送る。成功したら応答の状態で行の見た目を変え、完了になったときはチェック欄を弾ませる。失敗したら失敗の文言を出し、行の見た目を変えない |
| 削除（画面） | 削除の API を呼ぶ。成功したら行を「ふわっと消える」動きのあとで取り除き、行が 0 になったら 0 件の文言を出す。失敗したら失敗の文言を出し、行を残す |
| API | 入力を確かめ、TaskRepository を呼び、結果を JSON で返す |
| TaskRepository | SQLite への読み書きだけを行う |
| 起動時の初期化 | サーバーの起動時に、テーブルが無ければ作る |

バッチは無い。

## 5. クラス設計

### 5-1. クラス一覧

| DS-ID | クラス | 責務（1 文） | 主要属性 | 主要メソッド |
|---|---|---|---|---|
| `DS-CL-TASK-REPOSITORY` | TaskRepository | やることのテーブルへの読み書きを行う | DB ファイルのパス | テーブルの作成、全件の読み込み、追加、完了の設定、削除 |
| `DS-SC-TASK-CREATE-REQUEST` | TaskCreate | 登録の入力の文を、前後の空白を取り除いたうえで 1〜100 文字かを確かめる | `text` | （宣言だけ） |
| `DS-SC-TASK-UPDATE-REQUEST` | TaskUpdate | 完了の切り替えの入力の状態を表す | `done` | （宣言だけ） |
| `DS-SC-TASK-RESPONSE` | TaskOut | API が返すやること 1 件を表す | `id`、`text`、`done` | （宣言だけ） |

### 5-2. 関数・メソッド一覧

| DS-ID | 置き場所 | 名前 | 処理 |
|---|---|---|---|
| `DS-FN-TASK-REPOSITORY-INIT-SCHEMA` | TaskRepository | `init_schema` | DB ファイルの置き場所のフォルダが無ければ作り、DB の記録方式を WAL にし（3-2）、テーブル `tasks` が無ければ作る |
| `DS-FN-TASK-REPOSITORY-LIST-ALL` | TaskRepository | `list_all` | 全件を `created_at` の新しい順、同じなら `id` の大きい順で返す |
| `DS-FN-TASK-REPOSITORY-ADD` | TaskRepository | `add` | 受け取った文を、未完了・今の日時（UTC）で 1 行追加し、追加した行を返す |
| `DS-FN-TASK-REPOSITORY-SET-DONE` | TaskRepository | `set_done` | 指定の行の `done` を書き換え、書き換えた行を返す。行が無ければ「無い」を返す |
| `DS-FN-TASK-REPOSITORY-DELETE` | TaskRepository | `delete` | 指定の行を消し、消したかどうかを返す |
| `DS-IF-LIST-TASKS-API` | API のモジュール | `list_tasks` | 全件の読み込みを呼び、出力の配列にして返す |
| `DS-IF-CREATE-TASK-API` | API のモジュール | `create_task` | 確かめ済みの文で追加を呼び、201 で返す |
| `DS-IF-UPDATE-TASK-API` | API のモジュール | `update_task` | 完了の設定を呼び、無ければ 404、あれば 200 で返す |
| `DS-IF-DELETE-TASK-API` | API のモジュール | `delete_task` | 削除を呼び、消せなければ 404、消せたら 204 で返す |
| `DS-FN-LOAD-TASKS` | 画面のスクリプト | `loadTasks` | 一覧の API を呼び、一覧を描く処理に渡す |
| `DS-FN-RENDER-TASK-LIST` | 画面のスクリプト | `renderTaskList` | 受け取った配列の順に行を作って一覧を作り直し、0 件の文言の表示を切り替える。行の作り方（チェック欄・文・削除ボタン、完了の見た目）はこの処理の中の 1 か所にまとめ、登録で行を足すときも同じ作り方を使う |
| `DS-FN-SUBMIT-NEW-TASK` | 画面のスクリプト | `submitNewTask` | 4-2 の「登録（画面）」 |
| `DS-FN-TOGGLE-TASK` | 画面のスクリプト | `toggleTask` | 4-2 の「完了の切り替え（画面）」 |
| `DS-FN-DELETE-TASK` | 画面のスクリプト | `deleteTask` | 4-2 の「削除（画面）」 |
| `DS-FN-SHOW-SAVE-ERROR` | 画面のスクリプト | `showSaveError` | 失敗の文言を出す。隠すときも同じ関数で表示を切り替える（引数で出すか隠すかを受ける） |

API の呼び出し（10 秒で打ち切り、成功以外を失敗にそろえる）は、画面のスクリプトの中の内部関数 1 つにまとめ、登録・切り替え・削除・読み込みから共通に使う。

### 5-3. クラス図

```mermaid
classDiagram
    class TaskRepository {
        db_path
        init_schema()
        list_all()
        add(text)
        set_done(task_id, done)
        delete(task_id)
    }
    class TaskCreate {
        text
    }
    class TaskUpdate {
        done
    }
    class TaskOut {
        id
        text
        done
    }
    class API {
        list_tasks()
        create_task()
        update_task()
        delete_task()
    }
    API --> TaskRepository
    API --> TaskCreate
    API --> TaskUpdate
    API --> TaskOut
```

依存の向きは、API から TaskRepository と入出力のデータクラスへの一方向だけ。TaskRepository は API を知らない。

### 5-4. システム内メッセージ

システム内メッセージ（イベント）は無い。画面とサーバーのやり取りは 4-1 の Web API だけ。

## 6. エラーハンドリングとセキュリティ設計

### 6-1. エラーハンドリング

| 想定エラー | 起きる所 | 利用者への見え方 | ログ | 続行か中止か |
|---|---|---|---|---|
| 空・空白だけで登録しようとした | 画面 | 何も起きない（文言なし、入力欄はそのまま） | 出さない | 続行 |
| 登録の入力が不正（空・100 文字超など。画面を通さない呼び出し） | API | 422 を返す。画面からは起きない | uvicorn のアクセスログだけ | その要求だけ中止 |
| 指定のやることが無い（別の画面で消した後など） | API | 画面は失敗の文言を出す | uvicorn のアクセスログだけ | その要求だけ中止 |
| DB に読み書きできない | API | 500。画面は失敗の文言を出す（読み込みのときは一覧が空のまま） | uvicorn のエラーログ（例外の内容） | その要求だけ中止、サーバーは動き続ける |
| サーバーにつながらない・10 秒応答が無い | 画面 | 失敗の文言を出し、一覧は変えない。登録では入力欄の文を残す | 出さない | 続行（利用者がもう一度操作する） |

### 6-2. 認証

認証は無い。アプリ自身はログインの機能を持たず、基盤の関門の公開（登録直後は持ち主だけが開ける）に任せる。アプリは関門が付ける利用者の情報（X-Platform-Identity など）を検証しない。

### 6-3. 認可

認可は無い（利用者は 1 人で、権限の区別を持たない）。

### 6-4. 監査ログ

監査ログは無い（要件定義書 6 章で不要）。

### 6-5. その他のセキュリティ対策

- 画面は、やることの文を HTML として解釈させず、文字として表示する（文の中のタグが画面で動かないようにするため）。
- アプリのポートには、基盤の関門を通してだけ届く（この環境のポートを関門が中継する）。

## 7. コード設計

### 7-1. ディレクトリ構成

```
/（リポジトリ直下）
├── src/
│   └── todo_app/
│       └── static/
├── tests/
├── e2e/
│   └── results/
├── docs/
└── scripts/
    └── isdd/
```

- `src/todo_app/` は `__init__.py` を置かない名前空間パッケージにする（中身の無いファイルを作らないため）。
- `scripts/isdd/` は `isdd-setup` が作る。

### 7-2. ファイル一覧

| DS-ID | ファイル | 役割 | 含まれるクラス | 実現する設計 ID |
|---|---|---|---|---|
| `DS-MD-MAIN` | `src/todo_app/main.py` | FastAPI のアプリを作り、起動時に TaskRepository のテーブルを作り、4 つの API と `/` の静的ファイルの配信を登録する。DB ファイルのパスは環境変数から読む | なし | `DS-IF-LIST-TASKS-API`, `DS-IF-CREATE-TASK-API`, `DS-IF-UPDATE-TASK-API`, `DS-IF-DELETE-TASK-API` |
| `DS-MD-SCHEMAS` | `src/todo_app/schemas.py` | API の入出力のデータクラスを定める | TaskCreate、TaskUpdate、TaskOut | `DS-SC-TASK-CREATE-REQUEST`, `DS-SC-TASK-UPDATE-REQUEST`, `DS-SC-TASK-RESPONSE` |
| `DS-MD-REPOSITORY` | `src/todo_app/repository.py` | SQLite への読み書き | TaskRepository | `DS-CL-TASK-REPOSITORY`, `DS-FN-TASK-REPOSITORY-INIT-SCHEMA`, `DS-FN-TASK-REPOSITORY-LIST-ALL`, `DS-FN-TASK-REPOSITORY-ADD`, `DS-FN-TASK-REPOSITORY-SET-DONE`, `DS-FN-TASK-REPOSITORY-DELETE` |
| `DS-MD-APP-JS` | `src/todo_app/static/app.js` | 画面の操作と API の呼び出し | なし | `DS-FN-LOAD-TASKS`, `DS-FN-RENDER-TASK-LIST`, `DS-FN-SUBMIT-NEW-TASK`, `DS-FN-TOGGLE-TASK`, `DS-FN-DELETE-TASK`, `DS-FN-SHOW-SAVE-ERROR` |

対応表の対象外（`DS-MD-*` を付けない）:

| ファイル | 役割 | 設計での扱い |
|---|---|---|
| `src/todo_app/static/index.html` | 画面の骨組み | やること一覧画面の説明に含める |
| `src/todo_app/static/style.css` | 色・角の丸み・動き | やること一覧画面の説明に含める |
| `compose.yaml`、`Dockerfile`、`requirements.txt` | 起動と依存 | 第 9 章の起動の設計に含める |
| `tests/requirements.txt`、`e2e/Dockerfile`、`e2e/requirements.txt` | テストの依存 | 第 8 章のテスト環境の設計に含める |
| `tests/`・`e2e/` の下のテストファイルと `conftest.py` | テスト | 対応表では E2E のテスト関数だけを `DS-TS` の行で結ぶ |

### 7-3. 対応表の粒度と依存の規則

- 対応表の粒度: `class`。理由: 薄い CRUD で、公開関数のうち追う価値のあるものは設計書に `DS-FN`・`DS-IF` として挙げてあり、それ以外を関数単位で追う価値が小さいため。`isdd-setup` には `--granularity class`、`--src src`、`--tests e2e` を渡す。
- 依存の規則は無い（業務のコードは `src/todo_app` の 1 つのディレクトリにまとまり、外部連携も無いため）。

### 7-4. コーディング規約

| 対象 | 規約 |
|---|---|
| Python | PEP 8 に従う。関数とメソッドに型ヒントを付ける。SQL の値はプレースホルダで渡し、文字列をつなげて SQL を作らない。DB の接続は操作ごとに開いて閉じる |
| JavaScript | ブラウザがそのまま読める形で書く（ビルドしない）。`const`・`let` を使い、`var` を使わない。やることの文は `textContent` で入れ、`innerHTML` に入れない |
| CSS | 色・角の丸み・動きの長さは先頭の変数にまとめ、各部品はその変数を使う |
| 文言 | 画面の文言は要件定義書の文のとおりに書く（「やること」「追加」「削除」「やることはありません」「保存できませんでした。もう一度お試しください」） |

- コードには要件 ID・設計 ID を書かない。設計 ID とコードの対応は、実装時に `docs/trace_map.md`（対応表）へ記録する。

## 8. テスト設計

### 8-1. テストの種類と方針

| 種類 | 目的 | 方法 |
|---|---|---|
| 単体テスト | TaskRepository の各メソッドと、入力のデータクラスの確かめ（前後の空白の除去、0 文字・101 文字の拒否）が正しいこと | pytest。一時フォルダの SQLite ファイルを使う（`tests/`） |
| 結合テスト | 4 つの API が、正常の入力と異常の入力（空・空白だけ・101 文字・無い `id`・`done` の型違い）で 4-1 のとおりに応答すること。登録 → 一覧 → 切り替え → 削除の順に呼んで一覧が正しいこと | pytest と FastAPI の TestClient（httpx）。一時フォルダの SQLite ファイルを使う（`tests/`） |
| 総合テスト・E2E | 要件定義書第 7 章のシナリオを、本物のブラウザで画面から確かめる | Playwright for Python と pytest-playwright（`e2e/`）。8-2 |

- 単体テスト・結合テストの実行コマンド: `docker compose --profile test run --rm --build unit`
- テストの依存（pytest、httpx）は `tests/requirements.txt` に、実装時点の最新の安定版に固定して書く。
- 実現する設計要素が無い非機能要件（応答時間 1 秒、PC のブラウザ）は、E2E のシナリオで確かめる（8-2）。
- 非機能・データ・運用の要件の確かめ方:

| 要件 | 確かめ方 |
|---|---|
| サーバーに保存、削除するまで残す、PC のブラウザ | E2E（保存したやることが残ることのシナリオ）。PC のブラウザは 8-5 でも確かめる |
| やることのエンティティ、状態の遷移 2 つ | E2E（登録と一覧、完了の切り替えのシナリオ） |
| 応答時間 1 秒、パステルで角の丸い見た目、軽い動き | E2E（見た目・動き・速さのシナリオ） |
| 自分だけが使う、自分だけの URL で公開 | 8-5（基盤の関門の設定のため、自動テストで確かめられない） |

### 8-2. E2E テストのシナリオ

外部連携が無いため、モードは設けない。各テストは始めに一覧の API と削除の API を使ってやることを全件消し、前提のやることを登録の API と完了の切り替えの API で作ってから画面を開く。

| DS-ID | 目的 | 前提条件 | 手順 | 期待結果 |
|---|---|---|---|---|
| `DS-TS-ADD-AND-LIST-E2E` | 登録と一覧表示を確かめる | やることが 0 件 | 1. 画面を開く 2. 「牛乳を買う」を入力して Enter キー 3. 「電気代を払う」を入力して追加ボタン 4. 「牛乳を買う」を入力して Enter キー 5. 101 文字の文を、貼り付けと同じ入れ方（ブラウザへの文字の一括挿入。入力欄の最大文字数が効く）で入力欄に入れる | 1 で「やることはありません」が出る。2〜4 のたびに入力欄が空になり、一覧は上から「牛乳を買う」「電気代を払う」「牛乳を買う」で、どれも未完了の見た目。5 で入力欄の値が先頭の 100 文字 |
| `DS-TS-EMPTY-INPUT-REJECTED-E2E` | 空のやることが登録されないことを確かめる | やることが 0 件 | 1. 入力欄が空のまま Enter キー 2. 空白だけを入力して追加ボタン 3. 「  卵を買う  」を入力して Enter キー | 1・2 のあと一覧は 0 件のままで、失敗の文言は出ず、登録の API が呼ばれていない。3 で一覧に「卵を買う」（前後の空白なし）が 1 件出る |
| `DS-TS-TOGGLE-DONE-E2E` | 完了と未完了の切り替えを確かめる | 未完了の「牛乳を買う」が 1 件 | 1. チェック欄を押す 2. もう一度押す | 1 でチェック欄に印、文に打ち消し線が付き、行が一覧に残る。画面を開き直しても完了のまま。2 で未完了の見た目に戻り、開き直しても未完了のまま |
| `DS-TS-DELETE-E2E` | 削除を確かめる | 未完了の「牛乳を買う」と完了の「電気代を払う」 | 1. 「電気代を払う」の削除ボタン 2. 「牛乳を買う」の削除ボタン | 確認のダイアログは出ない（ダイアログが出たらテストを失敗にする）。押した行が一覧から消える。2 のあと「やることはありません」が出る。開き直しても 0 件 |
| `DS-TS-PERSISTENCE-E2E` | 保存したやることが残ることを確かめる | 未完了の「牛乳を買う」と完了の「電気代を払う」（「牛乳を買う」を後に登録） | 1. ブラウザのコンテキスト（閉じると保存領域も消える、ブラウザ 1 つ分の状態）を閉じ、新しいコンテキストで画面を開く 2. 別に起動したブラウザ（保存領域を共有しない新しいブラウザのプロセス）で同じ URL を開く | 1・2 とも、上から未完了の「牛乳を買う」、完了の「電気代を払う」が表示される |
| `DS-TS-SAVE-FAILURE-E2E` | 保存に失敗したときの見え方を確かめる | 未完了の「牛乳を買う」が 1 件。画面を開いたあと、ブラウザの通信の差し替えで `/api/` への要求をすべて通信の失敗にする（サーバーにつながらない状態） | 1. 「卵を買う」を入力して Enter キー 2. 「牛乳を買う」のチェック欄を押す 3. 「牛乳を買う」の削除ボタン | どの操作のあとも「保存できませんでした。もう一度お試しください」が見え、一覧は未完了の「牛乳を買う」1 件のまま。1 のあと入力欄に「卵を買う」が残る |
| `DS-TS-LOOK-AND-SPEED-E2E` | 見た目・動き・速さを確かめる | やることが 50 件（API で登録） | 1. 画面を開く 2. 1 件登録する 3. 1 件を完了にする 4. 1 件を削除する | 1 で、ページの背景色の明るさ（HSL の L）が 90% 以上で彩度が 0 より大きく、カード・ボタン・入力欄の角の丸み（計算後の `border-radius`）が 12px 以上。2 で足した行に「ふわっと現れる」動き、3 でチェック欄に「弾む」動き、4 で消える行に「ふわっと消える」動きが付く（計算後の `animation-name` で確かめる）。2〜4 とも、押してから画面に反映するまで 1 秒以内（2・3 は行の表示が変わるまで、4 は行が消えるまで） |

### 8-3. E2E の実行手段

- Web の GUI なので、ブラウザ自動化ツールとして Playwright for Python 1.65.2 と pytest-playwright 0.10.0 を使い、Chromium で動かす（第 1 章、承認 2026-12-01）。この環境の CPU は arm64 で、Google Chrome と Microsoft Edge の Linux 版は arm64 に無いため、同じ描画エンジンの Chromium で確かめる。実物の Chrome・Edge での確認は 8-5 で行う。
- 実行形態がコンテナなので、テスト用のサービスを compose に置き、通常の起動では動かないプロファイル `e2e` にする（第 9 章の compose）。
  - `app-e2e`: アプリと同じイメージで、SQLite のファイルをコンテナの中の一時的な場所に置く（利用者のデータを消さないため）。`./src` を読み取り専用でマウントし、コードの変更をすぐ反映する。一覧の API が応答することを確かめる healthcheck を持つ。
  - `e2e`: `e2e/Dockerfile`（`mcr.microsoft.com/playwright/python:v1.65.2-noble` に `e2e/requirements.txt` の playwright 1.65.2・pytest-playwright 0.10.0 を入れる）でビルドする。`./e2e` をマウントしてテストコードをすぐ反映する。`app-e2e` の healthcheck が通ってから動く。アプリの URL は環境変数 `APP_BASE_URL`（`http://app-e2e:8000`）で渡す。結果のファイルが作業フォルダの持ち主のものになるよう、利用者 ID 1000 で動かし、`HOME` を `/tmp` にする。

### 8-4. E2E の実行コマンドと運用

- 実行コマンド: `docker compose --profile e2e up --build --force-recreate --abort-on-container-exit --exit-code-from e2e app-e2e e2e`
  - `app-e2e` を作り直して空の DB で始め、`e2e` が終わると両方を止め、`e2e` の終了コードを返す。
  - `e2e` サービスのコマンドは `python -m pytest -p no:cacheprovider e2e --junitxml=e2e/results/e2e.xml`（作業フォルダの外に書けないキャッシュを作らない）。
- 結果: pytest の JUnit XML を `e2e/results/e2e.xml` に出す（テスト実行系は pytest。照合は関数単位）。`e2e/results/` は git 管理外。
- テスト資産は `e2e/` に置く。8-2 の各シナリオは、実装時に対応表の `DS-TS` の行でテスト関数（`e2e/...::関数名`）に結ぶ。
- 実行しないテストを skip にしない。全件を上のコマンドで実行する。
- テスト実行時の URL は compose 内のサービス名（`app-e2e`）で書く。
- 外部連携が無いため、モック・mock / real のモードは無い。
- 実装時の必須ゴールは E2E の全件通過。失敗したら修正と再実行を繰り返し、全件成功まで続ける。

### 8-5. テスト以外で確かめる要件

| RQ-ID | 確認方法 | 確認結果 | 確認日 |
|---|---|---|---|
| `RQ-OP-PRIVATE-URL-PUBLISHING` | `applab app add` で登録したあと、登録の結果に出た URL を持ち主がブラウザで開き、やること一覧画面が表示されることを見る | 未確認 | ― |
| `RQ-NF-PERSONAL-ACCESS-ONLY` | 公開の一覧（`applab app list` など）で、このアプリを開ける人が持ち主だけであることを見る。アプリにログインの画面が無いことを見る | 確認済み（`applab app list` で「指定した人だけ」、開ける人を足していない。画面にログインが無いことは画面の写真で確認） | 2026-12-01 |
| `RQ-NF-PC-BROWSER` | 手元の PC の Google Chrome と Microsoft Edge の最新版で公開の URL を開き、登録・完了の切り替え・削除ができることを見る（E2E は Chromium で行うため、実物のブラウザでの確認を足す） | 未確認 | ― |

## 9. 運用設計

| DS-ID | 運用の設計要素 | 内容 |
|---|---|---|
| `DS-OP-COMPOSE-STARTUP` | 起動 | リポジトリ直下の `compose.yaml` で起動する。`docker compose up -d --build` で `app` だけが動く |
| `DS-OP-DB-INIT` | 初期化 | サーバーの起動時に、DB のファイルとテーブルが無ければ作る。初期データは無い。認証が無いので初期ユーザーは無い |
| `DS-OP-SETTINGS` | 設定値 | 下の環境変数の表 |
| `DS-OP-PRIVATE-PUBLISH` | 公開 | アプリを起動したあと、`applab app add todo 8000` でこの環境の 8000 番を公開アプリ「todo」として登録する。登録直後は持ち主だけが開ける。開ける人を増やす操作はしない |
| `DS-OP-TEST-PROFILES` | テスト環境 | compose のプロファイル `test`（`unit`）と `e2e`（`app-e2e`・`e2e`）。通常の起動では動かない（8-1、8-3） |

### 9-1. compose の定義

```yaml
services:
  app:
    build:
      context: .
      target: app
    ports:
      - "8000:8000"
    environment:
      TODO_DB_PATH: /data/todo.db
    volumes:
      - todo-data:/data
    restart: unless-stopped
  unit:
    build:
      context: .
      target: test
    profiles: ["test"]
    volumes:
      - ./src:/app/src
      - ./tests:/app/tests
    command: python -m pytest tests
  app-e2e:
    build:
      context: .
      target: app
    profiles: ["e2e"]
    environment:
      TODO_DB_PATH: /tmp/todo-e2e/todo.db
    volumes:
      - ./src:/app/src:ro
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/tasks')"]
      interval: 2s
      timeout: 2s
      retries: 15
  e2e:
    build: ./e2e
    profiles: ["e2e"]
    depends_on:
      app-e2e:
        condition: service_healthy
    environment:
      APP_BASE_URL: http://app-e2e:8000
      HOME: /tmp
    user: "1000:1000"
    working_dir: /work
    volumes:
      - ./e2e:/work/e2e
    command: python -m pytest -p no:cacheprovider e2e --junitxml=e2e/results/e2e.xml
volumes:
  todo-data:
```

- `Dockerfile` は 2 段にする。段 `app`: `python:3.14-slim` に `requirements.txt`（fastapi 0.165.0、uvicorn 0.55.0）を入れ、`src` を `/app/src` に置き、`PYTHONPATH` を `/app/src` にして、`uvicorn todo_app.main:app --host 0.0.0.0 --port 8000` で起動する。段 `test`: 段 `app` に `tests/requirements.txt` を足し、`tests` を `/app/tests` に置く。
- `app` だけが `ports` と `restart: unless-stopped` を持つ。テスト用のサービスはどちらも持たない。

### 9-2. 設定値・環境変数

| 名前 | 用途 | 既定値 | 必須か |
|---|---|---|---|
| `TODO_DB_PATH` | SQLite のファイルのパス | `/data/todo.db` | 任意（compose で `/data/todo.db` を渡す） |
| `APP_BASE_URL` | E2E が開くアプリの URL（`e2e` サービスだけ） | `http://app-e2e:8000` | E2E では必須 |

秘密の情報は無い（`.env` は使わない）。

### 9-3. バックアップ・データ移行・可用性

- バックアップは無い（要件定義書 6 章で不要）。データは名前付きボリューム `todo-data` にあり、コンテナを作り直しても残る。
- データ移行は無い（要件定義書 5 章）。
- 可用性の要求は無い。止まったときは第 10 章の障害対応で再起動する。

### 9-4. README

起動方法（`docker compose up -d --build`、公開の `applab app add todo 8000`）、画面の操作の説明、テストの実行コマンド（8-1、8-4）を README.md に書く。

## 10. ログ・監視・アラート・障害対応設計

- ログ: ログの設計は必須ではないため、ログの種類と内容の記述は行わない（uvicorn の標準のアクセスログとエラーログを標準出力に出し、`docker compose logs app` で見る）。
- 監視・アラート: 監視・アラートの設計は必須ではないため、監視・アラートの内容と対応方法の記述は行わない。

| DS-ID | 想定する障害 | 検知の方法 | 対応手順 | 復旧の確認方法 |
|---|---|---|---|---|
| `DS-OP-FAILURE-RECOVERY` | アプリが止まった・画面が開けない | 利用者が URL を開けない、または操作のたびに失敗の文言が出る | `docker compose ps` で `app` の状態を見て、`docker compose logs app` でエラーを見る。`docker compose up -d app` で起こし直す（名前付きボリュームのデータは残る）。環境の停止・再開のあとは `restart: unless-stopped` で自動で動き出す | URL を開いて一覧が表示され、1 件の登録ができる |
| `DS-OP-FAILURE-RECOVERY` | ディスクが足りず DB に書けない | 操作のたびに失敗の文言が出て、`docker compose logs app` に書き込みのエラーが出る | 使っていないイメージとコンテナを、消えるものを持ち主に伝えて確かめてから `docker system prune` で片づけ、`docker compose up -d app` で起こし直す | 1 件の登録ができる |

## 11. 要件と設計の対応表

| DS-ID | 対応要件ID |
|---|---|
| `DS-SC-TASK` | `RQ-DT-TASK`, `RQ-DT-SERVER-SIDE-STORAGE`, `RQ-DT-TASK-RETENTION` |
| `DS-SC-TASK-CREATE-REQUEST` | `RQ-FT-ADD-TASK`, `RQ-FT-REJECT-EMPTY-TASK`, `RQ-DT-TASK` |
| `DS-SC-TASK-UPDATE-REQUEST` | `RQ-FT-TOGGLE-TASK-DONE`, `RQ-DT-TASK-STATE-TO-DONE`, `RQ-DT-TASK-STATE-TO-OPEN` |
| `DS-SC-TASK-RESPONSE` | `RQ-FT-LIST-TASKS`, `RQ-DT-TASK` |
| `DS-IF-TASK-LIST-SCREEN` | `RQ-UI-TASK-LIST-SCREEN`, `RQ-NF-PASTEL-ROUNDED-LOOK`, `RQ-NF-ACTION-ANIMATION`, `RQ-NF-PC-BROWSER` |
| `DS-IF-LIST-TASKS-API` | `RQ-FT-LIST-TASKS` |
| `DS-IF-CREATE-TASK-API` | `RQ-FT-ADD-TASK`, `RQ-FT-REJECT-EMPTY-TASK` |
| `DS-IF-UPDATE-TASK-API` | `RQ-FT-TOGGLE-TASK-DONE`, `RQ-DT-TASK-STATE-TO-DONE`, `RQ-DT-TASK-STATE-TO-OPEN` |
| `DS-IF-DELETE-TASK-API` | `RQ-FT-DELETE-TASK` |
| `DS-CL-TASK-REPOSITORY` | `RQ-FT-ADD-TASK`, `RQ-FT-LIST-TASKS`, `RQ-FT-TOGGLE-TASK-DONE`, `RQ-FT-DELETE-TASK`, `RQ-DT-SERVER-SIDE-STORAGE` |
| `DS-FN-TASK-REPOSITORY-INIT-SCHEMA` | `RQ-DT-SERVER-SIDE-STORAGE` |
| `DS-FN-TASK-REPOSITORY-LIST-ALL` | `RQ-FT-LIST-TASKS` |
| `DS-FN-TASK-REPOSITORY-ADD` | `RQ-FT-ADD-TASK`, `RQ-DT-TASK` |
| `DS-FN-TASK-REPOSITORY-SET-DONE` | `RQ-FT-TOGGLE-TASK-DONE`, `RQ-DT-TASK-STATE-TO-DONE`, `RQ-DT-TASK-STATE-TO-OPEN` |
| `DS-FN-TASK-REPOSITORY-DELETE` | `RQ-FT-DELETE-TASK` |
| `DS-FN-LOAD-TASKS` | `RQ-FT-LIST-TASKS` |
| `DS-FN-RENDER-TASK-LIST` | `RQ-FT-LIST-TASKS`, `RQ-UI-TASK-LIST-SCREEN` |
| `DS-FN-SUBMIT-NEW-TASK` | `RQ-FT-ADD-TASK`, `RQ-FT-REJECT-EMPTY-TASK`, `RQ-FT-NOTIFY-SAVE-FAILURE`, `RQ-NF-ACTION-ANIMATION` |
| `DS-FN-TOGGLE-TASK` | `RQ-FT-TOGGLE-TASK-DONE`, `RQ-FT-NOTIFY-SAVE-FAILURE`, `RQ-NF-ACTION-ANIMATION` |
| `DS-FN-DELETE-TASK` | `RQ-FT-DELETE-TASK`, `RQ-FT-NOTIFY-SAVE-FAILURE`, `RQ-NF-ACTION-ANIMATION` |
| `DS-FN-SHOW-SAVE-ERROR` | `RQ-FT-NOTIFY-SAVE-FAILURE` |
| `DS-MD-MAIN` | `RQ-FT-ADD-TASK`, `RQ-FT-LIST-TASKS`, `RQ-FT-TOGGLE-TASK-DONE`, `RQ-FT-DELETE-TASK`, `RQ-FT-REJECT-EMPTY-TASK`, `RQ-UI-TASK-LIST-SCREEN` |
| `DS-MD-SCHEMAS` | `RQ-FT-ADD-TASK`, `RQ-FT-REJECT-EMPTY-TASK`, `RQ-FT-TOGGLE-TASK-DONE`, `RQ-FT-LIST-TASKS` |
| `DS-MD-REPOSITORY` | `RQ-FT-ADD-TASK`, `RQ-FT-LIST-TASKS`, `RQ-FT-TOGGLE-TASK-DONE`, `RQ-FT-DELETE-TASK`, `RQ-DT-SERVER-SIDE-STORAGE` |
| `DS-MD-APP-JS` | `RQ-FT-ADD-TASK`, `RQ-FT-LIST-TASKS`, `RQ-FT-TOGGLE-TASK-DONE`, `RQ-FT-DELETE-TASK`, `RQ-FT-REJECT-EMPTY-TASK`, `RQ-FT-NOTIFY-SAVE-FAILURE`, `RQ-UI-TASK-LIST-SCREEN` |
| `DS-TS-ADD-AND-LIST-E2E` | `RQ-TS-VERIFY-ADD-AND-LIST` |
| `DS-TS-EMPTY-INPUT-REJECTED-E2E` | `RQ-TS-VERIFY-EMPTY-INPUT-REJECTED` |
| `DS-TS-TOGGLE-DONE-E2E` | `RQ-TS-VERIFY-TOGGLE-DONE` |
| `DS-TS-DELETE-E2E` | `RQ-TS-VERIFY-DELETE` |
| `DS-TS-PERSISTENCE-E2E` | `RQ-TS-VERIFY-PERSISTENCE` |
| `DS-TS-SAVE-FAILURE-E2E` | `RQ-TS-VERIFY-SAVE-FAILURE` |
| `DS-TS-LOOK-AND-SPEED-E2E` | `RQ-TS-VERIFY-LOOK-AND-SPEED`, `RQ-NF-RESPONSE-TIME-1S` |
| `DS-OP-COMPOSE-STARTUP` | `RQ-OP-PRIVATE-URL-PUBLISHING`, `RQ-DT-SERVER-SIDE-STORAGE` |
| `DS-OP-DB-INIT` | `RQ-DT-SERVER-SIDE-STORAGE` |
| `DS-OP-SETTINGS` | `RQ-DT-SERVER-SIDE-STORAGE` |
| `DS-OP-PRIVATE-PUBLISH` | `RQ-OP-PRIVATE-URL-PUBLISHING`, `RQ-NF-PERSONAL-ACCESS-ONLY` |
| `DS-OP-TEST-PROFILES` | `RQ-TS-VERIFY-ADD-AND-LIST`, `RQ-TS-VERIFY-EMPTY-INPUT-REJECTED`, `RQ-TS-VERIFY-TOGGLE-DONE`, `RQ-TS-VERIFY-DELETE`, `RQ-TS-VERIFY-PERSISTENCE`, `RQ-TS-VERIFY-SAVE-FAILURE`, `RQ-TS-VERIFY-LOOK-AND-SPEED` |
| `DS-OP-FAILURE-RECOVERY` | `RQ-OP-PRIVATE-URL-PUBLISHING`, `RQ-DT-SERVER-SIDE-STORAGE` |

### 11-1. 除外要件

除外要件は無い。
