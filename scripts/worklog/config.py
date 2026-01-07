"""
config.py - Configuration management for Worklog system

Provides unified configuration loading/saving with JSON format.
Supports migration from legacy config.env format.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any, Optional


def get_base_dir() -> Path:
    """Get base directory for worklog files."""
    if getattr(sys, 'frozen', False):
        # For PyInstaller bundles, use ~/Library/Application Support/Worklog
        app_support = Path.home() / "Library" / "Application Support" / "Worklog"
        app_support.mkdir(parents=True, exist_ok=True)
        return app_support
    else:
        return Path(__file__).parent.resolve()


# Paths
SCRIPT_DIR = get_base_dir()
CONFIG_JSON_PATH = SCRIPT_DIR / "config.json"
CONFIG_ENV_PATH = SCRIPT_DIR / "config.env"
LOGS_DIR = SCRIPT_DIR / "logs"
SCREENSHOTS_DIR = SCRIPT_DIR / "screenshots"

# Default configuration values
DEFAULT_CONFIG = {
    "capture": {
        "interval_seconds": 60,
        "day_boundary_hour": 3,
        "screenshot_retention_days": 3,
        "exclude_apps": []
    },
    "idle_detection": {
        "enabled": True,
        "min_idle_minutes": 3,
        "ocr_similarity_threshold": 0.95,
        "mtg_apps": ["zoom.us", "Zoom", "Microsoft Teams", "Slack", "Discord", "FaceTime", "Google Meet", "Webex", "Skype"]
    },
    "paths": {
        "report_save_path": ""
    },
    "report": {
        "prompt_template": """以下のワークログに基づいて、日本語で日報を作成してください。

## 分析のポイント
- 「Detailed Work Context by App」セクションのOCRデータから、具体的に何の作業をしていたか推測してください
- ファイル名、プロジェクト名、ウィンドウタイトルから作業内容を特定してください
- 単なる「アプリを使った」ではなく「何を作業した」かを記述してください

## 出力フォーマット

### 今日の成果
- 具体的なタスクや成果物を記載（例：「LifeTrackerプロジェクトのUI実装」「tasks.mdの更新」など）
- OCRから読み取れるファイル名やプロジェクト名を活用
- 小さな進捗でもポジティブに捉えて記載

### 作業の詳細
- 各プロジェクト/タスクごとに何をしたか
- コーディング、ドキュメント作成、調査など作業の種類
- 具体的なファイルや機能があれば明記

### 作業時間の分析
- 総作業時間と主要な作業の内訳
- 最も集中して取り組んだ作業とその時間帯
- 開発作業 vs その他の作業の比率

### 良かった点
- 今日うまくいったこと、効率的だったこと
- 集中できた時間帯や要因
- 新しく学んだこと・発見

### 改善できる点
- 時間を取られすぎた作業があれば指摘
- 中断が多かった場合はその原因
- より効率化できそうなポイント

### 明日への申し送り
- 継続中のタスクや次にやるべきこと
- 今日の気づきを活かすためのアクション
- 明日の優先事項の提案

## 注意事項
- ポジティブなトーンで記述し、モチベーションを高める内容にする
- 批判的になりすぎず、建設的なフィードバックを心がける
- 具体的な数値（時間、件数など）を含めて客観性を持たせる
- 簡潔に、要点を絞って記載する

ワークログ:
{work_log}"""
    }
}


class Config:
    """Configuration manager for Worklog system."""

    _instance: Optional["Config"] = None
    _config: dict = {}

    def __new__(cls) -> "Config":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load()
        return cls._instance

    def _load(self) -> None:
        """Load configuration from config.json, falling back to defaults."""
        if CONFIG_JSON_PATH.exists():
            try:
                with open(CONFIG_JSON_PATH, "r", encoding="utf-8") as f:
                    self._config = json.load(f)
                # Merge with defaults to ensure all keys exist
                self._config = self._merge_defaults(self._config, DEFAULT_CONFIG)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Failed to load config.json: {e}")
                self._config = DEFAULT_CONFIG.copy()
        else:
            # Try migration from config.env
            self._migrate_from_env()

    def _merge_defaults(self, config: dict, defaults: dict) -> dict:
        """Recursively merge config with defaults to ensure all keys exist."""
        result = defaults.copy()
        for key, value in config.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_defaults(value, result[key])
            else:
                result[key] = value
        return result

    def _migrate_from_env(self) -> None:
        """Migrate from legacy config.env format."""
        self._config = DEFAULT_CONFIG.copy()

        if CONFIG_ENV_PATH.exists():
            env_config = {}
            with open(CONFIG_ENV_PATH, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, value = line.split("=", 1)
                        env_config[key.strip()] = value.strip()

            # Map env values to new config structure
            if "OBSIDIAN_VAULT_PATH" in env_config:
                self._config["paths"]["obsidian_vault"] = env_config["OBSIDIAN_VAULT_PATH"]
            if "OBSIDIAN_REPORT_DIR" in env_config:
                self._config["paths"]["obsidian_report_dir"] = env_config["OBSIDIAN_REPORT_DIR"]
            if "DAY_BOUNDARY_HOUR" in env_config:
                try:
                    self._config["capture"]["day_boundary_hour"] = int(env_config["DAY_BOUNDARY_HOUR"])
                except ValueError:
                    pass
            if "SCREENSHOT_RETENTION_DAYS" in env_config:
                try:
                    self._config["capture"]["screenshot_retention_days"] = int(env_config["SCREENSHOT_RETENTION_DAYS"])
                except ValueError:
                    pass

            # Save migrated config
            self.save()
            print(f"Migrated configuration from {CONFIG_ENV_PATH} to {CONFIG_JSON_PATH}")

    def save(self) -> None:
        """Save configuration to config.json."""
        with open(CONFIG_JSON_PATH, "w", encoding="utf-8") as f:
            json.dump(self._config, f, indent=2, ensure_ascii=False)

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation.
        Example: config.get("capture.interval_seconds")
        """
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """
        Set configuration value using dot notation.
        Example: config.set("capture.interval_seconds", 120)
        """
        keys = key.split(".")
        config = self._config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value

    def reload(self) -> None:
        """Reload configuration from disk."""
        self._load()

    @property
    def capture_interval(self) -> int:
        return self.get("capture.interval_seconds", 60)

    @property
    def day_boundary_hour(self) -> int:
        return self.get("capture.day_boundary_hour", 3)

    @property
    def screenshot_retention_days(self) -> int:
        return self.get("capture.screenshot_retention_days", 3)

    @property
    def exclude_apps(self) -> list:
        return self.get("capture.exclude_apps", [])

    @property
    def report_save_path(self) -> str:
        """Get report save path, with backwards compatibility."""
        # Try new format first
        path = self.get("paths.report_save_path", "")
        if path:
            return path
        # Fall back to old format (vault + dir)
        vault = self.get("paths.obsidian_vault", "")
        report_dir = self.get("paths.obsidian_report_dir", "")
        if vault and report_dir:
            return f"{vault}/{report_dir}"
        return ""

    @property
    def report_prompt_template(self) -> str:
        return self.get("report.prompt_template", "")

    @property
    def idle_detection_enabled(self) -> bool:
        return self.get("idle_detection.enabled", True)

    @property
    def min_idle_minutes(self) -> int:
        return self.get("idle_detection.min_idle_minutes", 3)

    @property
    def ocr_similarity_threshold(self) -> float:
        return self.get("idle_detection.ocr_similarity_threshold", 0.95)

    @property
    def mtg_apps(self) -> list:
        return self.get("idle_detection.mtg_apps", [])

    def to_dict(self) -> dict:
        """Return full configuration as dictionary."""
        return self._config.copy()


# Global config instance
def get_config() -> Config:
    """Get global configuration instance."""
    return Config()
