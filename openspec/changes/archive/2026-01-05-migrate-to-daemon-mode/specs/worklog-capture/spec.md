# Worklog Capture - デーモンモード仕様

## ADDED Requirements

### Requirement: デーモンモード実行

アプリケーションは `--daemon` オプションで起動した場合、常駐プロセスとして動作し、60秒ごとにスクリーンショットキャプチャを繰り返し実行しなければならない（MUST）。

#### Scenario: デーモンモードでの起動と定期実行

**Given** WorklogCapture.app が `--daemon` オプション付きで起動される
**When** アプリケーションが起動する
**Then** 以下の動作を繰り返す：
  - 全ディスプレイのスクリーンショットをキャプチャ
  - OCR処理でテキスト抽出
  - アクティブウィンドウ情報を取得
  - JSONLログに保存
  - 60秒待機

#### Scenario: グレースフルシャットダウン

**Given** WorklogCapture.app がデーモンモードで実行中
**When** SIGTERM または SIGINT シグナルを受信する
**Then** 現在のキャプチャ処理を完了後、プロセスが正常終了する

---

### Requirement: ログイン項目としての自動起動

アプリケーションは macOS のログイン項目に登録され、ユーザーログイン時に自動的に起動しなければならない（MUST）。

#### Scenario: ログイン時の自動起動

**Given** WorklogCapture.app がログイン項目に登録されている
**When** ユーザーが macOS にログインする
**Then** WorklogCapture.app がデーモンモードで自動的に起動する

---

### Requirement: 画面収録権限の維持

ログイン項目から起動されたアプリケーションは、ユーザーが付与した画面収録権限を正しく継承しなければならない（MUST）。

#### Scenario: 画面収録権限の適用

**Given** WorklogCapture.app に画面収録権限が付与されている
**And** アプリケーションがログイン項目から起動される
**When** スクリーンショットキャプチャを実行する
**Then** キャプチャが成功し、画像データが取得できる

---

## MODIFIED Requirements

### Requirement: 実行モードの選択

アプリケーションは引数に応じて単発実行モードまたはデーモンモードで動作しなければならない（MUST）。

#### Scenario: デフォルト（単発実行）モード

**Given** WorklogCapture.app が引数なしで起動される
**When** アプリケーションが起動する
**Then** 1回のキャプチャ処理を実行して終了する

#### Scenario: デーモンモード

**Given** WorklogCapture.app が `--daemon` 引数付きで起動される
**When** アプリケーションが起動する
**Then** 常駐プロセスとして継続実行する

---

## REMOVED Requirements

### Requirement: launchd による定期実行

launchd (com.worklog.capture.plist) による毎分起動は廃止する。

#### Scenario: launchd設定の削除

**Given** 既存の launchd plist ファイルが存在する
**When** 移行が完了する
**Then** com.worklog.capture.plist は削除される
**And** launchd に登録されていない状態となる
