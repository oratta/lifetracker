"""
api.py - Python Bridge for Settings UI

Provides API endpoints for pywebview to interact with the config module.
"""

import webview
from pathlib import Path
import sys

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
        if self._window:
            self._window.destroy()


def create_settings_window(on_close=None):
    """
    Create and show the settings window.

    Args:
        on_close: Optional callback function when window is closed
    """
    api = SettingsAPI()

    # Get the HTML file path
    html_path = Path(__file__).parent / "settings.html"

    # Create window
    window = webview.create_window(
        title="Worklog 設定",
        url=str(html_path),
        width=650,
        height=700,
        resizable=True,
        min_size=(500, 500),
        js_api=api
    )

    api.set_window(window)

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


if __name__ == "__main__":
    # Test the settings window
    create_settings_window()
