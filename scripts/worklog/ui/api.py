"""
api.py - Python Bridge for Settings and Report UI

Provides API endpoints for pywebview to interact with the config module
and report generation.
"""

import subprocess
import webview
from pathlib import Path
import sys
import ctypes
import ctypes.util

# Set process name early (before any GUI initialization)
APP_NAME = "Worklog 設定"
REPORT_APP_NAME = "レポート生成"

try:
    # Set process name using libc (affects menu bar on macOS)
    libc = ctypes.CDLL(ctypes.util.find_library('c'))
    libc.setprogname(APP_NAME.encode('utf-8'))
except Exception:
    pass

try:
    # Also set via Foundation framework
    from Foundation import NSBundle
    bundle = NSBundle.mainBundle()
    if bundle:
        info = bundle.localizedInfoDictionary() or bundle.infoDictionary()
        if info:
            info['CFBundleName'] = APP_NAME
except Exception:
    pass

# Ensure parent directory is in path for imports
_parent_dir = str(Path(__file__).parent.parent.resolve())
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

from config import get_config, DEFAULT_CONFIG


class SettingsAPI:
    """API class exposed to JavaScript via pywebview."""

    def __init__(self):
        self._window = None
        self._config = get_config()

    def set_window(self, window):
        """Set the webview window reference."""
        self._window = window

    def get_settings(self) -> dict:
        """Get current settings."""
        return self._config.to_dict()

    def get_default_settings(self) -> dict:
        """Get default settings."""
        return DEFAULT_CONFIG.copy()

    def save_settings(self, settings: dict) -> bool:
        """Save settings to config file."""
        try:
            # Update capture settings
            if 'capture' in settings:
                for key, value in settings['capture'].items():
                    self._config.set(f'capture.{key}', value)

            # Update path settings
            if 'paths' in settings:
                for key, value in settings['paths'].items():
                    self._config.set(f'paths.{key}', value)

            # Update report settings
            if 'report' in settings:
                for key, value in settings['report'].items():
                    self._config.set(f'report.{key}', value)

            self._config.save()
            return True
        except Exception as e:
            print(f"Error saving settings: {e}")
            return False

    def select_folder(self) -> str:
        """Open folder selection dialog and return selected path."""
        if self._window:
            result = self._window.create_file_dialog(
                webview.FOLDER_DIALOG,
                allow_multiple=False
            )
            if result and len(result) > 0:
                return result[0]
        return ""

    def close_window(self):
        """Close the settings window."""
        import threading
        def delayed_close():
            import time
            time.sleep(0.1)
            if self._window:
                self._window.destroy()
        threading.Thread(target=delayed_close, daemon=True).start()
        return True


def _set_menu_bar_name():
    """Set the menu bar application name after GUI is initialized."""
    try:
        from AppKit import NSApplication
        import time
        # Small delay to ensure menu is created
        time.sleep(0.1)
        app = NSApplication.sharedApplication()
        mainMenu = app.mainMenu()
        if mainMenu and mainMenu.numberOfItems() > 0:
            appMenuItem = mainMenu.itemAtIndex_(0)
            if appMenuItem:
                appMenuItem.setTitle_(APP_NAME)
                submenu = appMenuItem.submenu()
                if submenu:
                    submenu.setTitle_(APP_NAME)
    except Exception:
        pass


def create_settings_window(on_close=None):
    """
    Create and show the settings window.

    Args:
        on_close: Optional callback function when window is closed
    """
    import threading

    api = SettingsAPI()

    # Get the HTML file path
    html_path = Path(__file__).parent / "settings.html"

    # Create window
    window = webview.create_window(
        title=APP_NAME,
        url=str(html_path),
        width=650,
        height=700,
        resizable=True,
        min_size=(500, 500),
        js_api=api
    )

    api.set_window(window)

    def on_shown():
        """Called when window is shown."""
        _set_menu_bar_name()

    window.events.shown += on_shown

    # Start webview (blocking)
    webview.start()

    if on_close:
        on_close()


def show_settings_window_async():
    """
    Show settings window in a non-blocking way.
    Returns immediately after creating the window.
    """
    import threading

    def run_window():
        create_settings_window()

    thread = threading.Thread(target=run_window, daemon=True)
    thread.start()
    return thread


# ============================================================
# Report Generation UI
# ============================================================

class ReportAPI:
    """API class for report generation UI exposed to JavaScript via pywebview."""

    def __init__(self):
        self._window = None
        self._config = get_config()

    def set_window(self, window):
        """Set the webview window reference."""
        self._window = window

    def generate_report(self, date_str: str) -> dict:
        """
        Generate report for a specific date.

        Args:
            date_str: Date string in YYYY-MM-DD format

        Returns:
            dict with 'success', 'file_path', and optionally 'error' keys
        """
        try:
            script_path = Path(__file__).parent.parent / "generate_report.py"

            # Convert YYYY-MM-DD to YYYYMMDD format expected by generate_report.py
            date_for_script = date_str.replace("-", "")

            result = subprocess.run(
                [sys.executable, str(script_path), "--date", date_for_script],
                capture_output=True,
                text=True,
                timeout=180,
                cwd=str(script_path.parent)
            )

            # Try to extract file path from output
            file_path = None
            for line in result.stdout.split('\n'):
                if 'Report saved to:' in line:
                    # Extract path from output
                    import re
                    match = re.search(r'Report saved to:\s*(.+\.md)', line)
                    if match:
                        file_path = match.group(1).strip()
                        break

            # If report was saved, consider it a success even if there were other errors
            if file_path and Path(file_path).exists():
                return {
                    "success": True,
                    "file_path": file_path,
                    "output": result.stdout
                }

            if result.returncode == 0:
                # If not found in output, construct expected path
                if not file_path:
                    reports_dir = Path(__file__).parent.parent / "reports"
                    file_path = str(reports_dir / f"{date_for_script}.md")

                return {
                    "success": True,
                    "file_path": file_path,
                    "output": result.stdout
                }
            else:
                error_msg = result.stderr.strip() if result.stderr else "Unknown error"
                # Check if it's just "no screenshots" or "no log entries"
                stdout_lower = result.stdout.lower()
                if "no log entries" in stdout_lower or "no screenshots" in error_msg.lower():
                    return {
                        "success": False,
                        "error": None,  # Not a real error, just no data
                        "output": result.stdout
                    }
                return {
                    "success": False,
                    "error": error_msg,
                    "output": result.stdout
                }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "error": "レポート生成がタイムアウトしました（3分以上）"
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }

    def open_file(self, file_path: str) -> bool:
        """Open a file with the default application."""
        try:
            subprocess.run(["open", file_path], check=True)
            return True
        except Exception:
            return False

    def open_folder(self, file_path: str) -> bool:
        """Open the folder containing the file in Finder."""
        try:
            folder = str(Path(file_path).parent)
            subprocess.run(["open", folder], check=True)
            return True
        except Exception:
            return False

    def close_window(self):
        """Close the report window."""
        import threading
        def delayed_close():
            import time
            time.sleep(0.1)
            if self._window:
                self._window.destroy()
        threading.Thread(target=delayed_close, daemon=True).start()
        return True


def _set_report_menu_bar_name():
    """Set the menu bar application name for report window."""
    try:
        from AppKit import NSApplication
        import time
        time.sleep(0.1)
        app = NSApplication.sharedApplication()
        mainMenu = app.mainMenu()
        if mainMenu and mainMenu.numberOfItems() > 0:
            appMenuItem = mainMenu.itemAtIndex_(0)
            if appMenuItem:
                appMenuItem.setTitle_(REPORT_APP_NAME)
                submenu = appMenuItem.submenu()
                if submenu:
                    submenu.setTitle_(REPORT_APP_NAME)
    except Exception:
        pass


def create_report_window(on_close=None):
    """
    Create and show the report generation window.

    Args:
        on_close: Optional callback function when window is closed
    """
    api = ReportAPI()

    # Get the HTML file path
    html_path = Path(__file__).parent / "report.html"

    # Create window
    window = webview.create_window(
        title=REPORT_APP_NAME,
        url=str(html_path),
        width=550,
        height=550,
        resizable=True,
        min_size=(450, 450),
        js_api=api
    )

    api.set_window(window)

    def on_shown():
        """Called when window is shown."""
        _set_report_menu_bar_name()

    window.events.shown += on_shown

    # Start webview (blocking)
    webview.start()

    if on_close:
        on_close()


def show_report_window_async():
    """
    Show report window in a non-blocking way.
    Returns immediately after creating the window.
    """
    import threading

    def run_window():
        create_report_window()

    thread = threading.Thread(target=run_window, daemon=True)
    thread.start()
    return thread


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true", help="Open report window instead of settings")
    args = parser.parse_args()

    if args.report:
        create_report_window()
    else:
        create_settings_window()
