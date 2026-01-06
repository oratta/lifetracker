# control-panel Specification

## Purpose
TBD - created by archiving change add-control-panel-app. Update Purpose after archive.
## Requirements
### Requirement: メニューバー常駐

システムはメニューバーにアプリアイコンを常駐させ、基本操作を提供しなければならない（MUST）

#### Scenario: アプリ起動時にメニューバーにアイコンが表示される
- Given: アプリが起動している
- When: メニューバーを確認する
- Then: LifeTrackerのアイコンが表示されている

#### Scenario: メニューをクリックするとドロップダウンが表示される
- Given: メニューバーにアイコンが表示されている
- When: アイコンをクリックする
- Then: ステータス、キャプチャ制御、レポート生成、設定のメニューが表示される

---

### Requirement: ステータス表示

システムはキャプチャの動作状態と最後のキャプチャ時刻を表示しなければならない（MUST）

#### Scenario: キャプチャ中のステータスが表示される
- Given: キャプチャが実行中
- When: メニューを開く
- Then: 「キャプチャ中 - 最終: HH:MM:SS」と表示される

#### Scenario: キャプチャ停止中のステータスが表示される
- Given: キャプチャが停止中
- When: メニューを開く
- Then: 「停止中」と表示される

---

### Requirement: キャプチャ開始/停止

システムはメニューからキャプチャの開始と停止を切り替えられなければならない（MUST）

#### Scenario: キャプチャを停止する
- Given: キャプチャが実行中
- When: 「キャプチャを停止」を選択する
- Then: キャプチャが停止し、ステータスが「停止中」に変わる

#### Scenario: キャプチャを開始する
- Given: キャプチャが停止中
- When: 「キャプチャを開始」を選択する
- Then: キャプチャが開始され、指定間隔で実行される

---

### Requirement: レポート生成

システムは今日のレポートまたは期間指定でレポートを生成できなければならない（MUST）

#### Scenario: 今日のレポートを生成する
- Given: 今日のキャプチャログが存在する
- When: 「今日のレポート生成」を選択する
- Then: 今日のレポートが生成され、設定された出力先に保存される

#### Scenario: 期間指定でレポートを生成する
- Given: 指定期間のキャプチャログが存在する
- When: 「期間指定でレポート生成」を選択し、開始日と終了日を指定する
- Then: 指定期間のレポートが生成され、設定された出力先に保存される

---

### Requirement: 設定ウィンドウ

システムは設定を変更するためのウィンドウUIを提供しなければならない（MUST）

#### Scenario: 設定ウィンドウを開く
- Given: メニューが表示されている
- When: 「設定...」を選択する
- Then: 設定ウィンドウが表示される

#### Scenario: 設定を保存する
- Given: 設定ウィンドウが開いている
- When: 設定を変更して保存ボタンを押す
- Then: 設定がconfig.jsonに保存され、即座に反映される

---

### Requirement: スクショ間隔設定

システムはスクリーンショットのキャプチャ間隔を設定できなければならない（MUST）

#### Scenario: キャプチャ間隔を変更する
- Given: 設定ウィンドウが開いている
- When: キャプチャ間隔を30秒に変更して保存する
- Then: 次回キャプチャから30秒間隔で実行される

---

### Requirement: 保存先フォルダ設定

システムはレポートの出力先フォルダを設定できなければならない（MUST）

#### Scenario: 出力先を変更する
- Given: 設定ウィンドウが開いている
- When: 「フォルダを選択」ボタンを押してObsidian Vaultを選択する
- Then: レポートの出力先がObsidian Vaultに変更される

---

### Requirement: スクショ保存日数設定

システムはスクリーンショットの保存日数を設定できなければならない（MUST）

#### Scenario: 保存日数を変更する
- Given: 設定ウィンドウが開いている
- When: 保存日数を7日に変更して保存する
- Then: 7日以上前のスクリーンショットが自動削除される

---

### Requirement: AIプロンプト編集

システムはレポート生成時のAIプロンプトをカスタマイズできなければならない（MUST）

#### Scenario: プロンプトを編集する
- Given: 設定ウィンドウが開いている
- When: AIプロンプトを編集して保存する
- Then: 次回レポート生成時に編集したプロンプトが使用される

---

### Requirement: 除外アプリ設定

システムはキャプチャから除外するアプリケーションを設定できなければならない（MUST）

#### Scenario: 除外アプリを追加する
- Given: 設定ウィンドウが開いている
- When: 除外アプリリストに「Finder」を追加する
- Then: Finderがアクティブウィンドウの時はキャプチャがスキップされる

---

### Requirement: ログイン時自動起動

システムはmacOSログイン時に自動でアプリを起動できなければならない（MUST）

#### Scenario: 自動起動を有効にする
- Given: 設定ウィンドウが開いている
- When: 「ログイン時に起動」をオンにする
- Then: macOSのログイン項目にアプリが登録される

---

### Requirement: /Applicationsインストール

システムは/Applicationsフォルダにインストール可能なDMGを提供しなければならない（MUST）

#### Scenario: DMGからインストールする
- Given: 公証済みDMGを開いている
- When: アプリアイコンをApplicationsフォルダにドラッグする
- Then: /Applications/LifeTracker.appにインストールされる

#### Scenario: インストール後に起動する
- Given: /Applicationsにアプリがインストールされている
- When: Launchpadからアプリを起動する
- Then: アプリが正常に起動し、メニューバーにアイコンが表示される

