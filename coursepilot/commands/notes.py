"""coursepilot notes — manage and browse study materials."""

from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from coursepilot.config import load_config, get_course_dir

console = Console()


@click.group("notes")
def notes_cmd() -> None:
    """Browse and organize study materials."""
    pass


@notes_cmd.command("list")
@click.option("--course", default=None, help="Course name.")
def list_cmd(course: str | None) -> None:
    """List all study materials organized by type."""
    config = load_config(course)
    course_dir = get_course_dir(config["name"])
    repo_dir = course_dir / "repo"

    table = Table(title=f"Study Materials — {config['name']}", show_lines=False)
    table.add_column("#", style="bold", width=4)
    table.add_column("Lecture", style="cyan")
    table.add_column("YSK", justify="center")
    table.add_column("Slides", justify="center")

    # Scan repo for lectures
    lectures_dir = repo_dir / "lectures"
    if not lectures_dir.exists():
        console.print("[yellow]No lectures directory found in repo.[/]")
        console.print(f"  Expected: {lectures_dir}")
        console.print("  Run [bold]coursepilot sync[/] first.")
        return

    import re

    lecture_dirs = sorted(
        [d for d in lectures_dir.iterdir() if d.is_dir() and re.match(r"\d+", d.name)],
        key=lambda d: int(re.match(r"(\d+)", d.name).group(1)),  # type: ignore
    )

    for ldir in lecture_dirs:
        match = re.match(r"(\d+)-(.*)", ldir.name)
        if not match:
            continue

        num = int(match.group(1))
        topic = match.group(2).replace("_", " ").replace("-", " ").title()
        has_ysk = "✅" if (ldir / "YSK.md").exists() else "—"
        has_slides = "✅" if (ldir / "slides.md").exists() or list(ldir.glob("*.pdf")) else "—"

        table.add_row(str(num), topic, has_ysk, has_slides)

    console.print(table)

    # Show quiz-prep files
    quiz_prep = course_dir / "quiz-prep"
    if quiz_prep.exists():
        ysk_files = sorted(quiz_prep.glob("*.md"))
        if ysk_files:
            console.print(f"\n[bold]Quiz Prep Files[/] ({len(ysk_files)} total):")
            for f in ysk_files:
                console.print(f"  📝 {f.name}")


@notes_cmd.command("quiz")
@click.argument("number", type=int)
@click.option("--course", default=None, help="Course name.")
def quiz_cmd(number: int, course: str | None) -> None:
    """Show YSK study materials for a specific quiz."""
    config = load_config(course)
    course_dir = get_course_dir(config["name"])
    quiz_prep = course_dir / "quiz-prep"

    if not quiz_prep.exists():
        console.print("[yellow]No quiz-prep files found.[/]")
        console.print("  Run [bold]coursepilot sync[/] to copy YSK files from the repo.")
        return

    import re

    files = sorted([
        f for f in quiz_prep.glob("*.md")
        if re.match(rf"Quiz{number}-", f.name)
    ])

    if not files:
        console.print(f"[yellow]No YSK files found for Quiz {number}.[/]")
        return

    console.print(f"\n[bold blue]Quiz {number} — Study Materials[/]\n")

    for f in files:
        console.print(f"[bold cyan]━━━ {f.name} ━━━[/]\n")
        content = f.read_text()
        # Print with some basic formatting
        for line in content.splitlines():
            if line.startswith("# "):
                console.print(f"[bold]{line}[/]")
            elif line.startswith("## "):
                console.print(f"[bold blue]{line}[/]")
            elif line.startswith("- "):
                console.print(f"  {line}")
            else:
                console.print(line)
        console.print()
