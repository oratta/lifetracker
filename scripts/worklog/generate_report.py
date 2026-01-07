#!/usr/bin/env python3
"""
generate_report.py - Daily report generator

Reads work logs, preprocesses them, calculates productivity score,
and generates a Markdown report using Claude Code CLI.
"""

import argparse
import json
import os
import subprocess
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from pathlib import Path

# Configuration module
from config import get_config, SCRIPT_DIR, LOGS_DIR

# Load configuration
_config = get_config()

REPORTS_DIR = SCRIPT_DIR / "reports"


def get_report_save_path() -> Path | None:
    """Get report save path from config."""
    path = _config.report_save_path
    if path:
        return Path(path)
    return None

# Development tool patterns (for scoring)
DEV_APPS = {
    "Code", "Visual Studio Code", "Cursor",
    "Terminal", "iTerm", "iTerm2", "Warp",
    "Xcode", "Android Studio", "IntelliJ IDEA",
    "PyCharm", "WebStorm", "Sublime Text", "Vim", "Neovim",
    "GitHub Desktop", "Tower", "Fork",
    "Docker", "Postman", "Insomnia",
    "Claude", "ChatGPT",
}


# =============================================================================
# Idle Detection Functions
# =============================================================================

def text_similarity(text1: str, text2: str) -> float:
    """Calculate similarity ratio between two OCR texts."""
    if not text1 and not text2:
        return 1.0  # Both empty = same
    if not text1 or not text2:
        return 0.0  # One empty = different
    return SequenceMatcher(None, text1, text2).ratio()


def is_mtg_app(app_name: str) -> bool:
    """Check if the app is a meeting app (should skip idle detection)."""
    mtg_apps = _config.mtg_apps
    return app_name in mtg_apps


def analyze_idle_periods(entries: list[dict]) -> tuple[list[dict], dict]:
    """
    Analyze entries to detect idle periods using OCR text comparison.
    Returns:
        - List of periods with state (working/idle/sleep)
        - Summary stats
    """
    if not entries or not _config.idle_detection_enabled:
        return [], {"idle_minutes": 0, "working_minutes": len(entries), "sleep_minutes": 0}

    threshold = _config.ocr_similarity_threshold
    min_idle_minutes = _config.min_idle_minutes
    capture_interval = _config.capture_interval // 60  # Convert to minutes (approx)
    if capture_interval < 1:
        capture_interval = 1

    # Group entries by timestamp for multi-monitor handling
    by_timestamp = defaultdict(list)
    for entry in entries:
        ts = entry.get("timestamp", "")[:19]
        by_timestamp[ts].append(entry)

    sorted_timestamps = sorted(by_timestamp.keys())
    periods = []
    prev_ocr_texts = {}  # Store previous OCR by display

    # First pass: determine raw state for each timestamp
    raw_states = []
    for i, ts in enumerate(sorted_timestamps):
        ts_entries = by_timestamp[ts]

        # Determine state for this timestamp
        state = "working"
        is_idle = True  # Assume idle until proven otherwise
        has_mtg_app = False
        has_valid_ocr = False  # Track if we have valid OCR to compare
        all_ocr_empty = all(len(e.get("ocr_text", "")) == 0 for e in ts_entries)

        # Check each display
        for entry in ts_entries:
            app = entry.get("app", "")
            ocr_text = entry.get("ocr_text", "")
            display_id = entry.get("display_id", 0)

            # Check for MTG app
            if is_mtg_app(app):
                has_mtg_app = True

            # Only compare if we have meaningful OCR text
            if len(ocr_text) >= 10:
                has_valid_ocr = True

                # Compare with previous OCR for this display
                if display_id in prev_ocr_texts and len(prev_ocr_texts.get(display_id, "")) >= 10:
                    similarity = text_similarity(prev_ocr_texts[display_id], ocr_text)
                    if similarity < threshold:
                        is_idle = False  # Text changed = working

            prev_ocr_texts[display_id] = ocr_text

        # Determine preliminary state
        if has_mtg_app:
            state = "working"  # MTG apps always count as working
        elif i == 0:
            state = "working"  # First entry is always working
        elif all_ocr_empty:
            state = "maybe_sleep"  # Mark for second pass
        elif not has_valid_ocr:
            state = "working"  # Sparse OCR failure = assume working
        elif is_idle:
            state = "idle"
        else:
            state = "working"

        raw_states.append({
            "timestamp": ts,
            "state": state,
            "app": ts_entries[0].get("app", "") if ts_entries else "",
            "duration_min": capture_interval
        })

    # Second pass: convert sustained "maybe_sleep" periods to "sleep"
    # If 3+ consecutive entries have all_ocr_empty, it's likely sleep
    min_sleep_entries = max(1, min_idle_minutes // capture_interval)
    i = 0
    while i < len(raw_states):
        if raw_states[i]["state"] == "maybe_sleep":
            # Count consecutive maybe_sleep
            j = i
            while j < len(raw_states) and raw_states[j]["state"] == "maybe_sleep":
                j += 1
            consecutive_count = j - i

            if consecutive_count >= min_sleep_entries:
                # Convert to sleep
                for k in range(i, j):
                    raw_states[k]["state"] = "sleep"
            else:
                # Too short, convert to working
                for k in range(i, j):
                    raw_states[k]["state"] = "working"
            i = j
        else:
            i += 1

    # Build periods list
    for entry in raw_states:
        periods.append(entry)

    # Apply minimum idle duration filter
    # Convert short idle periods to working
    for i, period in enumerate(periods):
        if period["state"] == "idle":
            # Count consecutive idle periods
            idle_count = 1
            j = i + 1
            while j < len(periods) and periods[j]["state"] == "idle":
                idle_count += 1
                j += 1

            # If less than min_idle_minutes, convert to working
            idle_duration = idle_count * capture_interval
            if idle_duration < min_idle_minutes:
                for k in range(i, j):
                    periods[k]["state"] = "working"

    # Merge consecutive same-state periods
    merged_periods = []
    for period in periods:
        if merged_periods and merged_periods[-1]["state"] == period["state"]:
            merged_periods[-1]["end_time"] = period["timestamp"]
            merged_periods[-1]["duration_min"] += period["duration_min"]
        else:
            merged_periods.append({
                "start_time": period["timestamp"],
                "end_time": period["timestamp"],
                "state": period["state"],
                "duration_min": period["duration_min"]
            })

    # Calculate summary stats
    stats = {
        "working_minutes": sum(p["duration_min"] for p in merged_periods if p["state"] == "working"),
        "idle_minutes": sum(p["duration_min"] for p in merged_periods if p["state"] == "idle"),
        "sleep_minutes": sum(p["duration_min"] for p in merged_periods if p["state"] == "sleep"),
    }

    return merged_periods, stats


def generate_timeline_markdown(periods: list[dict], date_str: str) -> str:
    """Generate a text-based timeline for the Markdown report."""
    if not periods:
        return ""

    lines = ["", "## Work Timeline", ""]

    # Create hourly summary (6:00 - 26:00 / next day 2:00)
    hour_states = {}
    for hour in range(6, 27):  # 6:00 to 26:00 (2:00 next day)
        hour_states[hour] = {"working": 0, "idle": 0, "sleep": 0}

    for period in periods:
        try:
            start = datetime.fromisoformat(period["start_time"])
            end = datetime.fromisoformat(period["end_time"])
            state = period["state"]

            # Distribute time across hours this period spans
            current = start
            while current <= end:
                hour = current.hour
                if hour < 6:
                    hour += 24  # Normalize late night to 24-26

                # Calculate minutes in this hour
                hour_end = current.replace(minute=59, second=59, microsecond=999999)
                if hour_end > end:
                    hour_end = end
                minutes_in_hour = max(1, int((hour_end - current).total_seconds() / 60))

                if hour in hour_states:
                    hour_states[hour][state] += minutes_in_hour

                # Move to next hour
                current = current.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        except:
            pass

    # Generate timeline bar
    lines.append("```")
    lines.append("Hour  |06|07|08|09|10|11|12|13|14|15|16|17|18|19|20|21|22|23|00|01|02|")
    lines.append("------|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|--|")

    bar = "State |"
    for hour in range(6, 27):
        display_hour = hour if hour < 24 else hour - 24
        states = hour_states.get(hour, {"working": 0, "idle": 0, "sleep": 0})

        total = states["working"] + states["idle"] + states["sleep"]
        if total == 0:
            bar += "  |"  # No data
        elif states["sleep"] > states["working"] and states["sleep"] > states["idle"]:
            bar += "zz|"  # Sleep
        elif states["idle"] > states["working"]:
            bar += "--|"  # Idle
        else:
            bar += "##|"  # Working

    lines.append(bar)
    lines.append("```")

    lines.append("")
    lines.append("Legend: `##` = Working, `--` = Idle, `zz` = Sleep, `  ` = No data")
    lines.append("")

    # Summary stats
    total_working = sum(p["duration_min"] for p in periods if p["state"] == "working")
    total_idle = sum(p["duration_min"] for p in periods if p["state"] == "idle")
    total_sleep = sum(p["duration_min"] for p in periods if p["state"] == "sleep")

    lines.append("### Time Summary")
    lines.append("")
    lines.append(f"- **Working**: {total_working // 60}h {total_working % 60}m")
    lines.append(f"- **Idle**: {total_idle // 60}h {total_idle % 60}m")
    lines.append(f"- **Sleep/Away**: {total_sleep // 60}h {total_sleep % 60}m")
    lines.append("")

    return "\n".join(lines)


def get_logical_date(dt: datetime = None) -> str:
    """Calculate logical date based on configurable day boundary."""
    if dt is None:
        dt = datetime.now()
    if dt.hour < _config.day_boundary_hour:
        dt = dt - timedelta(days=1)
    return dt.strftime("%Y%m%d")


def get_previous_logical_date() -> str:
    """Get the previous logical date (for --auto mode at 3 AM)."""
    now = datetime.now()
    # At 3 AM, we want to process yesterday's logical date
    yesterday = now - timedelta(days=1)
    return get_logical_date(yesterday)


def load_log_file(date_str: str) -> list[dict]:
    """Load log entries from JSONL file."""
    log_file = LOGS_DIR / f"log_{date_str}.jsonl"
    entries = []

    if not log_file.exists():
        return entries

    with open(log_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    return entries


def deduplicate_entries(entries: list[dict]) -> list[dict]:
    """
    Remove duplicate entries from multiple monitors.
    Keep only one entry per timestamp+app combination, preferring entries with OCR text.
    """
    if not entries:
        return entries

    # Group by timestamp (rounded to second)
    from collections import defaultdict
    by_timestamp = defaultdict(list)

    for entry in entries:
        ts = entry.get("timestamp", "")[:19]  # Truncate to second
        by_timestamp[ts].append(entry)

    deduplicated = []
    for ts in sorted(by_timestamp.keys()):
        ts_entries = by_timestamp[ts]

        # If only one entry, keep it
        if len(ts_entries) == 1:
            deduplicated.append(ts_entries[0])
            continue

        # Multiple entries at same timestamp - keep unique app+window combinations
        seen = set()
        for entry in ts_entries:
            key = (entry.get("app", ""), entry.get("window_title", ""))
            if key not in seen:
                seen.add(key)
                deduplicated.append(entry)

    return deduplicated


def group_entries(entries: list[dict]) -> list[dict]:
    """
    Group consecutive entries with same app/window.
    Returns list of activity groups with start/end times.
    """
    if not entries:
        return []

    groups = []
    current_group = None

    for entry in entries:
        key = (entry.get("app", ""), entry.get("window_title", ""))

        if current_group is None:
            current_group = {
                "app": entry.get("app", ""),
                "window_title": entry.get("window_title", ""),
                "start_time": entry.get("timestamp", ""),
                "end_time": entry.get("timestamp", ""),
                "ocr_samples": [entry.get("ocr_text", "")[:500]],
                "count": 1
            }
        elif (current_group["app"], current_group["window_title"]) == key:
            current_group["end_time"] = entry.get("timestamp", "")
            current_group["count"] += 1
            # Keep representative OCR samples (max 3)
            if len(current_group["ocr_samples"]) < 3:
                ocr = entry.get("ocr_text", "")[:500]
                if ocr and ocr not in current_group["ocr_samples"]:
                    current_group["ocr_samples"].append(ocr)
        else:
            groups.append(current_group)
            current_group = {
                "app": entry.get("app", ""),
                "window_title": entry.get("window_title", ""),
                "start_time": entry.get("timestamp", ""),
                "end_time": entry.get("timestamp", ""),
                "ocr_samples": [entry.get("ocr_text", "")[:500]],
                "count": 1
            }

    if current_group:
        groups.append(current_group)

    return groups


def calculate_time_spent(groups: list[dict]) -> dict[str, int]:
    """Calculate time spent on each app in minutes."""
    app_times = defaultdict(int)

    for group in groups:
        app = group["app"]
        # Each entry represents 1 minute
        app_times[app] += group["count"]

    return dict(app_times)


def calculate_productivity_score(entries: list[dict], groups: list[dict]) -> dict:
    """
    Calculate productivity score based on multiple metrics.
    Returns dict with score (0-100), label, and breakdown.
    """
    if not entries:
        return {
            "score": 0,
            "label": "No Data",
            "breakdown": {}
        }

    total_minutes = len(entries)
    app_times = calculate_time_spent(groups)

    # 1. Total work time score (30%)
    # Target: 8 hours = 480 minutes
    work_time_score = min(100, (total_minutes / 480) * 100)

    # 2. Focus score (25%) - percentage of time in long sessions
    long_sessions = [g for g in groups if g["count"] >= 10]
    long_session_minutes = sum(g["count"] for g in long_sessions)
    focus_score = (long_session_minutes / total_minutes * 100) if total_minutes > 0 else 0

    # 3. Dev time ratio (25%)
    dev_minutes = sum(t for app, t in app_times.items() if app in DEV_APPS)
    dev_score = (dev_minutes / total_minutes * 100) if total_minutes > 0 else 0

    # 4. Task diversity (10%) - penalize too many or too few unique apps
    unique_apps = len(app_times)
    if unique_apps < 3:
        diversity_score = unique_apps * 30
    elif unique_apps <= 10:
        diversity_score = 100
    else:
        diversity_score = max(0, 100 - (unique_apps - 10) * 5)

    # 5. Late night penalty (10%)
    late_entries = 0
    for entry in entries:
        try:
            ts = datetime.fromisoformat(entry.get("timestamp", ""))
            if ts.hour >= 23 or ts.hour < _config.day_boundary_hour:
                late_entries += 1
        except:
            pass
    late_ratio = late_entries / total_minutes if total_minutes > 0 else 0
    late_penalty_score = max(0, 100 - late_ratio * 200)

    # Weighted total
    total_score = (
        work_time_score * 0.30 +
        focus_score * 0.25 +
        dev_score * 0.25 +
        diversity_score * 0.10 +
        late_penalty_score * 0.10
    )

    # Label
    if total_score >= 90:
        label = "Excellent"
    elif total_score >= 70:
        label = "Good"
    elif total_score >= 50:
        label = "Average"
    elif total_score >= 30:
        label = "Below Average"
    else:
        label = "Poor"

    return {
        "score": round(total_score, 1),
        "label": label,
        "breakdown": {
            "work_time": {"score": round(work_time_score, 1), "weight": "30%", "value": f"{total_minutes} min"},
            "focus": {"score": round(focus_score, 1), "weight": "25%", "value": f"{long_session_minutes} min in long sessions"},
            "dev_time": {"score": round(dev_score, 1), "weight": "25%", "value": f"{dev_minutes} min"},
            "diversity": {"score": round(diversity_score, 1), "weight": "10%", "value": f"{unique_apps} apps"},
            "late_penalty": {"score": round(late_penalty_score, 1), "weight": "10%", "value": f"{late_entries} late entries"}
        }
    }


def summarize_by_time_period(groups: list[dict]) -> dict[str, list]:
    """Summarize activities by time period (morning/afternoon/evening/night)."""
    periods = {
        "morning": [],    # 6-12
        "afternoon": [],  # 12-18
        "evening": [],    # 18-23
        "night": []       # 23-6
    }

    for group in groups:
        try:
            ts = datetime.fromisoformat(group["start_time"])
            hour = ts.hour

            if 6 <= hour < 12:
                period = "morning"
            elif 12 <= hour < 18:
                period = "afternoon"
            elif 18 <= hour < 23:
                period = "evening"
            else:
                period = "night"

            summary = f"{group['app']}"
            if group["window_title"]:
                summary += f" ({group['window_title'][:50]})"
            summary += f" - {group['count']} min"

            periods[period].append(summary)
        except:
            pass

    return periods


def extract_work_context(ocr_text: str, app: str) -> str:
    """Extract meaningful work context from OCR text."""
    if not ocr_text:
        return ""

    # Clean up OCR text - remove excessive whitespace
    text = " ".join(ocr_text.split())

    # For development apps, try to extract file/project names
    dev_indicators = []

    # Look for file extensions
    import re
    file_patterns = re.findall(r'[\w\-]+\.(py|js|ts|tsx|jsx|md|json|yaml|yml|html|css|swift|go|rs|java|rb|sh)', text, re.IGNORECASE)
    if file_patterns:
        dev_indicators.extend([f for f in file_patterns[:5]])

    # Look for project/folder names
    project_patterns = re.findall(r'(?:Explorer|explorer|PROJECT|Project|src|docs|components?|pages?|api|lib)\s*[>›]\s*([\w\-]+)', text)
    if project_patterns:
        dev_indicators.extend(project_patterns[:3])

    # Look for git-related
    git_patterns = re.findall(r'(commit|branch|merge|pull|push|git\s+\w+)', text, re.IGNORECASE)
    if git_patterns:
        dev_indicators.extend(git_patterns[:2])

    context_parts = []
    if dev_indicators:
        context_parts.append(f"[作業ファイル/プロジェクト: {', '.join(set(dev_indicators))}]")

    # Add truncated OCR for context
    context_parts.append(text[:300])

    return " ".join(context_parts)


def group_by_app_with_context(groups: list[dict]) -> dict[str, list]:
    """Group activities by app with detailed context."""
    app_contexts = {}

    for group in groups:
        app = group["app"]
        if app not in app_contexts:
            app_contexts[app] = {
                "total_minutes": 0,
                "sessions": [],
                "window_titles": set(),
                "work_contexts": []
            }

        app_contexts[app]["total_minutes"] += group["count"]
        app_contexts[app]["window_titles"].add(group.get("window_title", "")[:80])

        # Extract context from OCR samples
        for ocr in group.get("ocr_samples", []):
            if ocr:
                context = extract_work_context(ocr, app)
                if context and len(app_contexts[app]["work_contexts"]) < 5:
                    app_contexts[app]["work_contexts"].append({
                        "time": group["start_time"][:16],
                        "context": context[:400]
                    })

    return app_contexts


def prepare_api_payload(date_str: str, groups: list[dict], score: dict, periods: dict, app_times: dict) -> str:
    """Prepare summarized data for Claude API."""
    lines = [
        f"# Work Log Summary for {date_str}",
        "",
        f"## Productivity Score: {score['score']}/100 ({score['label']})",
        "",
        "## Time by App (top 10):",
    ]

    sorted_apps = sorted(app_times.items(), key=lambda x: x[1], reverse=True)[:10]
    for app, minutes in sorted_apps:
        lines.append(f"- {app}: {minutes} min")

    # Detailed work context by app
    app_contexts = group_by_app_with_context(groups)
    lines.extend(["", "## Detailed Work Context by App:"])

    for app, minutes in sorted_apps[:7]:  # Top 7 apps with details
        if app in app_contexts:
            ctx = app_contexts[app]
            lines.append(f"\n### {app} ({minutes} min)")

            # Window titles give context
            titles = [t for t in ctx["window_titles"] if t][:3]
            if titles:
                lines.append(f"ウィンドウ: {', '.join(titles)}")

            # Work contexts from OCR
            if ctx["work_contexts"]:
                lines.append("作業内容（OCRより）:")
                for wc in ctx["work_contexts"][:3]:
                    lines.append(f"  - [{wc['time']}] {wc['context']}")

    lines.extend(["", "## Activities by Time Period:"])
    for period, activities in periods.items():
        if activities:
            lines.append(f"\n### {period.capitalize()}:")
            for act in activities[:8]:
                lines.append(f"- {act}")

    return "\n".join(lines)


def generate_report_with_api(payload: str, date_str: str) -> str:
    """Generate report narrative using Claude Code CLI."""
    import shutil

    # Use prompt template from config
    prompt_template = _config.report_prompt_template
    prompt = prompt_template.format(work_log=payload)

    # Find claude CLI - check PATH first, then common locations
    claude_path = shutil.which("claude")
    if not claude_path:
        # Check common installation paths
        common_paths = [
            Path.home() / ".volta" / "bin" / "claude",
            Path.home() / ".nvm" / "current" / "bin" / "claude",
            Path("/usr/local/bin/claude"),
            Path("/opt/homebrew/bin/claude"),
        ]
        for path in common_paths:
            if path.exists():
                claude_path = str(path)
                break

    if not claude_path:
        return "Error: 'claude' command not found. Please install Claude Code CLI."

    try:
        result = subprocess.run(
            [claude_path, "-p", prompt],
            capture_output=True,
            text=True,
            timeout=120
        )
        if result.returncode == 0:
            return result.stdout.strip()
        else:
            return f"Error: Claude Code returned non-zero exit code. stderr: {result.stderr}"
    except subprocess.TimeoutExpired:
        return "Error: Claude Code timed out after 120 seconds"
    except FileNotFoundError:
        return "Error: 'claude' command not found. Please install Claude Code CLI."
    except Exception as e:
        return f"Error generating report: {e}"


def get_data_time_range(entries: list[dict]) -> tuple[str, str]:
    """Get the time range of log entries."""
    if not entries:
        return "", ""

    timestamps = [e.get("timestamp", "") for e in entries if e.get("timestamp")]
    if not timestamps:
        return "", ""

    timestamps.sort()
    return timestamps[0], timestamps[-1]


def generate_markdown_report(date_str: str, entries: list[dict], groups: list[dict],
                             score: dict, periods: dict, app_times: dict,
                             ai_narrative: str, idle_periods: list[dict] = None,
                             generated_at: datetime = None) -> str:
    """Generate final Markdown report."""
    if generated_at is None:
        generated_at = datetime.now()

    # Format date for display
    try:
        display_date = datetime.strptime(date_str, "%Y%m%d").strftime("%Y年%m月%d日")
    except:
        display_date = date_str

    # Get data time range
    first_entry, last_entry = get_data_time_range(entries)

    lines = [
        f"# Daily Report - {display_date}",
        "",
        "## Report Info",
        "",
        f"- **Generated**: {generated_at.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- **Data Range**: {first_entry[:16] if first_entry else 'N/A'} ~ {last_entry[:16] if last_entry else 'N/A'}",
        "",
        "---",
        "",
        f"## Productivity Score: {score['score']}/100 - {score['label']}",
        "",
        "### Score Breakdown",
        "",
        "| Metric | Score | Weight | Value |",
        "|--------|-------|--------|-------|",
    ]

    for metric, data in score["breakdown"].items():
        metric_name = metric.replace("_", " ").title()
        lines.append(f"| {metric_name} | {data['score']} | {data['weight']} | {data['value']} |")

    lines.extend([
        "",
        "---",
        "",
        "## AI Summary",
        "",
        ai_narrative,
        "",
        "---",
        "",
        "## Time by Application",
        "",
    ])

    sorted_apps = sorted(app_times.items(), key=lambda x: x[1], reverse=True)
    for app, minutes in sorted_apps[:15]:
        hours = minutes // 60
        mins = minutes % 60
        if hours > 0:
            lines.append(f"- **{app}**: {hours}h {mins}m")
        else:
            lines.append(f"- **{app}**: {mins}m")

    # Add timeline section if idle periods are available
    if idle_periods:
        timeline_section = generate_timeline_markdown(idle_periods, date_str)
        lines.append(timeline_section)

    lines.extend(["", "## Activities by Time Period", ""])

    period_names = {
        "morning": "Morning (6:00-12:00)",
        "afternoon": "Afternoon (12:00-18:00)",
        "evening": "Evening (18:00-23:00)",
        "night": "Night (23:00-6:00)"
    }

    for period, activities in periods.items():
        if activities:
            lines.append(f"### {period_names[period]}")
            lines.append("")
            for act in activities[:10]:
                lines.append(f"- {act}")
            lines.append("")

    lines.extend([
        "---",
        ""
    ])

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Generate daily work report")
    parser.add_argument("--date", help="Date to generate report for (YYYYMMDD)")
    parser.add_argument("--auto", action="store_true",
                        help="Auto mode: process previous logical date")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show preview without API call")

    args = parser.parse_args()

    # Determine target date
    if args.date:
        target_date = args.date
    elif args.auto:
        target_date = get_previous_logical_date()
    else:
        target_date = get_logical_date()

    print(f"Generating report for: {target_date}")

    # Load entries
    raw_entries = load_log_file(target_date)
    if not raw_entries:
        print(f"No log entries found for {target_date}")
        sys.exit(1)

    # Deduplicate entries from multiple monitors
    entries = deduplicate_entries(raw_entries)
    print(f"Loaded {len(raw_entries)} entries, {len(entries)} after deduplication")

    # Process
    groups = group_entries(entries)
    print(f"Grouped into {len(groups)} activity groups")

    app_times = calculate_time_spent(groups)
    score = calculate_productivity_score(entries, groups)
    periods = summarize_by_time_period(groups)

    # Analyze idle periods (use raw_entries to include all displays)
    idle_periods, idle_stats = analyze_idle_periods(raw_entries)
    print(f"Idle analysis: Working={idle_stats['working_minutes']}min, Idle={idle_stats['idle_minutes']}min, Sleep={idle_stats['sleep_minutes']}min")

    print(f"Score: {score['score']}/100 ({score['label']})")

    # Prepare API payload
    payload = prepare_api_payload(target_date, groups, score, periods, app_times)

    if args.dry_run:
        print("\n--- DRY RUN: API Payload ---")
        print(payload)
        print(f"\nPayload size: {len(payload)} chars (~{len(payload) // 4} tokens)")
        return

    # Generate AI narrative
    print("Generating AI summary...")
    ai_narrative = generate_report_with_api(payload, target_date)

    # Generate timestamp for filename and report
    generated_at = datetime.now()
    timestamp_str = generated_at.strftime("%H%M%S")

    # Generate final report
    report = generate_markdown_report(
        target_date, entries, groups, score, periods, app_times, ai_narrative, idle_periods,
        generated_at=generated_at
    )

    # Filename format: YYYYMMDD-HHMMSS.md
    filename = f"{target_date}-{timestamp_str}.md"

    # Save report to default location
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_file = REPORTS_DIR / filename

    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"Report saved to: {report_file}")

    # Also save to configured report path if set
    report_path = get_report_save_path()
    if report_path:
        report_path.mkdir(parents=True, exist_ok=True)
        external_file = report_path / filename
        with open(external_file, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Report also saved to: {external_file}")


if __name__ == "__main__":
    main()
