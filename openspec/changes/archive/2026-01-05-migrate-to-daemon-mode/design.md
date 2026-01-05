# 設計: 常駐型デーモンアプリへの移行

## アーキテクチャ概要

```
┌─────────────────────────────────────────────────────────────┐
│ macOS ログイン                                                │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│ ログイン項目                                                  │
│ WorklogCapture.app を自動起動                                │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────┐
│ WorklogCapture.app (常駐プロセス)                            │
│                                                              │
│  while True:                                                 │
│    1. スクリーンショットキャプチャ (全ディスプレイ)             │
│    2. OCR処理 (ocrmac)                                       │
│    3. アクティブウィンドウ情報取得 (AppleScript)              │
│    4. JSONLログ保存                                          │
│    5. 古いスクリーンショット削除                              │
│    6. 60秒スリープ                                           │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

## コンポーネント設計

### 1. デーモンモード (`--daemon` オプション)

```python
def run_daemon_mode():
    """常駐モードで実行。60秒ごとにキャプチャを繰り返す。"""
    import signal

    # グレースフルシャットダウン用
    running = True
    def signal_handler(signum, frame):
        nonlocal running
        running = False
        print("Shutting down...")

    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    print("Starting Worklog Capture Daemon...")

    while running:
        try:
            main()  # 既存の1回実行ロジック
        except Exception as e:
            print(f"Capture error: {e}")

        # 60秒待機（1秒刻みでシグナルチェック）
        for _ in range(60):
            if not running:
                break
            time.sleep(1)

    print("Daemon stopped.")
```

### 2. 実行モード分岐

```python
if __name__ == "__main__":
    if "--daemon" in sys.argv:
        run_daemon_mode()
    else:
        main()  # 単発実行（テスト用）
```

### 3. PyInstallerビルド設定

```bash
pyinstaller \
  --name "WorklogCapture" \
  --windowed \
  --onefile \
  --noconfirm \
  scripts/worklog/worklog_capture.py
```

ビルド後、Info.plist に以下を追加:
- `NSScreenCaptureUsageDescription`
- `NSAppleEventsUsageDescription`
- `LSUIElement` (Dockに表示しない)

### 4. ログイン項目登録

**方法1: 手動（推奨）**
- システム設定 > 一般 > ログイン項目
- WorklogCapture.app をドラッグ&ドロップ

**方法2: osascript**
```bash
osascript -e 'tell application "System Events" to make login item at end with properties {path:"/path/to/WorklogCapture.app", hidden:true}'
```

## エラーハンドリング

### キャプチャ失敗時
- エラーログを出力し、次のサイクルで再試行
- プロセス全体は継続

### 権限エラー時
- 「画面収録権限がありません」メッセージをログ出力
- ユーザーに権限付与を促す

### アプリクラッシュ時
- ログイン項目のため、次回ログイン時に自動復旧
- 必要に応じて launchd の `KeepAlive` 設定を追加検討（ただしTCC問題は残る）

## 既存システムとの互換性

### 変更されるもの
- `worklog_capture.py`: デーモンモード追加
- `WorklogCapture.app`: 再ビルド
- 起動方法: launchd → ログイン項目

### 変更されないもの
- ログ形式（JSONL）
- ログ保存先（scripts/worklog/logs/）
- スクリーンショット保存先
- generate_report.py（launchdで継続運用可能）
- config.env の設定

## macOS Sequoia 対応

### 画面収録権限リマインダー
- macOS Sequoiaでは定期的に「このアプリに画面収録を許可し続けますか？」ダイアログが表示される
- 常駐アプリの場合、1週間→1ヶ月の間隔で表示
- **対応**: ユーザーが「許可」をクリックする必要あり（OS仕様）

### 参考: 他のアプリの対応
- RescueTime, Timing 等の時間追跡アプリも同様の常駐型アーキテクチャ
- 同じ権限リマインダーの制約を受けている
