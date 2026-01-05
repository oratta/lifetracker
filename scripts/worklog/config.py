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
        return Path("/Users/oratta/Dropbox/WorkSpace/00_IndieDev/LifeTracker/LifeTracker-ver0.1.0/scripts/worklog")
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
    "paths": {
        "report_save_path": "/Users/oratta/Dropbox/Application/Obsidian/oratta2025/90 - LLM/worklog-reports"
    },
    "report": {
        "prompt_template": """Based on this work log summary, write a brief daily report in Japanese.

Format:
## 作業サマリー
(Summarize the main work done in 2-3 sentences)

## 作業リスト
(List major tasks/activities from the log)

## 使用ツール・アプリ
(List main applications used)

Keep the report concise and focused on productive activities.
Work log:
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

    def to_dict(self) -> dict:
        """Return full configuration as dictionary."""
        return self._config.copy()


# Global config instance
def get_config() -> Config:
    """Get global configuration instance."""
    return Config()
