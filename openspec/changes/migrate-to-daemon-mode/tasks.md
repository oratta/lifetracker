# タスク: 常駐型デーモンアプリへの移行

## 1. worklog_capture.py のデーモンモード実装

- [ ] 1.1 `--daemon` オプションのパース追加
- [ ] 1.2 `run_daemon_mode()` 関数の実装（60秒ループ）
- [ ] 1.3 シグナルハンドリング追加（SIGTERM, SIGINT）
- [ ] 1.4 単体テスト（手動実行で動作確認）

## 2. PyInstallerでアプリ再ビルド

- [ ] 2.1 既存の build/, dist/ ディレクトリ削除
- [ ] 2.2 PyInstallerでビルド（`--windowed --onefile`）
- [ ] 2.3 Info.plist に権限記述追加
  - `NSScreenCaptureUsageDescription`
  - `NSAppleEventsUsageDescription`
  - `LSUIElement` (Dockに表示しない)
- [ ] 2.4 コード署名（ad-hoc: `codesign --force --deep --sign -`）
- [ ] 2.5 WorklogCapture.app をリポジトリに配置

## 3. 画面収録権限の再設定

- [ ] 3.1 既存のWorklogCapture権限をリセット
  ```bash
  tccutil reset ScreenCapture com.oratta.worklog-capture
  ```
- [ ] 3.2 新しいアプリを手動で起動し、権限リクエスト・許可
- [ ] 3.3 システム設定で権限がONになっていることを確認

## 4. 動作テスト

- [ ] 4.1 アプリダブルクリックで起動確認
- [ ] 4.2 スクリーンショットキャプチャ成功確認
- [ ] 4.3 60秒後に2回目のキャプチャが実行されることを確認
- [ ] 4.4 ログファイル（JSONL）に正常に書き込まれることを確認
- [ ] 4.5 アプリ終了（Cmd+Q または kill）後の動作確認

## 5. ログイン項目への登録

- [ ] 5.1 既存のlaunchd設定を無効化
  ```bash
  launchctl unload ~/Library/LaunchAgents/com.worklog.capture.plist
  ```
- [ ] 5.2 launchd plistファイルをバックアップ後削除
- [ ] 5.3 システム設定 > 一般 > ログイン項目 で WorklogCapture.app を追加
- [ ] 5.4 ログアウト→ログインで自動起動確認

## 6. ドキュメント更新

- [ ] 6.1 add-daily-report-system/tasks.md の更新（launchd → ログイン項目）
- [ ] 6.2 手動設定手順の更新

## 7. クリーンアップ

- [ ] 7.1 不要なlaunchd plistファイルの削除確認
- [ ] 7.2 PyInstallerビルドアーティファクト（build/, dist/, *.spec）の削除
- [ ] 7.3 変更をコミット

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

1. **権限テスト**: 画面収録が成功すること
2. **ループテスト**: 60秒ごとにキャプチャが繰り返されること
3. **ログイン項目テスト**: 再ログイン後に自動起動すること
4. **シャットダウンテスト**: SIGTERM でグレースフルに終了すること
