# 設計: コントロールパネルアプリ

## アーキテクチャ概要

```
┌─────────────────────────────────────────────────────────────┐
│                    LifeTracker.app                          │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  app.py (rumps)                                      │   │
│  │  ├─ メニューバーアイコン                              │   │
│  │  ├─ ステータス表示                                   │   │
│  │  ├─ キャプチャ制御                                   │   │
│  │  └─ 設定ウィンドウ起動                               │   │
│  └─────────────────────────────────────────────────────┘   │
│                          │                                  │
│                          ▼                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  ui/settings.html (pywebview)                        │   │
│  │  ├─ 設定フォーム                                     │   │
│  │  ├─ レポート生成UI                                   │   │
│  │  └─ Python Bridge経由でconfig.json読み書き          │   │
│  └─────────────────────────────────────────────────────┘   │
│                          │                                  │
│                          ▼                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  config.json                                         │   │
│  │  ├─ capture_interval_seconds                         │   │
│  │  ├─ screenshot_retention_days                        │   │
│  │  ├─ output_directory                                 │   │
│  │  ├─ excluded_apps                                    │   │
│  │  ├─ ai_prompt_template                               │   │
│  │  └─ auto_start_capture                               │   │
│  └─────────────────────────────────────────────────────┘   │
│                          │                                  │
│                          ▼                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │  worklog_capture.py / generate_report.py             │   │
│  │  （既存機能、config.json参照に変更）                  │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

## コンポーネント詳細

### 1. メニューバーアプリ (app.py)

```python
# rumpsベースのメニューバーアプリ
import rumps

class LifeTrackerApp(rumps.App):
    def __init__(self):
        super().__init__("LifeTracker", icon="icon.png")
        self.menu = [
            "ステータス: キャプチャ中",
            None,  # separator
            rumps.MenuItem("キャプチャ開始/停止", callback=self.toggle_capture),
            rumps.MenuItem("今日のレポート生成", callback=self.generate_today),
            rumps.MenuItem("期間指定でレポート生成...", callback=self.generate_range),
            None,
            rumps.MenuItem("設定...", callback=self.open_settings),
        ]
```

### 2. 設定ウィンドウ (ui/)

```
ui/
├── settings.html      # メインUI
├── styles.css         # スタイル
├── script.js          # フロントエンドロジック
└── api.py             # Python Bridge API
```

pywebviewのPython Bridge経由で設定の読み書きを行う:

```python
class Api:
    def get_config(self):
        return load_config()

    def save_config(self, config):
        save_config(config)
        return {"success": True}

    def generate_report(self, start_date, end_date):
        # generate_report.pyを呼び出し
        pass
```

### 3. 設定ファイル (config.json)

```json
{
  "capture": {
    "interval_seconds": 60,
    "auto_start": true,
    "excluded_apps": ["Finder", "SystemPreferences"]
  },
  "storage": {
    "screenshot_retention_days": 3,
    "output_directory": "/path/to/obsidian/vault",
    "report_subdirectory": "worklog-reports"
  },
  "report": {
    "ai_prompt_template": "以下の作業ログから日報を生成してください...",
    "day_boundary_hour": 3
  }
}
```

### 4. キャプチャプロセス管理

メニューバーアプリからキャプチャを制御する方式:

**案A: サブプロセス方式**
- app.pyからworklog_capture.pyをサブプロセスとして起動/停止
- シンプルだが、プロセス間通信が必要

**案B: 統合方式（推奨）**
- worklog_capture.pyの機能をapp.pyに統合
- キャプチャループをスレッドで実行
- 直接制御可能、状態管理が容易

## ディレクトリ構成（変更後）

```
scripts/worklog/
├── app.py                    # 新規: メインアプリ
├── capture.py                # worklog_capture.pyからリファクタ
├── report.py                 # generate_report.pyからリファクタ
├── config.py                 # 設定管理
├── config.json               # 新規: JSON設定ファイル
├── ui/
│   ├── settings.html
│   ├── styles.css
│   ├── script.js
│   └── api.py
├── resources/
│   └── icon.png
├── logs/
├── screenshots/
└── reports/
```

## ビルド・配布パイプライン

```
開発ディレクトリ
    │
    ├─ make build
    │   └─ PyInstaller でバンドル
    │
    ├─ make sign
    │   └─ codesign でコード署名
    │
    ├─ make notarize
    │   └─ xcrun notarytool で公証
    │
    ├─ make dmg
    │   └─ create-dmg でDMG作成
    │
    └─ make deploy
        └─ /Applications/LifeTracker.app に配置
```

## 設定ファイル移行

config.env → config.json への移行:

1. 初回起動時にconfig.envが存在すればconfig.jsonに変換
2. 以降はconfig.jsonのみ使用
3. config.envは非推奨としてドキュメントに記載

## TCC権限の考慮

画面収録権限は/Applicationsにインストールされたアプリに対して付与される:

1. ビルド時にBundle Identifierを固定（com.oratta.lifetracker）
2. 初回起動時に権限リクエスト
3. ログイン項目への自動登録機能を提供
