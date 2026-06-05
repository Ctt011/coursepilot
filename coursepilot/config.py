"""Configuration management for coursepilot."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


DATA_DIR = Path.home() / ".coursepilot"


def get_course_dir(course: str | None = None) -> Path:
    """Return the data directory for a course. If course is None, find the default."""
    if course:
        return DATA_DIR / "courses" / course
    # Try to find the default (most recently created) course
    courses_dir = DATA_DIR / "courses"
    if not courses_dir.exists():
        return courses_dir / "default"
    dirs = sorted(courses_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
    if dirs:
        return dirs[0]
    return courses_dir / "default"


def load_config(course: str | None = None) -> dict[str, Any]:
    """Load course configuration."""
    config_path = get_course_dir(course) / "config.json"
    if not config_path.exists():
        raise click.UsageError(
            f"No course configured. Run 'coursepilot init' first."
        )
    return json.loads(config_path.read_text())


def save_config(config: dict[str, Any], course: str | None = None) -> None:
    """Save course configuration."""
    course_dir = get_course_dir(course)
    course_dir.mkdir(parents=True, exist_ok=True)
    config_path = course_dir / "config.json"
    config_path.write_text(json.dumps(config, indent=2))


def load_grades(course: str | None = None) -> dict[str, Any]:
    """Load grades data."""
    grades_path = get_course_dir(course) / "grades.json"
    if not grades_path.exists():
        return {"quizzes": {}, "assignments": {}, "project": {}}
    return json.loads(grades_path.read_text())


def save_grades(grades: dict[str, Any], course: str | None = None) -> None:
    """Save grades data."""
    course_dir = get_course_dir(course)
    course_dir.mkdir(parents=True, exist_ok=True)
    grades_path = course_dir / "grades.json"
    grades_path.write_text(json.dumps(grades, indent=2))


def load_sync_state(course: str | None = None) -> dict[str, Any]:
    """Load sync state."""
    state_path = get_course_dir(course) / "sync-state.json"
    if not state_path.exists():
        return {"last_sync": None, "known_files": []}
    return json.loads(state_path.read_text())


def save_sync_state(state: dict[str, Any], course: str | None = None) -> None:
    """Save sync state."""
    course_dir = get_course_dir(course)
    course_dir.mkdir(parents=True, exist_ok=True)
    state_path = course_dir / "sync-state.json"
    state_path.write_text(json.dumps(state, indent=2))


# Avoid circular import — import click at module level
import click
