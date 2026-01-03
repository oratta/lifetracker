## ADDED Requirements

### Requirement: Log Preprocessing

システムはAPIコスト最適化のため、ログを前処理してから日報生成しなければならない（SHALL）。

#### Scenario: Group consecutive entries

- **WHEN** 日報生成を開始する
- **THEN** 連続する同一アプリ/ウィンドウのエントリをグループ化する
- **AND** 各グループの開始時刻と終了時刻を記録する

#### Scenario: Remove duplicate OCR text

- **WHEN** エントリをグループ化する
- **THEN** 類似するOCRテキストを重複として除去する
- **AND** 各グループから代表的なテキストのみを保持する

#### Scenario: Summarize by time period

- **WHEN** 前処理が完了する
- **THEN** 時間帯ごと（例: 午前/午後）にアクティビティを要約する
- **AND** APIに送信するトークン数を削減する（目標: 180,000→10,000トークン）

### Requirement: Daily Report Generation

システムは前処理済みログからAIを使用して日報を生成しなければならない（SHALL）。

#### Scenario: Generate report from preprocessed logs

- **WHEN** ユーザーがgenerate_report.pyを実行する
- **THEN** 当日のlog_YYYYMMDD.jsonlを読み込む
- **AND** ログを前処理（グループ化・重複除去）する
- **AND** Claude APIで前処理済みデータから日報を生成する
- **AND** report_YYYYMMDD.mdとして保存する

#### Scenario: No logs available

- **WHEN** 当日のログファイルが存在しない
- **THEN** エラーメッセージを表示する
- **AND** 日報は生成しない

#### Scenario: Empty log file

- **WHEN** ログファイルが空である
- **THEN** 警告メッセージを表示する
- **AND** 空の日報を生成するか、生成をスキップする

### Requirement: Dry Run Mode

システムはAPI呼び出しなしで日報生成をプレビューできなければならない（SHALL）。

#### Scenario: Preview without API call

- **WHEN** `--dry-run`オプション付きで実行する
- **THEN** ログファイルの内容を表示する
- **AND** Claude APIを呼び出さない
- **AND** 日報ファイルを作成しない

### Requirement: Markdown Output

システムはMarkdown形式で日報を出力しなければならない（SHALL）。

#### Scenario: Generate markdown report

- **WHEN** 日報を生成する
- **THEN** Markdown形式でフォーマットする
- **AND** `~/.worklog/report_YYYYMMDD.md`に保存する

#### Scenario: Obsidian compatible format

- **WHEN** 日報を生成する
- **THEN** Obsidianで表示可能なMarkdown形式とする
- **AND** フロントマターやウィキリンクは使用しない（シンプルなMarkdown）

### Requirement: API Key Configuration

システムは環境変数からClaude APIキーを読み込まなければならない（SHALL）。

#### Scenario: Read API key from environment

- **WHEN** generate_report.pyを実行する
- **THEN** 環境変数`ANTHROPIC_API_KEY`からAPIキーを読み込む

#### Scenario: Missing API key

- **WHEN** `ANTHROPIC_API_KEY`が設定されていない
- **THEN** エラーメッセージを表示する
- **AND** 日報生成を中止する

### Requirement: Date Selection

システムは指定した日付の日報を生成できなければならない（SHALL）。

#### Scenario: Generate report for specific date

- **WHEN** 日付オプションを指定して実行する
- **THEN** 指定日のログファイルを読み込む
- **AND** 指定日の日報を生成する

#### Scenario: Default to today

- **WHEN** 日付オプションを指定しない
- **THEN** 当日のログファイルを使用する
