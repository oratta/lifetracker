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
from pathlib import Path

# Configuration - use script directory as base
SCRIPT_DIR = Path(__file__).parent.resolve()
CONFIG_FILE = SCRIPT_DIR / "config.env"
LOGS_DIR = SCRIPT_DIR / "logs"
REPORTS_DIR = SCRIPT_DIR / "reports"
DAY_BOUNDARY_HOUR = 3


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


def get_obsidian_report_path() -> Path | None:
    """Get Obsidian report directory path from config."""
    config = load_config()
    vault_path = config.get("OBSIDIAN_VAULT_PATH")
    report_dir = config.get("OBSIDIAN_REPORT_DIR", "worklog-reports")

    if vault_path:
        return Path(vault_path) / report_dir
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


def get_logical_date(dt: datetime = None) -> str:
    """Calculate logical date based on 3 AM boundary."""
    if dt is None:
        dt = datetime.now()
    if dt.hour < DAY_BOUNDARY_HOUR:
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
            if ts.hour >= 23 or ts.hour < DAY_BOUNDARY_HOUR:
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

    lines.extend(["", "## Activities by Time Period:"])
    for period, activities in periods.items():
        if activities:
            lines.append(f"\n### {period.capitalize()}:")
            for act in activities[:10]:  # Limit per period
                lines.append(f"- {act}")

    lines.extend(["", "## Activity Groups (sample):"])
    for group in groups[:20]:  # Limit groups
        sample_text = group["ocr_samples"][0][:200] if group["ocr_samples"] else ""
        lines.append(f"- {group['start_time'][:16]} {group['app']}: {sample_text}...")

    return "\n".join(lines)


def generate_report_with_api(payload: str, date_str: str) -> str:
    """Generate report narrative using Claude Code CLI."""
    prompt = f"""Based on this work log summary, write a brief daily report in Japanese.
Include:
1. Overall summary of the day (2-3 sentences)
2. Key activities and accomplishments
3. Suggestions for improvement (if any)

Keep it concise and actionable. Output ONLY the report text, no explanations.

{payload}"""

    # Use absolute path for launchd compatibility
    claude_path = "/Users/oratta/.volta/tools/image/node/22.7.0/bin/claude"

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


def generate_markdown_report(date_str: str, entries: list[dict], groups: list[dict],
                             score: dict, periods: dict, app_times: dict,
                             ai_narrative: str) -> str:
    """Generate final Markdown report."""
    # Format date for display
    try:
        display_date = datetime.strptime(date_str, "%Y%m%d").strftime("%Y年%m月%d日")
    except:
        display_date = date_str

    lines = [
        f"# Daily Report - {display_date}",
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
        "",
        f"*Generated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*"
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
    entries = load_log_file(target_date)
    if not entries:
        print(f"No log entries found for {target_date}")
        sys.exit(1)

    print(f"Loaded {len(entries)} entries")

    # Process
    groups = group_entries(entries)
    print(f"Grouped into {len(groups)} activity groups")

    app_times = calculate_time_spent(groups)
    score = calculate_productivity_score(entries, groups)
    periods = summarize_by_time_period(groups)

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

    # Generate final report
    report = generate_markdown_report(
        target_date, entries, groups, score, periods, app_times, ai_narrative
    )

    # Save report to default location
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    report_file = REPORTS_DIR / f"{target_date}.md"

    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report)

    print(f"Report saved to: {report_file}")

    # Also save to Obsidian if configured
    obsidian_path = get_obsidian_report_path()
    if obsidian_path:
        obsidian_path.mkdir(parents=True, exist_ok=True)
        obsidian_file = obsidian_path / f"{target_date}.md"
        with open(obsidian_file, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Report also saved to Obsidian: {obsidian_file}")


if __name__ == "__main__":
    main()
