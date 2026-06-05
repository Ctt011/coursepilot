"""coursepilot status — show upcoming deadlines and action items."""

from __future__ import annotations

from datetime import date, datetime, timedelta

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from coursepilot.config import load_config, load_grades, load_sync_state, get_course_dir

console = Console()


def _next_weekday(d: date, weekday: int) -> date:
    """Find the next occurrence of a weekday (0=Mon, 6=Sun) on or after date d."""
    days_ahead = weekday - d.weekday()
    if days_ahead < 0:
        days_ahead += 7
    return d + timedelta(days=days_ahead)


WEEKDAY_MAP = {
    "monday": 0, "tuesday": 1, "wednesday": 2,
    "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6,
}


@click.command("status")
@click.option("--course", default=None, help="Course name.")
def status_cmd(course: str | None) -> None:
    """Show upcoming deadlines, quiz prep reminders, and action items."""
    config = load_config(course)
    grades = load_grades(config["name"])
    sync_state = load_sync_state(config["name"])
    course_dir = get_course_dir(config["name"])
    today = date.today()

    console.print(
        f"\n[bold blue]Course:[/] {config['name']}  |  "
        f"[bold blue]Today:[/] {today.strftime('%A, %B %d, %Y')}\n"
    )

    # --- Upcoming deadlines ---
    deadlines: list[tuple[date, str, str]] = []

    quiz_day = WEEKDAY_MAP.get(config.get("quiz_day", "friday"), 4)
    hw_day = WEEKDAY_MAP.get(config.get("hw_due_day", "wednesday"), 2)

    # Next quiz
    next_quiz_date = _next_weekday(today, quiz_day)
    quizzes_logged = len(grades.get("quizzes", {}))
    next_quiz_num = quizzes_logged + 1
    if next_quiz_num <= config.get("num_quizzes", 8):
        deadlines.append((next_quiz_date, f"Quiz {next_quiz_num}", "quiz"))

    # Next HW
    next_hw_date = _next_weekday(today, hw_day)
    hw_logged = len(grades.get("assignments", {}))
    next_hw_num = hw_logged + 1
    if next_hw_num <= config.get("num_assignments", 8):
        deadlines.append((next_hw_date, f"Assignment {next_hw_num}", "assignment"))

    # Quarter end / final project (if configured)
    if config.get("quarter_start"):
        try:
            q_start = datetime.strptime(config["quarter_start"], "%Y-%m-%d").date()
            finals_start = q_start + timedelta(weeks=10)
            final_due = finals_start + timedelta(days=2)  # Wednesday of finals week
            if final_due >= today:
                deadlines.append((final_due, "Final Project", "project"))
        except ValueError:
            pass

    deadlines.sort(key=lambda x: x[0])

    if deadlines:
        table = Table(title="Upcoming Deadlines", show_lines=False)
        table.add_column("Date", style="bold")
        table.add_column("Item", style="cyan")
        table.add_column("Days Away", justify="center")

        for d, item, _ in deadlines[:5]:
            days = (d - today).days
            if days == 0:
                days_str = "[bold red]TODAY[/]"
            elif days == 1:
                days_str = "[bold yellow]Tomorrow[/]"
            elif days < 0:
                days_str = f"[red]{abs(days)}d overdue[/]"
            else:
                days_str = f"{days}d"
            table.add_row(d.strftime("%a %b %d"), item, days_str)

        console.print(table)
    else:
        console.print("[green]No upcoming deadlines.[/]")

    # --- Quiz prep reminders ---
    quiz_prep_dir = course_dir / "quiz-prep"
    if quiz_prep_dir.exists():
        ysk_files = sorted(quiz_prep_dir.glob("*.md"))
        if ysk_files and next_quiz_num <= config.get("num_quizzes", 8):
            # Find YSK files for the next quiz
            import re
            relevant = [
                f.name for f in ysk_files
                if re.match(rf"Quiz{next_quiz_num}-", f.name)
            ]
            if relevant:
                console.print(f"\n[bold yellow]📝 Quiz {next_quiz_num} prep — study these:[/]")
                for f in relevant:
                    console.print(f"  • {f}")

    # --- Grade snapshot ---
    quiz_data = grades.get("quizzes", {})
    hw_data = grades.get("assignments", {})

    quiz_best: list[float] = []
    for entry in quiz_data.values():
        scores = [s for s in [entry.get("original"), entry.get("redemption")] if s is not None]
        if scores:
            quiz_best.append(max(scores) / entry.get("max", 10) * 100)

    hw_pcts: list[float] = []
    for entry in hw_data.values():
        if entry.get("score") is not None and entry.get("max"):
            hw_pcts.append(entry["score"] / entry["max"] * 100)

    snapshot_parts: list[str] = []
    if quiz_best:
        snapshot_parts.append(f"  Quizzes: {sum(quiz_best)/len(quiz_best):.1f}% avg ({len(quiz_best)} logged)")
    if hw_pcts:
        snapshot_parts.append(f"  Assignments: {sum(hw_pcts)/len(hw_pcts):.1f}% avg ({len(hw_pcts)} logged)")

    if snapshot_parts:
        console.print(Panel("\n".join(snapshot_parts), title="Grade Snapshot", border_style="dim"))

    # --- Last sync ---
    last_sync = sync_state.get("last_sync")
    if last_sync:
        console.print(f"\n[dim]Last sync: {last_sync[:19]}[/]")
    else:
        console.print("\n[yellow]⚠ Never synced. Run [bold]coursepilot sync[/] to pull repo content.[/]")
