## ADDED Requirements

### Requirement: Screenshot Capture

システムは毎分、接続された全ディスプレイのスクリーンショットを個別に撮影しなければならない（SHALL）。

#### Scenario: Multi-display capture

- **WHEN** launchdによりworklog_capture.pyが実行される
- **THEN** 接続されているディスプレイ数を検出する
- **AND** 各ディスプレイを`screencapture -D <n>`で個別にキャプチャする
- **AND** 各一時ファイルは処理後に削除される

#### Scenario: Single display

- **WHEN** ディスプレイが1台のみ接続されている
- **THEN** そのディスプレイのみをキャプチャする

#### Scenario: Screen locked

- **WHEN** スクリーンがロックされている
- **THEN** スクリーンショットは黒い画像となる
- **AND** OCRテキストは空になる

### Requirement: Active Window Detection

システムはスクリーンショット撮影時に、アクティブなウィンドウの情報を取得しなければならない（SHALL）。

#### Scenario: Get active window info

- **WHEN** スクリーンショットを撮影する
- **THEN** AppleScriptでアクティブアプリケーション名を取得する
- **AND** アクティブウィンドウのタイトルを取得する

#### Scenario: No active window

- **WHEN** デスクトップが表示されている
- **THEN** アプリケーション名は「Finder」となる
- **AND** ウィンドウタイトルは空または「Desktop」となる

### Requirement: OCR Processing

システムはスクリーンショットからテキストを抽出しなければならない（SHALL）。

#### Scenario: Extract text from screenshot

- **WHEN** スクリーンショットが撮影される
- **THEN** macOS Vision Framework（ocrmac）でOCR処理を行う
- **AND** 抽出されたテキストをログに保存する

#### Scenario: No text detected

- **WHEN** スクリーンショットにテキストがない
- **THEN** OCRテキストは空文字列となる
- **AND** ログエントリは正常に作成される

### Requirement: Day Boundary for Logging

システムは深夜3時を1日の境界としてログファイルを管理しなければならない（SHALL）。

#### Scenario: Determine log file date

- **WHEN** ログエントリを保存する
- **THEN** 現在時刻が3時未満の場合は前日の日付をファイル名に使用する
- **AND** 3時以降の場合は当日の日付をファイル名に使用する

#### Scenario: Day boundary crossing

- **WHEN** 深夜3時を跨いでキャプチャが実行される
- **THEN** 3時以降は新しい日付のログファイルに書き込む

### Requirement: Activity Log Storage

システムは作業ログをJSONL形式で保存しなければならない（SHALL）。

#### Scenario: Append log entry

- **WHEN** 各ディスプレイのOCR処理が完了する
- **THEN** 論理日付に基づいた`~/.worklog/log_YYYYMMDD.jsonl`にエントリを追記する
- **AND** エントリにはtimestamp, display_id, app, window_title, ocr_textが含まれる

#### Scenario: First entry of the day

- **WHEN** その論理日付の最初のログエントリである
- **THEN** 新しいログファイル`log_YYYYMMDD.jsonl`が作成される

#### Scenario: Log directory missing

- **WHEN** `~/.worklog/`ディレクトリが存在しない
- **THEN** ディレクトリを自動作成する
- **AND** ログファイルを正常に作成する

### Requirement: Automatic Scheduling

システムはlaunchdにより毎分自動実行されなければならない（SHALL）。

#### Scenario: Run on login

- **WHEN** ユーザーがログインする
- **THEN** launchdがworklog_capture.pyを開始する
- **AND** 以降60秒ごとに実行される

#### Scenario: System restart

- **WHEN** システムが再起動される
- **THEN** ログイン後にlaunchdが自動的にスケジュールを再開する

### Requirement: Privacy Protection

システムはスクリーンショット画像をOCR処理後に即削除しなければならない（SHALL）。

#### Scenario: Delete temporary screenshot

- **WHEN** OCR処理が完了する
- **THEN** 一時スクリーンショットファイルを削除する
- **AND** ディスクに画像データが残らない
