# Worklog - 作業ログ記録アプリ

macOSメニューバーから操作できる作業ログ記録アプリです。定期的にスクリーンショットを撮影し、OCRでテキストを抽出して、AIで日次レポートを生成します。

## 機能

- 定期的なスクリーンショット撮影（デフォルト30秒間隔）
- OCRによるテキスト抽出
- AIによる日次作業レポート生成
- 設定ウィンドウ（キャプチャ間隔、保存先、AIプロンプト等）
- ログイン時自動起動

## 必要条件

- macOS 13.0以上
- Python 3.11以上
- 画面収録権限（システム設定 > プライバシーとセキュリティ > 画面収録）

## インストール

### 開発モード

```bash
# 依存パッケージのインストール
pip install rumps pywebview ocrmac pillow

# 開発モードで実行
make dev
```

### ビルド＆デプロイ

```bash
# ビルドのみ
make build

# ビルド＆デプロイ（/Applicationsへインストール）
make deploy

# アプリを起動
open /Applications/Worklog.app
```

## Makeコマンド

| コマンド | 説明 |
|----------|------|
| `make build` | Worklog.appをビルド |
| `make deploy` | ビルドして/Applicationsへデプロイ |
| `make dev` | 開発モードで実行 |
| `make run` | ビルド済みアプリを起動 |
| `make clean` | ビルド成果物を削除 |
| `make rebuild` | クリーン→ビルド→起動 |

## 使い方

1. メニューバーの📷アイコンをクリック
2. 「キャプチャ開始」でスクリーンショット記録を開始
3. 「今日のレポート生成」で日次レポートを作成
4. 「設定を開く」で各種設定を変更

## 設定項目

- **キャプチャ間隔**: スクリーンショットの撮影間隔（秒）
- **スクショ保存日数**: 古いスクリーンショットの自動削除日数
- **レポート保存先**: 生成したレポートの保存フォルダ
- **AIプロンプト**: レポート生成時のプロンプトテンプレート
- **除外アプリ**: キャプチャから除外するアプリ一覧

## ファイル構成

```
scripts/worklog/
├── app.py              # メニューバーアプリ本体
├── config.py           # 設定管理モジュール
├── config.json         # 設定ファイル
├── worklog_capture.py  # スクリーンショット撮影
├── generate_report.py  # レポート生成
├── ui/                 # 設定・レポートUI
│   ├── api.py          # Python Bridge
│   ├── settings.html/js
│   └── report.html/js
├── Worklog.spec        # PyInstaller設定
├── Makefile            # ビルドコマンド
└── deploy.sh           # デプロイスクリプト
```

## ログイン時自動起動

ビルド済みアプリ（/Applications/Worklog.app）をインストール後：

1. メニューバーの📷アイコンをクリック
2. 「ログイン時に起動」をクリック

または手動で設定：
- システム設定 > 一般 > ログイン項目 > Worklogを追加
