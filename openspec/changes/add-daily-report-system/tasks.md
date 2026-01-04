## 1. 環境準備

- [x] 1.1 依存ライブラリのインストール（ocrmac, anthropic）
- [x] 1.2 macOS権限設定（画面収録、アクセシビリティ）- **手動設定完了**

## 2. スクリプト配置

- [x] 2.1 スクリプトディレクトリ作成（`~/scripts/worklog/`）
- [x] 2.2 worklog_capture.py の作成・配置
- [x] 2.3 generate_report.py の作成・配置
- [x] 2.4 実行権限の付与

## 3. worklog_capture.py 実装

- [x] 3.1 論理日付計算機能（深夜3時を日付境界とする）
- [x] 3.2 AppleScriptでアクティブウィンドウ情報取得機能
- [x] 3.3 接続ディスプレイ数の検出機能
- [x] 3.4 マルチディスプレイ対応screencaptureキャプチャ機能（`-D <n>`オプション）
- [x] 3.5 各ディスプレイごとのocrmac OCR処理機能
- [x] 3.6 JSONL形式でログ保存機能（display_id付き、論理日付ベース）
- [x] 3.7 一時スクリーンショット削除機能
- [x] 3.8 ログディレクトリ自動作成機能

## 4. 手動テスト（キャプチャ）

- [x] 4.1 単体実行テスト（`python worklog_capture.py`）
- [x] 4.2 ログファイル生成確認
- [x] 4.3 JSONL形式の検証（display_id含む）
- [x] 4.4 マルチディスプレイキャプチャ確認（5ディスプレイ検出）
- [x] 4.5 スクリーンショット削除確認
- [x] 4.6 日付境界テスト（3時前後でのファイル名確認）- 論理日付ベースで動作確認

## 5. キャプチャ自動実行設定（ログイン項目）

> **注意**: macOS TCC制限により、launchdでは画面収録権限が適用されないため、
> 常駐型デーモンアプリ + ログイン項目方式に変更しました。
> 詳細: `openspec/changes/migrate-to-daemon-mode/`

- [x] 5.1 ~~plistファイル作成~~ → WorklogCapture.app（デーモンモード対応）
- [x] 5.2 ~~launchdに登録~~ → ログイン項目に登録
- [x] 5.3 自動実行動作確認
- [x] 5.4 エラーログ確認

## 6. generate_report.py 実装

### 6.1 基本機能

- [x] 6.1.1 論理日付計算機能（深夜3時を日付境界とする）
- [x] 6.1.2 ログファイル読み込み機能
- [x] 6.1.3 `--auto`オプション実装（自動実行モード）
- [x] 6.1.4 日付指定オプション実装
- [x] 6.1.5 `--dry-run`オプション実装
- [x] 6.1.6 エラーハンドリング（API key未設定、ログなし等）

### 6.2 ログ前処理

- [x] 6.2.1 連続する同一アプリ/ウィンドウのグループ化
- [x] 6.2.2 重複OCRテキストの除去
- [x] 6.2.3 時間帯ごとの要約形式への変換

### 6.3 生産性スコアリング

- [x] 6.3.1 総作業時間の計算
- [x] 6.3.2 集中度スコアの計算（長時間同一アプリ使用率）
- [x] 6.3.3 開発時間比率の計算（IDE/ターミナル等）
- [x] 6.3.4 タスク多様性スコアの計算
- [x] 6.3.5 深夜作業ペナルティの計算
- [x] 6.3.6 総合スコア算出（0-100）とラベル付与

### 6.4 日報生成（MVP: Markdown出力）

- [x] 6.4.1 Claude API呼び出し機能（前処理済みデータ+スコア送信）
- [x] 6.4.2 Markdownレポートテンプレート作成
- [x] 6.4.3 スコア表示セクション（スコア値+ラベル）
- [x] 6.4.4 時間帯別アクティビティサマリー表示
- [x] 6.4.5 使用アプリケーション統計表示
- [x] 6.4.6 AIによる日報テキスト埋め込み
- [x] 6.4.7 `~/.worklog/reports/YYYYMMDD.md` 出力

## 7. 手動テスト（日報生成）

- [x] 7.1 前処理によるトークン削減確認（439文字に圧縮）
- [x] 7.2 スコアリング計算の妥当性確認
- [x] 7.3 `--dry-run`オプションテスト
- [x] 7.4 日報生成テスト
- [x] 7.5 Markdownレポート確認（Obsidianで開く）
- [x] 7.6 レポート内容の妥当性確認

## 8. launchd 日報自動生成設定

- [x] 8.1 plistファイル作成（`com.worklog.report.plist`）- 深夜3時実行
- [x] 8.2 launchdに登録（`launchctl load`）- 登録完了
- [ ] 8.3 自動実行動作確認（翌朝に日報が生成されていることを確認）
- [x] 8.4 エラーログ確認

## 9. Obsidian連携

- [x] 9.1 レポート出力先をObsidian Vault内に設定（config.envで設定、直接出力）
- [x] 9.2 Obsidianでの表示確認

## 10. Phase 2: HTMLダッシュボード（オプション）

- [ ] 10.1 HTMLダッシュボードテンプレート作成
- [ ] 10.2 スコア表示UI（カラーコード、ビジュアル）
- [ ] 10.3 レスポンシブCSS対応
- [ ] 10.4 `--html`オプション実装
- [ ] 10.5 `~/.worklog/reports/YYYYMMDD.html` 出力

## 11. 追加機能（オプション）

- [x] 11.1 スクリーンショット保存機能（JPEG、3日保存、自動削除）
- [ ] 11.2 古いログの自動削除機能

## 依存関係

- タスク3.xはタスク2.x完了後
- タスク4.xはタスク3.x完了後
- タスク5.xはタスク4.x完了後（手動テスト成功後）
- タスク6.xはタスク2.x完了後（並行可能）
- タスク7.xはタスク6.x完了後
- タスク8.xはタスク7.x完了後
- タスク9.xはタスク7.x完了後（Obsidian連携）
- タスク10.xはタスク9.x完了後（Phase 2、オプション）
- タスク11.xはいつでも実装可能（オプション）

## 並行実行可能なタスク

- タスク3.x と タスク6.x は並行して実装可能
- タスク1.1 と タスク1.2 は並行実行可能
- タスク5.x と タスク8.x は独立（ただし順序推奨）

## MVP範囲

タスク1〜9がMVP。タスク10以降はPhase 2として後から実装。

---

## 実装完了ファイル

| ファイル | パス |
|---------|------|
| worklog_capture.py | `scripts/worklog/worklog_capture.py` |
| generate_report.py | `scripts/worklog/generate_report.py` |
| WorklogCapture.app | `scripts/worklog/WorklogCapture.app` |
| config.env | `scripts/worklog/config.env` (gitignore) |
| logs | `scripts/worklog/logs/` (gitignore) |
| reports | `scripts/worklog/reports/` (gitignore) |
| screenshots | `scripts/worklog/screenshots/` (gitignore) |
| report plist | `~/Library/LaunchAgents/com.worklog.report.plist` |

## 手動設定が必要な項目

1. **macOS権限設定**: システム設定 → プライバシーとセキュリティ
   - 画面収録: WorklogCapture.app を許可
   - アクセシビリティ: WorklogCapture.app を許可

2. **Claude Code CLI**:
   - インストール済みであること（`claude -p "test"` で確認可能）
   - ※ ANTHROPIC_API_KEY は不要（Claude Code CLIを使用するため）

3. **自動起動設定**:
   - **キャプチャ（ログイン項目）**: システム設定 > 一般 > ログイン項目 に WorklogCapture.app を追加
   - **日報生成（launchd）**:
     ```bash
     launchctl load ~/Library/LaunchAgents/com.worklog.report.plist
     ```
