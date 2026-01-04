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

### Requirement: Day Boundary Management

システムは深夜3時を1日の境界として管理しなければならない（SHALL）。

#### Scenario: Calculate logical date

- **WHEN** 日報生成を実行する
- **THEN** 現在時刻が3時未満の場合は前日の論理日付を使用する
- **AND** 3時以降の場合は当日の論理日付を使用する

#### Scenario: Automatic mode date calculation

- **WHEN** `--auto`オプションで深夜3時に実行される
- **THEN** 直前に終了した論理日付（前日）のログを対象とする

### Requirement: Automatic Report Generation

システムはlaunchdにより深夜3時に日報を自動生成しなければならない（SHALL）。

#### Scenario: Scheduled automatic execution

- **WHEN** 深夜3時になる
- **THEN** launchdがgenerate_report.py --autoを実行する
- **AND** 前日の論理日付のログから日報を生成する

#### Scenario: Manual execution still available

- **WHEN** ユーザーが手動でgenerate_report.pyを実行する
- **THEN** 指定された日付（またはデフォルト）の日報を生成する

### Requirement: Daily Report Generation

システムは前処理済みログからAIを使用して日報を生成しなければならない（SHALL）。

#### Scenario: Generate report from preprocessed logs

- **WHEN** 日報生成を実行する
- **THEN** 対象日のlog_YYYYMMDD.jsonlを読み込む
- **AND** ログを前処理（グループ化・重複除去）する
- **AND** 生産性スコアを計算する
- **AND** Claude APIで前処理済みデータとスコアから日報を生成する
- **AND** HTMLダッシュボードとして保存する

#### Scenario: No logs available

- **WHEN** 対象日のログファイルが存在しない
- **THEN** エラーメッセージを表示する
- **AND** 日報は生成しない

#### Scenario: Empty log file

- **WHEN** ログファイルが空である
- **THEN** 警告メッセージを表示する
- **AND** スコア0の日報を生成するか、生成をスキップする

### Requirement: Dry Run Mode

システムはAPI呼び出しなしで日報生成をプレビューできなければならない（SHALL）。

#### Scenario: Preview without API call

- **WHEN** `--dry-run`オプション付きで実行する
- **THEN** ログファイルの内容を表示する
- **AND** Claude APIを呼び出さない
- **AND** 日報ファイルを作成しない

### Requirement: Productivity Scoring

システムは日々の活動を数値化してスコアリングしなければならない（SHALL）。

#### Scenario: Calculate productivity score

- **WHEN** 日報生成時にログを分析する
- **THEN** 複数の指標（総作業時間、集中度、開発時間比率等）からスコアを計算する
- **AND** 0-100のスコアを算出する

#### Scenario: Display score interpretation

- **WHEN** スコアを計算する
- **THEN** スコアに応じたラベルを付与する（Excellent/Good/Average/Below Average/Poor）
- **AND** ダッシュボードに視覚的に表示する

#### Scenario: Score breakdown

- **WHEN** ダッシュボードを生成する
- **THEN** 各指標の内訳を表示する
- **AND** 改善ポイントを示唆する

### Requirement: Markdown Report Output (MVP)

システムはMarkdown形式で日報を出力しなければならない（SHALL）。

#### Scenario: Generate Markdown report

- **WHEN** 日報を生成する
- **THEN** Markdown形式でレポートを出力する
- **AND** `~/.worklog/reports/YYYYMMDD.md`に保存する

#### Scenario: Report contents

- **WHEN** レポートを生成する
- **THEN** 生産性スコアとラベルを表示する
- **AND** 時間帯別のアクティビティサマリーを表示する
- **AND** 使用アプリケーションの統計を表示する
- **AND** AIによる日報テキストを含める

#### Scenario: Obsidian compatibility

- **WHEN** レポートを生成する
- **THEN** Obsidianで閲覧・編集可能な形式とする
- **AND** 標準的なMarkdown記法を使用する

### Requirement: HTML Dashboard Output (Phase 2)

システムは`--html`オプション指定時にHTMLダッシュボード形式でも日報を出力しなければならない（SHALL）。

#### Scenario: Generate HTML dashboard

- **WHEN** HTMLオプション付きで日報を生成する
- **THEN** 単一HTMLファイル（CSS埋め込み）として出力する
- **AND** `~/.worklog/reports/YYYYMMDD.html`に保存する

#### Scenario: Responsive design

- **WHEN** HTMLダッシュボードを閲覧する
- **THEN** デスクトップとモバイルの両方で適切に表示される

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
