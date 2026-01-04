# タスク: 常駐型デーモンアプリへの移行

## 1. worklog_capture.py のデーモンモード実装

- [x] 1.1 `--daemon` オプションのパース追加
- [x] 1.2 `run_daemon_mode()` 関数の実装（60秒ループ）
- [x] 1.3 シグナルハンドリング追加（SIGTERM, SIGINT）
- [x] 1.4 単体テスト（手動実行で動作確認）

## 2. PyInstallerでアプリ再ビルド

- [x] 2.1 既存の build/, dist/ ディレクトリ削除
- [x] 2.2 PyInstallerでビルド（`--windowed --onefile`）
- [x] 2.3 Info.plist に権限記述追加
  - `NSScreenCaptureUsageDescription`
  - `NSAppleEventsUsageDescription`
  - `LSUIElement` (Dockに表示しない)
- [x] 2.4 コード署名（ad-hoc: `codesign --force --deep --sign -`）
- [x] 2.5 WorklogCapture.app をリポジトリに配置

## 3. 画面収録権限の再設定

- [x] 3.1 既存のWorklogCapture権限をリセット（新規バンドルのため不要）
- [x] 3.2 新しいアプリを手動で起動し、権限リクエスト・許可
- [x] 3.3 システム設定で権限がONになっていることを確認

## 4. 動作テスト

- [x] 4.1 アプリダブルクリックで起動確認
- [x] 4.2 スクリーンショットキャプチャ成功確認
- [x] 4.3 60秒後に2回目のキャプチャが実行されることを確認
- [x] 4.4 ログファイル（JSONL）に正常に書き込まれることを確認
- [x] 4.5 アプリ終了（Cmd+Q または kill）後の動作確認

## 5. ログイン項目への登録

- [x] 5.1 既存のlaunchd設定を無効化
  ```bash
  launchctl unload ~/Library/LaunchAgents/com.worklog.capture.plist
  ```
- [x] 5.2 launchd plistファイルをバックアップ後削除
- [x] 5.3 osascriptでログイン項目に WorklogCapture.app を追加
- [ ] 5.4 ログアウト→ログインで自動起動確認（ユーザー確認待ち）

## 6. ドキュメント更新

- [x] 6.1 add-daily-report-system/tasks.md の更新（launchd → ログイン項目）
- [x] 6.2 手動設定手順の更新

## 7. クリーンアップ

- [x] 7.1 不要なlaunchd plistファイルの削除確認
- [x] 7.2 PyInstallerビルドアーティファクト（build/, dist/, *.spec）の削除
- [x] 7.3 変更をコミット

---

## 依存関係

- タスク2.xはタスク1.x完了後
- タスク3.xはタスク2.x完了後
- タスク4.xはタスク3.x完了後
- タスク5.xはタスク4.x完了後（テスト成功後）
- タスク6.x, 7.xはタスク5.x完了後

## 並行実行可能なタスク

- なし（順序依存性が高い）

## 検証ポイント

1. **権限テスト**: 画面収録が成功すること ✅
2. **ループテスト**: 60秒ごとにキャプチャが繰り返されること ✅
3. **ログイン項目テスト**: 再ログイン後に自動起動すること（要確認）
4. **シャットダウンテスト**: SIGTERM でグレースフルに終了すること ✅
