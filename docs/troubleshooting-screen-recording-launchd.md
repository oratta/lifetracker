# macOS画面収録権限とlaunchd自動実行の問題レポート

**作成日**: 2026-01-04
**OS**: macOS Sequoia (Darwin 25.2.0)
**目的**: 毎分スクリーンショットをキャプチャしてOCRで作業ログを記録するシステムの自動実行

---

## 1. 目標

Pythonスクリプト `worklog_capture.py` を毎分自動実行し、以下を行う：
- 全ディスプレイのスクリーンショットをキャプチャ（`screencapture`コマンド使用）
- AppleScriptでアクティブウィンドウ情報を取得
- OCRでテキスト抽出
- JSONLファイルにログ保存

---

## 2. 試行した方法と結果

### 2.1 launchd + Python直接実行（最初の試行）

**設定:**
```xml
<key>ProgramArguments</key>
<array>
    <string>/Users/oratta/.anyenv/envs/pyenv/versions/3.10.6/bin/python3</string>
    <string>/path/to/worklog_capture.py</string>
</array>
```

**結果:** ❌ 失敗
- `screencapture` が `could not create image from display` エラー
- 画面収録権限がlaunchdプロセスに適用されない

**原因分析:**
- macOS TCC (Transparency, Consent, and Control) は、画面収録権限をアプリケーションバンドル単位で管理
- `python3` バイナリに権限を付与しようとしても、システム設定のリストに表示されない
- launchdはデーモンコンテキストで実行され、GUIセッションの権限を継承しない

---

### 2.2 PyInstallerでアプリケーションバンドル化

**目的:** `.app` バンドルを作成し、そのアプリに画面収録権限を付与

**手順:**
1. PyInstallerで `WorklogCapture.app` をビルド
2. `Info.plist` に以下を追加:
   ```xml
   <key>NSScreenCaptureUsageDescription</key>
   <string>Worklog needs screen capture to OCR your work activities.</string>
   <key>CFBundleIdentifier</key>
   <string>com.oratta.worklog-capture</string>
   ```
3. `codesign --force --deep --sign -` で再署名
4. システム設定 > プライバシーとセキュリティ > 画面収録 で権限付与

**直接実行テスト:** ✅ 成功
```bash
/path/to/WorklogCapture.app/Contents/MacOS/WorklogCapture
# → 全5ディスプレイでキャプチャ成功、ログ書き込み成功
```

**結果:** アプリ単体は正常動作

---

### 2.3 launchd + アプリ実行ファイル直接呼び出し

**設定:**
```xml
<key>ProgramArguments</key>
<array>
    <string>/path/to/WorklogCapture.app/Contents/MacOS/WorklogCapture</string>
</array>
```

**結果:** ❌ 失敗
- 同じ `could not create image from display` エラー
- アプリバンドル内の実行ファイルを直接呼び出しても、TCC権限が適用されない

---

### 2.4 launchd + `open -a` コマンド

**設定:**
```xml
<key>ProgramArguments</key>
<array>
    <string>/usr/bin/open</string>
    <string>-a</string>
    <string>/path/to/WorklogCapture.app</string>
    <string>-W</string>
</array>
```

**結果:** ❌ 失敗
- スクリーンショットキャプチャ失敗
- 権限確認ダイアログが繰り返し表示される問題も発生

---

### 2.5 launchd + `open -a -n` （新規インスタンス）

**設定:**
```xml
<key>ProgramArguments</key>
<array>
    <string>/usr/bin/open</string>
    <string>-a</string>
    <string>/path/to/WorklogCapture.app</string>
    <string>-W</string>
    <string>-n</string>
</array>
```

**結果:** ❌ 失敗

---

### 2.6 launchd + `LimitLoadToSessionType: Aqua`

**目的:** GUIセッション（Aqua）でのみ実行するよう制限し、TCC権限を継承

**設定:**
```xml
<key>LimitLoadToSessionType</key>
<string>Aqua</string>
```

**結果:** ❌ 失敗
- Aquaセッションで実行されるはずだが、TCC権限は依然として適用されない

---

### 2.7 launchd + osascript経由

**設定:**
```xml
<key>ProgramArguments</key>
<array>
    <string>/usr/bin/osascript</string>
    <string>-e</string>
    <string>do shell script "/path/to/WorklogCapture.app/Contents/MacOS/WorklogCapture"</string>
</array>
```

**結果:** ❌ 失敗
- スクリーンショットキャプチャ失敗
- AppleScriptでのウィンドウ情報取得もタイムアウト

---

### 2.8 py2app でのビルド（別途試行）

**結果:** ❌ 失敗
- `RecursionError` が発生しビルド不可

---

### 2.9 osacompile でAppleScriptアプリ作成

**設定:**
```bash
osacompile -o WorklogLauncher.app -e 'do shell script "python3 /path/to/worklog_capture.py"'
```

**結果:** ❌ 失敗
- アプリは作成されるが、ダブルクリックしても何も起きない（サイレント実行）
- 画面収録権限の問題は解決せず

---

## 3. 確認された事実

### 動作するケース ✅
- **ターミナルから直接実行**: `WorklogCapture.app/Contents/MacOS/WorklogCapture` を実行すると正常動作
- **Finderからダブルクリック**: アプリを直接開くと正常動作

### 動作しないケース ❌
- **launchd経由のすべての実行方法**: どの方法でもTCC権限が適用されない

---

## 4. 根本原因の分析

### macOS TCC (Transparency, Consent, and Control) の仕組み

1. **権限はアプリバンドル単位で管理**
   - `CFBundleIdentifier` で識別
   - システム設定で許可されたアプリのみがスクリーンキャプチャ可能

2. **launchdの実行コンテキスト**
   - launchdはシステムデーモンとして動作
   - ユーザーのGUIセッションとは別のコンテキスト
   - `LimitLoadToSessionType: Aqua` でもTCC権限は継承されない模様

3. **プロセスの起動方法による違い**
   - ユーザーが直接起動（ダブルクリック、ターミナル）→ TCC権限適用 ✅
   - launchdから起動 → TCC権限未適用 ❌

### 推測される技術的制限

macOSのセキュリティモデルでは、画面収録のようなセンシティブな権限は：
- ユーザーの明示的なインタラクション（GUIでの起動）を前提としている
- バックグラウンドプロセス（launchd）からの自動実行は意図的に制限されている可能性

---

## 5. 現在の状態

- `WorklogCapture.app` は正常にビルドされ、直接実行では動作する
- 画面収録権限は付与済み（システム設定で確認済み）
- launchdによる自動実行は、いかなる方法でも画面収録に失敗する

---

## 6. 検討中の代替案

1. **ログイン項目として常駐アプリ化**
   - アプリを起動時に自動起動し、内部で60秒ごとにキャプチャを実行
   - ユーザーコンテキストで実行されるため、TCC権限が適用される可能性

2. **macOSショートカット（Shortcuts.app）での自動化**
   - 繰り返し実行の自動化が可能か調査が必要

3. **Hammerspoon / Keyboard Maestro 等のユーティリティ使用**
   - GUIコンテキストで動作するため、TCC権限が適用される可能性

4. **cron + ユーザーセッション**
   - cronはlaunchdとは異なるコンテキストで動作する可能性（要調査）

---

## 7. 調査が必要な項目

1. **macOS TCC権限とlaunchdの技術的詳細**
   - Apple公式ドキュメントや開発者フォーラムでの情報
   - 同様の問題を解決した事例

2. **画面収録を必要とする他のアプリの実装方法**
   - 時間追跡アプリ（RescueTime, Timing等）がどう実装しているか
   - スクリーンショット自動化ツールの実装方法

3. **ログイン項目（Login Items）からの実行**
   - Service Management frameworkを使用したログイン項目の登録
   - LaunchAgentsとの違い

4. **Accessibility APIの活用**
   - アクセシビリティ権限でできることの範囲
   - 画面収録の代替手段

---

## 8. 環境情報

```
macOS: Sequoia (Darwin 25.2.0)
Python: 3.10.6 (pyenv)
PyInstaller: インストール済み
スクリーンショット: /usr/sbin/screencapture
ディスプレイ数: 5
```

---

## 9. 関連ファイル

- `scripts/worklog/worklog_capture.py` - メインキャプチャスクリプト
- `scripts/worklog/WorklogCapture.app/` - PyInstallerビルドアプリ
- `~/Library/LaunchAgents/com.worklog.capture.plist` - launchd設定
