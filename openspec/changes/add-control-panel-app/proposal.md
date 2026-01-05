# 提案: コントロールパネルアプリの実装（Phase 1）

## Why

現在のLifeTrackerは開発ディレクトリ内で動作し、設定変更にはコード編集が必要である。ユーザーがGUIで設定・操作できるコントロールパネルアプリを実装し、`/Applications`フォルダにインストール可能な形で配布することで、利便性と配布可能性を向上させる。

## What Changes

- **新規機能**: メニューバー常駐アプリ（rumps）
  - ステータスアイコン表示
  - キャプチャ開始/停止トグル
  - レポート生成メニュー（今日/期間指定）
  - 設定ウィンドウを開く

- **新規機能**: 設定ウィンドウ（pywebview + HTML/CSS）
  - スクショ間隔設定（現在60秒固定→可変）
  - 保存先フォルダ設定
  - スクショ保存日数設定
  - AIプロンプト編集
  - 除外アプリ設定

- **変更**: 設定ファイル形式
  - config.env → config.json に移行
  - ハードコード値を設定ファイル参照に変更

- **新規機能**: 配布パイプライン
  - /Applicationsへのインストール対応
  - コード署名・公証
  - DMG作成スクリプト
  - デプロイスクリプト

## Impact

- Affected specs:
  - `control-panel` (新規): メニューバー・設定UI機能
- Affected code:
  - `scripts/worklog/app.py` (新規): rumpsアプリ本体
  - `scripts/worklog/ui/` (新規): pywebview UI
  - `scripts/worklog/config.json` (新規): JSON設定ファイル
  - `scripts/worklog/worklog_capture.py`: 設定ファイル参照に変更
  - `scripts/worklog/generate_report.py`: 設定ファイル参照に変更
  - `scripts/deploy.sh` (新規): デプロイスクリプト
  - `Makefile` (新規): ビルド・署名・公証コマンド

## Dependencies

- rumps（メニューバーアプリ）
- pywebview（設定ウィンドウ）
- PyInstaller（バンドル）
- Apple Developer Program（コード署名・公証）

## Risks

- **TCC権限の継承**: 新しいアプリ構成でも画面収録権限が正常に動作するか確認が必要
- **pywebviewの安定性**: macOS更新時の互換性
- **署名・公証の複雑さ**: Apple Developer Programの設定

## Out of Scope

- HTMLダッシュボード出力（Phase 2）
- アプリ内レポート閲覧（Phase 3）
- Mac App Store配布
