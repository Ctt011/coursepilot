"""coursepilot sync — pull latest repo content and detect new files."""

from __future__ import annotations

import subprocess
from datetime import datetime

import click
from rich.console import Console
from rich.table import Table

from coursepilot.config import load_config, get_course_dir, load_sync_state, save_sync_state

console = Console()


def _get_repo_files(repo_dir: str) -> set[str]:
    """Get all tracked files in the repo."""
    try:
        result = subprocess.run(
            ["git", "-C", repo_dir, "ls-files"],
            capture_output=True, text=True, check=True,
        )
        return set(result.stdout.strip().splitlines())
    except subprocess.CalledProcessError:
        return set()


def _find_ysk_files(repo_dir: str) -> list[str]:
    """Find all YSK.md files in the repo."""
    from pathlib import Path

    ysk_files = []
    for f in Path(repo_dir).rglob("YSK.md"):
        ysk_files.append(str(f.relative_to(repo_dir)))
    return sorted(ysk_files)


def _copy_ysk_files(repo_dir: str, quiz_prep_dir: str, ysk_files: list[str]) -> list[str]:
    """Copy YSK files to quiz-prep/ with clear naming."""
    import re
    import shutil
    from pathlib import Path

    copied = []
    quiz_prep = Path(quiz_prep_dir)
    quiz_prep.mkdir(exist_ok=True)

    for ysk_path in ysk_files:
        # Extract lecture number and topic from path like lectures/07-git-I/YSK.md
        match = re.search(r"lectures/(\d+)-([^/]+)/YSK\.md", ysk_path)
        if not match:
            continue

        lec_num = int(match.group(1))
        topic = match.group(2).replace("_", "-").title()

        # Map lectures to quizzes: every 2 lectures = 1 quiz
        quiz_num = (lec_num + 1) // 2

        dest_name = f"Quiz{quiz_num}-YSK-Lecture{lec_num:02d}-{topic}.md"
        dest = quiz_prep / dest_name
        src = Path(repo_dir) / ysk_path

        if not dest.exists():
            shutil.copy2(src, dest)
            copied.append(dest_name)

    return copied


@click.command("sync")
@click.option("--course", default=None, help="Course name (uses default if omitted).")
def sync_cmd(course: str | None) -> None:
    """Pull latest repo content and detect new files."""
    config = load_config(course)
    course_name = config["name"]
    course_dir = get_course_dir(course_name)
    repo_dir = str(course_dir / "repo")

    console.print(f"[bold blue]Syncing[/] course [cyan]{course_name}[/]...")

    # Git pull
    try:
        result = subprocess.run(
            ["git", "-C", repo_dir, "pull"],
            capture_output=True, text=True, check=True,
        )
        if "Already up to date" in result.stdout:
            console.print("[dim]Repository already up to date.[/]")
        else:
            console.print("[green]✓[/] Pulled latest changes.")
            console.print(f"  {result.stdout.strip()}")
    except subprocess.CalledProcessError as e:
        console.print(f"[red]✗[/] Git pull failed: {e.stderr.strip()}")
        return

    # Detect new files
    state = load_sync_state(course_name)
    current_files = _get_repo_files(repo_dir)
    known_files = set(state.get("known_files", []))
    new_files = current_files - known_files

    if new_files:
        table = Table(title="New Files Detected", show_lines=False)
        table.add_column("File", style="cyan")
        table.add_column("Type", style="yellow")

        for f in sorted(new_files):
            if "YSK" in f.upper():
                ftype = "📝 Quiz Prep"
            elif "assignment" in f.lower() or "hw" in f.lower():
                ftype = "📋 Assignment"
            elif "lecture" in f.lower() or "slides" in f.lower():
                ftype = "📖 Lecture"
            else:
                ftype = "📄 Other"
            table.add_row(f, ftype)

        console.print(table)
    else:
        console.print("[dim]No new files since last sync.[/]")

    # Copy YSK files
    ysk_files = _find_ysk_files(repo_dir)
    quiz_prep_dir = str(course_dir / "quiz-prep")
    copied = _copy_ysk_files(repo_dir, quiz_prep_dir, ysk_files)

    if copied:
        console.print(f"\n[green]✓[/] Copied {len(copied)} new YSK file(s) to quiz-prep/:")
        for name in copied:
            console.print(f"  • {name}")

    # Update sync state
    state["last_sync"] = datetime.now().isoformat()
    state["known_files"] = sorted(current_files)
    save_sync_state(state, course_name)

    console.print(
        f"\n[bold green]Sync complete.[/] "
        f"{len(new_files)} new file(s), {len(copied)} YSK file(s) copied."
    )
