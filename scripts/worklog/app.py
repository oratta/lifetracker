#!/usr/bin/env python3
"""
app.py - Worklog Control Panel Menu Bar Application

A rumps-based macOS menu bar app that controls worklog capture
and report generation.
"""

import os
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import rumps

from config import get_config, SCRIPT_DIR, LOGS_DIR, SCREENSHOTS_DIR

# Load configuration
_config = get_config()

# App bundle path (when running as bundled app)
APP_BUNDLE_NAME = "Worklog.app"

# Menu bar icons
ASSETS_DIR = SCRIPT_DIR / "assets"
ICON_RECORDING = str(ASSETS_DIR / "icon_recording.png")
ICON_PAUSED = str(ASSETS_DIR / "icon_paused.png")


def is_bundled_app() -> bool:
    """Check if running as PyInstaller bundled app."""
    return getattr(sys, 'frozen', False)


def get_app_path() -> str:
    """Get the application path for login item."""
    if is_bundled_app():
        # Running as bundled app - get the .app bundle path
        # sys.executable points to the binary inside the bundle
        exe_path = Path(sys.executable)
        # Navigate up to the .app bundle
        for parent in exe_path.parents:
            if parent.suffix == '.app':
                return str(parent)
        return str(exe_path)
    else:
        # Development mode - return script path
        return str(SCRIPT_DIR / "app.py")


def is_login_item() -> bool:
    """Check if app is in login items."""
    app_path = get_app_path()
    script = f'''
    tell application "System Events"
        set loginItems to name of every login item
        return loginItems contains "{Path(app_path).stem}"
    end tell
    '''
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=5
        )
        return result.stdout.strip().lower() == "true"
    except Exception:
        return False


def add_login_item() -> bool:
    """Add app to login items."""
    app_path = get_app_path()
    if not is_bundled_app():
        return False  # Only works for bundled apps

    script = f'''
    tell application "System Events"
        make login item at end with properties {{path:"{app_path}", hidden:false}}
    end tell
    '''
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except Exception:
        return False


def remove_login_item() -> bool:
    """Remove app from login items."""
    app_path = get_app_path()
    app_name = Path(app_path).stem

    script = f'''
    tell application "System Events"
        delete login item "{app_name}"
    end tell
    '''
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            timeout=5
        )
        return result.returncode == 0
    except Exception:
        return False


def check_screen_recording_permission() -> bool:
    """
    Check if screen recording permission is granted.
    Returns True if permission is granted, False otherwise.
    """
    import tempfile
    try:
        # Try to capture a small screenshot - if permission denied, it will fail or be empty
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=True) as tmp:
            result = subprocess.run(
                ["/usr/sbin/screencapture", "-x", "-t", "jpg", "-D", "1", tmp.name],
                capture_output=True,
                timeout=5
            )
            # Check if file was created and has content
            if result.returncode == 0 and os.path.exists(tmp.name):
                size = os.path.getsize(tmp.name)
                return size > 0
    except Exception:
        pass
    return False


class WorklogApp(rumps.App):
    """Worklog Control Panel menu bar application."""

    def __init__(self):
        super().__init__(
            name="Worklog",
            icon=ICON_PAUSED,
            template=True,  # Template icon adapts to light/dark mode
            quit_button=None  # Custom quit handling
        )

        # State
        self.capture_running = False
        self.capture_thread = None
        self.last_capture_time = None

        # Window process tracking
        self._settings_process = None
        self._report_process = None

        # Build menu
        self._build_menu()

    def _is_process_running(self, process):
        """Check if a subprocess is still running."""
        if process is None:
            return False
        return process.poll() is None

    def _activate_window(self, window_title):
        """Activate an existing window by title using AppleScript."""
        script = f'''
        tell application "System Events"
            set frontmost of (first process whose name contains "Python") to true
        end tell
        '''
        try:
            subprocess.run(["osascript", "-e", script], capture_output=True, timeout=2)
        except Exception:
            pass

    def _build_menu(self):
        """Build the menu structure."""
        # Check login item status
        login_item_title = "✓ ログイン時に起動" if is_login_item() else "ログイン時に起動"

        self.menu = [
            rumps.MenuItem("ステータス: 停止中", callback=None),
            None,  # Separator
            rumps.MenuItem("キャプチャ開始", callback=self.toggle_capture),
            None,  # Separator
            rumps.MenuItem("今日のレポート生成", callback=self.generate_today_report),
            rumps.MenuItem("期間指定でレポート生成...", callback=self.generate_period_report),
            None,  # Separator
            rumps.MenuItem("設定を開く", callback=self.open_settings),
            rumps.MenuItem("ログフォルダを開く", callback=self.open_logs_folder),
            rumps.MenuItem(login_item_title, callback=self.toggle_login_item),
            None,  # Separator
            rumps.MenuItem("終了", callback=self.quit_app),
        ]

    def _update_status(self):
        """Update status menu item and icon."""
        status_item = self.menu["ステータス: 停止中"]
        if self.capture_running:
            if self.last_capture_time:
                time_str = self.last_capture_time.strftime("%H:%M:%S")
                status_item.title = f"ステータス: 実行中 (最終: {time_str})"
            else:
                status_item.title = "ステータス: 実行中"
            self.icon = ICON_RECORDING
        else:
            status_item.title = "ステータス: 停止中"
            self.icon = ICON_PAUSED

    def _capture_loop(self):
        """Background capture loop."""
        interval = _config.capture_interval

        while self.capture_running:
            try:
                # Import here to avoid circular imports
                from worklog_capture import main as capture_main
                capture_main()
                self.last_capture_time = datetime.now()
                self._update_status()
            except Exception as e:
                print(f"Capture error: {e}")

            # Wait for interval, checking for stop signal
            for _ in range(interval):
                if not self.capture_running:
                    break
                time.sleep(1)

    @rumps.clicked("キャプチャ開始")
    def toggle_capture(self, sender):
        """Toggle capture on/off."""
        if self.capture_running:
            # Stop capture
            self.capture_running = False
            if self.capture_thread:
                self.capture_thread.join(timeout=5)
            sender.title = "キャプチャ開始"
            self._update_status()
        else:
            # Check screen recording permission first
            if not check_screen_recording_permission():
                self._show_notification(
                    "権限が必要です",
                    "システム設定 > プライバシーとセキュリティ > 画面収録 で Worklog を許可してください"
                )
                # Open System Settings to the right pane
                subprocess.run([
                    "open", "x-apple.systempreferences:com.apple.preference.security?Privacy_ScreenCapture"
                ])
                return

            # Start capture
            self.capture_running = True
            sender.title = "キャプチャ停止"
            self.capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
            self.capture_thread.start()
            self._update_status()

    @rumps.clicked("今日のレポート生成")
    def generate_today_report(self, _):
        """Generate report for today."""
        threading.Thread(target=self._run_report_generation, daemon=True).start()

    def _run_report_generation(self, date_str=None):
        """Run report generation in background."""
        try:
            script_path = SCRIPT_DIR / "generate_report.py"
            cmd = [sys.executable, str(script_path)]
            if date_str:
                cmd.extend(["--date", date_str])

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180,
                cwd=str(SCRIPT_DIR)
            )

            if result.returncode == 0:
                self._show_notification("レポート生成完了", "レポートが正常に生成されました")
            else:
                self._show_notification("レポート生成エラー", result.stderr[:100] if result.stderr else "Unknown error")
        except Exception as e:
            self._show_notification("レポート生成エラー", str(e)[:100])

    def _show_notification(self, title, message):
        """Show notification (fallback to print if rumps notification fails)."""
        try:
            rumps.notification(
                title=title,
                subtitle="Worklog",
                message=message
            )
        except Exception:
            print(f"[Notification] {title}: {message}")

    @rumps.clicked("期間指定でレポート生成...")
    def generate_period_report(self, _):
        """Open report generation window with date picker."""
        # Check if report window is already open
        if self._is_process_running(self._report_process):
            self._activate_window("レポート")
            return

        try:
            # Launch report window in separate process (pywebview needs main thread)
            api_path = SCRIPT_DIR / "ui" / "api.py"
            self._report_process = subprocess.Popen(
                [sys.executable, str(api_path), "--report"],
                cwd=str(SCRIPT_DIR)
            )
        except Exception as e:
            print(f"Failed to open report window: {e}")
            self._show_notification("エラー", "レポート生成ウィンドウを開けませんでした")

    @rumps.clicked("設定を開く")
    def open_settings(self, _):
        """Open settings window in separate process."""
        # Check if settings window is already open
        if self._is_process_running(self._settings_process):
            self._activate_window("設定")
            return

        try:
            # Launch settings window in separate process (pywebview needs main thread)
            api_path = SCRIPT_DIR / "ui" / "api.py"
            self._settings_process = subprocess.Popen(
                [sys.executable, str(api_path)],
                cwd=str(SCRIPT_DIR)
            )
        except Exception as e:
            print(f"Failed to open settings window: {e}")
            # Fallback: open config.json in default editor
            config_path = SCRIPT_DIR / "config.json"
            subprocess.run(["open", str(config_path)])

    @rumps.clicked("ログフォルダを開く")
    def open_logs_folder(self, _):
        """Open logs folder in Finder."""
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.run(["open", str(LOGS_DIR)])

    def toggle_login_item(self, sender):
        """Toggle login item status."""
        if not is_bundled_app():
            self._show_notification(
                "開発モード",
                "ログイン項目機能はアプリをビルド後に利用できます"
            )
            return

        if is_login_item():
            if remove_login_item():
                sender.title = "ログイン時に起動"
                self._show_notification("ログイン項目", "ログイン項目から削除しました")
            else:
                self._show_notification("エラー", "ログイン項目の削除に失敗しました")
        else:
            if add_login_item():
                sender.title = "✓ ログイン時に起動"
                self._show_notification("ログイン項目", "ログイン項目に追加しました")
            else:
                self._show_notification("エラー", "ログイン項目の追加に失敗しました")

    @rumps.clicked("終了")
    def quit_app(self, _):
        """Quit the application."""
        if self.capture_running:
            self.capture_running = False
            if self.capture_thread:
                self.capture_thread.join(timeout=3)
        rumps.quit_application()


def main():
    """Run the menu bar application."""
    app = WorklogApp()
    app.run()


if __name__ == "__main__":
    main()
