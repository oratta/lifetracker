## Why

現在、日々の作業内容を振り返るには手動でメモを取る必要があり、忘れたり面倒になりがちである。毎分自動でスクリーンショットを撮影しOCRでテキスト抽出することで、作業ログを自動収集し、1日の終わりにAIで日報を自動生成するシステムを構築する。

## What Changes

- **新規機能**: 毎分スクリーンショット撮影（マルチディスプレイ対応：全ディスプレイ個別キャプチャ）
- **新規機能**: macOS Vision FrameworkによるローカルOCR処理（各ディスプレイごと）
- **新規機能**: JSONL形式での作業ログ保存（スクショ画像は即削除）
- **新規機能**: ログ前処理（重複除去・グループ化）によるAPIコスト最適化
- **新規機能**: Claude APIを使用した日報自動生成
- **新規機能**: 日報の自動生成（深夜3時にlaunchdで実行）
- **新規機能**: 日付境界の管理（深夜3時を1日の区切りとする）
- **新規機能**: HTMLダッシュボード出力（リッチな1ページレポート）
- **新規機能**: 生産性スコアリング（日々の活動を数値化）
- **新規機能**: launchdによる自動実行設定（キャプチャ＋日報生成）
- **新規機能**: Obsidian連携（オプション）

## Impact

- Affected specs:
  - `worklog-capture` (新規): スクリーンショット撮影・OCR・ログ保存機能
  - `daily-report` (新規): 日報生成機能
- Affected code:
  - `~/scripts/worklog/worklog_capture.py`: キャプチャスクリプト
  - `~/scripts/worklog/generate_report.py`: 日報生成スクリプト
  - `~/Library/LaunchAgents/com.worklog.capture.plist`: キャプチャ用launchd設定
  - `~/Library/LaunchAgents/com.worklog.report.plist`: 日報生成用launchd設定
  - `~/.worklog/`: ログ・レポート保存ディレクトリ
  - `~/.worklog/reports/`: HTMLダッシュボード出力先

## Dependencies

- macOS専用（Vision Framework、screencapture、AppleScript使用）
- Python 3.x
- ocrmac ライブラリ
- anthropic ライブラリ（Claude API）

## Privacy & Security

- スクリーンショット画像はOCR処理後に即削除
- ログはローカルにのみ保存（`~/.worklog/`）
- Claude API呼び出し時のみデータがクラウドに送信される
