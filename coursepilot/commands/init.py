"""coursepilot init — set up a new course."""

from __future__ import annotations

import subprocess

import click
from rich.console import Console
from rich.panel import Panel

from coursepilot.config import get_course_dir, save_config

console = Console()


@click.command("init")
@click.option("--name", prompt="Course name (e.g., dsc190)", help="Short name for the course.")
@click.option("--repo", prompt="Course repo URL", help="Git repository URL to clone.")
@click.option(
    "--quiz-weight", type=float, default=40.0, show_default=True,
    help="Quiz weight as percentage of final grade.",
)
@click.option(
    "--assignment-weight", type=float, default=40.0, show_default=True,
    help="Assignment weight as percentage of final grade.",
)
@click.option(
    "--project-weight", type=float, default=20.0, show_default=True,
    help="Final project weight as percentage of final grade.",
)
@click.option(
    "--quiz-day", type=click.Choice(["monday", "tuesday", "wednesday", "thursday", "friday"]),
    default="friday", show_default=True, help="Day of the week quizzes are held.",
)
@click.option(
    "--hw-due-day", type=click.Choice(["monday", "tuesday", "wednesday", "thursday", "friday"]),
    default="wednesday", show_default=True, help="Day assignments are due.",
)
@click.option(
    "--num-quizzes", type=int, default=8, show_default=True, help="Total number of quizzes.",
)
@click.option(
    "--num-assignments", type=int, default=8, show_default=True, help="Total number of assignments.",
)
@click.option(
    "--quarter-start", type=str, default=None, help="Quarter start date (YYYY-MM-DD).",
)
def init_cmd(
    name: str,
    repo: str,
    quiz_weight: float,
    assignment_weight: float,
    project_weight: float,
    quiz_day: str,
    hw_due_day: str,
    num_quizzes: int,
    num_assignments: int,
    quarter_start: str | None,
) -> None:
    """Initialize a new course for tracking."""
    course_dir = get_course_dir(name)

    if course_dir.exists():
        if not click.confirm(f"Course '{name}' already exists. Overwrite config?"):
            raise SystemExit(0)

    course_dir.mkdir(parents=True, exist_ok=True)

    # Clone the repo
    repo_dir = course_dir / "repo"
    if not repo_dir.exists():
        console.print(f"[bold blue]Cloning[/] {repo}...")
        try:
            subprocess.run(
                ["git", "clone", repo, str(repo_dir)],
                check=True,
                capture_output=True,
                text=True,
            )
            console.print("[green]✓[/] Repository cloned.")
        except subprocess.CalledProcessError as e:
            console.print(f"[red]✗[/] Failed to clone: {e.stderr.strip()}")
            console.print("  You can clone manually later into:", repo_dir)
    else:
        console.print("[dim]Repository already cloned.[/]")

    # Create quiz-prep directory
    (course_dir / "quiz-prep").mkdir(exist_ok=True)

    # Save config
    config = {
        "name": name,
        "repo_url": repo,
        "weights": {
            "quizzes": quiz_weight,
            "assignments": assignment_weight,
            "project": project_weight,
        },
        "quiz_day": quiz_day,
        "hw_due_day": hw_due_day,
        "num_quizzes": num_quizzes,
        "num_assignments": num_assignments,
        "quarter_start": quarter_start,
    }
    save_config(config, name)

    console.print(
        Panel(
            f"[bold green]Course '{name}' initialized![/]\n\n"
            f"  Data directory: [cyan]{course_dir}[/]\n"
            f"  Repo: [cyan]{repo}[/]\n"
            f"  Weights: Quiz {quiz_weight}% | HW {assignment_weight}% | Project {project_weight}%\n"
            f"  Quizzes: {num_quizzes} on {quiz_day.title()}s | HW due: {hw_due_day.title()}s\n\n"
            f"Next steps:\n"
            f"  • [bold]coursepilot sync[/] — pull latest repo content\n"
            f"  • [bold]coursepilot grade add[/] — log your first score\n"
            f"  • [bold]coursepilot status[/] — see upcoming deadlines",
            title="coursepilot",
            border_style="blue",
        )
    )
