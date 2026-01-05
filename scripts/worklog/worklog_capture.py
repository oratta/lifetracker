#!/usr/bin/env python3
"""
worklog_capture.py - Screenshot capture and OCR for work logging

Captures screenshots from all displays, extracts text via OCR,
and saves to JSONL log files. Uses 3 AM as the day boundary.
"""

import json
import os
import signal
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

# OCR library (macOS Vision Framework)
try:
    from ocrmac import ocrmac
except ImportError:
    print("Error: ocrmac not installed. Run: pip install ocrmac")
    exit(1)


def get_base_dir() -> Path:
    """
    Get base directory for worklog files.
    Handles both normal Python and PyInstaller bundled execution.
    """
    # Check if running as PyInstaller bundle
    if getattr(sys, 'frozen', False):
        # Running as bundled app - use fixed path
        return Path("/Users/oratta/Dropbox/WorkSpace/00_IndieDev/LifeTracker/LifeTracker-ver0.1.0/scripts/worklog")
    else:
        # Running as normal Python script
        return Path(__file__).parent.resolve()


# Configuration - use script directory as base
SCRIPT_DIR = get_base_dir()
CONFIG_FILE = SCRIPT_DIR / "config.env"
LOGS_DIR = SCRIPT_DIR / "logs"
SCREENSHOTS_DIR = SCRIPT_DIR / "screenshots"
DAY_BOUNDARY_HOUR = 3  # 3 AM
DEFAULT_SCREENSHOT_RETENTION_DAYS = 3


def load_config() -> dict:
    """Load configuration from config.env file."""
    config = {}
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    config[key.strip()] = value.strip()
    return config


def get_screenshot_retention_days() -> int:
    """Get screenshot retention days from config."""
    config = load_config()
    try:
        return int(config.get("SCREENSHOT_RETENTION_DAYS", DEFAULT_SCREENSHOT_RETENTION_DAYS))
    except ValueError:
        return DEFAULT_SCREENSHOT_RETENTION_DAYS


def get_logical_date() -> str:
    """
    Calculate logical date based on 3 AM boundary.
    Before 3 AM -> previous day's date
    After 3 AM -> current day's date
    """
    now = datetime.now()
    if now.hour < DAY_BOUNDARY_HOUR:
        logical_date = now - timedelta(days=1)
    else:
        logical_date = now
    return logical_date.strftime("%Y%m%d")


def ensure_log_directory():
    """Create log directory if it doesn't exist."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)


def get_active_window_info() -> dict:
    """
    Get active application and window title using AppleScript.
    Uses System Events only to avoid timeouts with Electron apps.
    Uses 'displayed name' to get proper app names (e.g., Antigravity instead of Electron).
    """
    script = '''
    tell application "System Events"
        set frontProcess to first application process whose frontmost is true
        set frontApp to displayed name of frontProcess
        try
            set windowTitle to name of front window of frontProcess
        on error
            set windowTitle to ""
        end try
    end tell

    return frontApp & "|" & windowTitle
    '''

    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            parts = result.stdout.strip().split("|", 1)
            return {
                "app": parts[0] if parts else "Unknown",
                "window_title": parts[1] if len(parts) > 1 else ""
            }
    except (subprocess.TimeoutExpired, Exception) as e:
        print(f"AppleScript error: {e}")

    return {"app": "Unknown", "window_title": ""}


def get_display_count() -> int:
    """
    Get the number of connected displays using system_profiler.
    """
    try:
        result = subprocess.run(
            ["/usr/sbin/system_profiler", "SPDisplaysDataType", "-json"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            displays = data.get("SPDisplaysDataType", [])
            count = 0
            for gpu in displays:
                ndrvs = gpu.get("spdisplays_ndrvs", [])
                count += len(ndrvs)
            return max(count, 1)
    except Exception as e:
        print(f"Display detection error: {e}")

    return 1  # Default to 1 display


def capture_screenshot(display_id: int) -> str | None:
    """
    Capture screenshot for a specific display as JPEG.
    Returns path to temporary screenshot file.
    """
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        result = subprocess.run(
            ["/usr/sbin/screencapture", "-x", "-t", "jpg", "-D", str(display_id), tmp_path],
            capture_output=True,
            timeout=10
        )
        if result.returncode == 0 and os.path.exists(tmp_path):
            return tmp_path
    except Exception as e:
        print(f"Screenshot error for display {display_id}: {e}")

    # Log stderr if capture failed
    if result and result.stderr:
        print(f"Screenshot stderr: {result.stderr.decode() if isinstance(result.stderr, bytes) else result.stderr}")

    # Cleanup on failure
    if os.path.exists(tmp_path):
        os.unlink(tmp_path)
    return None


def save_screenshot(tmp_path: str, display_id: int, timestamp: str) -> str | None:
    """
    Save screenshot to permanent storage.
    Returns the saved file path.
    """
    logical_date = get_logical_date()
    date_dir = SCREENSHOTS_DIR / logical_date
    date_dir.mkdir(parents=True, exist_ok=True)

    # Format: HHMMSS_d1.jpg
    time_str = timestamp[11:19].replace(":", "")
    filename = f"{time_str}_d{display_id}.jpg"
    dest_path = date_dir / filename

    try:
        shutil.copy2(tmp_path, dest_path)
        return str(dest_path)
    except Exception as e:
        print(f"Failed to save screenshot: {e}")
        return None


def cleanup_old_screenshots():
    """Delete screenshots older than retention period."""
    retention_days = get_screenshot_retention_days()
    if retention_days <= 0:
        return

    cutoff_date = datetime.now() - timedelta(days=retention_days)

    if not SCREENSHOTS_DIR.exists():
        return

    for date_dir in SCREENSHOTS_DIR.iterdir():
        if not date_dir.is_dir():
            continue

        try:
            dir_date = datetime.strptime(date_dir.name, "%Y%m%d")
            if dir_date < cutoff_date:
                shutil.rmtree(date_dir)
                print(f"Cleaned up old screenshots: {date_dir.name}")
        except ValueError:
            # Skip directories that don't match date format
            continue


def extract_text_from_image(image_path: str) -> str:
    """
    Extract text from image using macOS Vision Framework (ocrmac).
    """
    try:
        annotations = ocrmac.OCR(image_path).recognize()
        # annotations is a list of (text, confidence, bbox) tuples
        texts = [item[0] for item in annotations]
        return " ".join(texts)
    except Exception as e:
        print(f"OCR error: {e}")
        return ""


def delete_screenshot(path: str):
    """Delete temporary screenshot file."""
    try:
        if path and os.path.exists(path):
            os.unlink(path)
    except Exception as e:
        print(f"Failed to delete screenshot: {e}")


def save_log_entry(entry: dict):
    """
    Append log entry to JSONL file for the logical date.
    """
    logical_date = get_logical_date()
    log_file = LOGS_DIR / f"log_{logical_date}.jsonl"

    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"Failed to save log: {e}")


def main():
    """Main capture routine."""
    ensure_log_directory()

    # Cleanup old screenshots at the start
    cleanup_old_screenshots()

    timestamp = datetime.now().isoformat()
    window_info = get_active_window_info()
    display_count = get_display_count()

    print(f"[{timestamp[:19]}] {window_info['app']} - {display_count} display(s)")

    for display_id in range(1, display_count + 1):
        # Capture screenshot
        tmp_screenshot_path = capture_screenshot(display_id)

        if tmp_screenshot_path:
            # Extract text via OCR
            ocr_text = extract_text_from_image(tmp_screenshot_path)

            # Save screenshot to permanent storage
            saved_path = save_screenshot(tmp_screenshot_path, display_id, timestamp)

            # Delete temporary screenshot
            delete_screenshot(tmp_screenshot_path)

            # Create log entry
            entry = {
                "timestamp": timestamp,
                "display_id": display_id,
                "app": window_info["app"],
                "window_title": window_info["window_title"],
                "ocr_text": ocr_text[:5000] if ocr_text else "",  # Limit text length
                "screenshot": saved_path  # Reference to saved screenshot
            }

            # Save to log
            save_log_entry(entry)

            char_count = len(ocr_text) if ocr_text else 0
            print(f"  Display {display_id}: {char_count} chars")
        else:
            print(f"  Display {display_id}: capture failed")


def run_daemon_mode():
    """
    Run in daemon mode: continuously capture every 60 seconds.
    Handles SIGTERM and SIGINT for graceful shutdown.
    """
    running = True

    def signal_handler(signum, frame):
        nonlocal running
        running = False
        print(f"[{datetime.now().isoformat()[:19]}] Received signal {signum}, shutting down...")

    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)

    print(f"[{datetime.now().isoformat()[:19]}] Starting Worklog Capture Daemon...")
    print(f"  Base directory: {SCRIPT_DIR}")
    print(f"  Capture interval: 60 seconds")

    while running:
        try:
            main()
        except Exception as e:
            print(f"[{datetime.now().isoformat()[:19]}] Capture error: {e}")

        # Wait 60 seconds, checking for shutdown signal every second
        for _ in range(60):
            if not running:
                break
            time.sleep(1)

    print(f"[{datetime.now().isoformat()[:19]}] Daemon stopped.")


if __name__ == "__main__":
    # If running as bundled app (PyInstaller), default to daemon mode
    if getattr(sys, 'frozen', False):
        run_daemon_mode()
    elif "--daemon" in sys.argv:
        run_daemon_mode()
    else:
        main()
