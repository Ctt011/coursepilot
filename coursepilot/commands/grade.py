"""coursepilot grade — log and view grades."""

from __future__ import annotations

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from coursepilot.config import load_config, load_grades, save_grades

console = Console()


@click.group("grade")
def grade_cmd() -> None:
    """Log scores and view your grade breakdown."""
    pass


@grade_cmd.command("add")
@click.argument("category", type=click.Choice(["quiz", "assignment", "project"]))
@click.argument("number", type=int)
@click.option("--score", type=float, required=True, help="Points earned.")
@click.option("--out-of", type=float, default=10.0, show_default=True, help="Maximum points.")
@click.option("--redemption", is_flag=True, help="Mark as a redemption attempt (keeps best score).")
@click.option("--course", default=None, help="Course name.")
def add_cmd(
    category: str, number: int, score: float, out_of: float,
    redemption: bool, course: str | None,
) -> None:
    """Log a grade. Example: coursepilot grade add quiz 3 --score 9"""
    config = load_config(course)
    grades = load_grades(config["name"])
    key = f"{number}"

    if category == "quiz":
        quizzes = grades.setdefault("quizzes", {})
        entry = quizzes.setdefault(key, {"max": out_of})

        if redemption:
            entry["redemption"] = score
            # Best score is the max of original and redemption
            orig = entry.get("original", 0)
            best = max(orig, score)
            console.print(
                f"[green]✓[/] Quiz {number} redemption: [bold]{score}/{out_of}[/] "
                f"(original: {orig}/{out_of}, keeping [bold]{best}[/])"
            )
        else:
            entry["original"] = score
            # Check if there's already a redemption
            redemp = entry.get("redemption")
            if redemp is not None:
                best = max(score, redemp)
                console.print(
                    f"[green]✓[/] Quiz {number} original: [bold]{score}/{out_of}[/] "
                    f"(redemption: {redemp}/{out_of}, keeping [bold]{best}[/])"
                )
            else:
                console.print(f"[green]✓[/] Quiz {number}: [bold]{score}/{out_of}[/]")

        entry["max"] = out_of

    elif category == "assignment":
        assignments = grades.setdefault("assignments", {})
        assignments[key] = {"score": score, "max": out_of}
        console.print(f"[green]✓[/] Assignment {number}: [bold]{score}/{out_of}[/]")

    elif category == "project":
        grades["project"] = {"score": score, "max": out_of}
        console.print(f"[green]✓[/] Final project: [bold]{score}/{out_of}[/]")

    save_grades(grades, config["name"])


@grade_cmd.command("show")
@click.option("--course", default=None, help="Course name.")
def show_cmd(course: str | None) -> None:
    """Display current grades and weighted average."""
    config = load_config(course)
    grades = load_grades(config["name"])
    weights = config["weights"]

    # --- Quizzes ---
    quiz_table = Table(title="Quizzes", show_lines=False)
    quiz_table.add_column("#", style="bold", width=4)
    quiz_table.add_column("Original", justify="center")
    quiz_table.add_column("Redemption", justify="center")
    quiz_table.add_column("Best", justify="center", style="bold green")
    quiz_table.add_column("Max", justify="center", style="dim")

    quiz_scores: list[float] = []
    quiz_maxes: list[float] = []
    quizzes = grades.get("quizzes", {})

    for i in range(1, config.get("num_quizzes", 8) + 1):
        entry = quizzes.get(str(i), {})
        orig = entry.get("original")
        redemp = entry.get("redemption")
        mx = entry.get("max", 10)

        orig_str = str(orig) if orig is not None else "—"
        redemp_str = str(redemp) if redemp is not None else "—"

        scores = [s for s in [orig, redemp] if s is not None]
        if scores:
            best = max(scores)
            best_str = str(best)
            quiz_scores.append(best)
            quiz_maxes.append(mx)
        else:
            best_str = "—"

        quiz_table.add_row(str(i), orig_str, redemp_str, best_str, str(mx))

    console.print(quiz_table)

    # --- Assignments ---
    hw_table = Table(title="Assignments", show_lines=False)
    hw_table.add_column("#", style="bold", width=4)
    hw_table.add_column("Score", justify="center")
    hw_table.add_column("Max", justify="center", style="dim")
    hw_table.add_column("Pct", justify="center", style="bold green")

    hw_scores: list[float] = []
    hw_maxes: list[float] = []
    assignments = grades.get("assignments", {})

    for i in range(1, config.get("num_assignments", 8) + 1):
        entry = assignments.get(str(i), {})
        score = entry.get("score")
        mx = entry.get("max")

        if score is not None and mx:
            pct = score / mx * 100
            hw_table.add_row(str(i), str(score), str(mx), f"{pct:.0f}%")
            hw_scores.append(score)
            hw_maxes.append(mx)
        else:
            hw_table.add_row(str(i), "—", "—", "—")

    console.print(hw_table)

    # --- Project ---
    project = grades.get("project", {})
    proj_score = project.get("score")
    proj_max = project.get("max")

    # --- Summary ---
    console.print()
    summary_parts: list[str] = []

    if quiz_scores:
        quiz_pct = sum(quiz_scores) / sum(quiz_maxes) * 100
        quiz_contrib = quiz_pct * weights["quizzes"] / 100
        summary_parts.append(
            f"  Quizzes:     [bold]{quiz_pct:.1f}%[/] × {weights['quizzes']}% = "
            f"[bold]{quiz_contrib:.1f}[/] pts"
        )
    else:
        quiz_contrib = 0
        summary_parts.append(f"  Quizzes:     [dim]no scores yet[/]")

    if hw_scores:
        hw_pct = sum(hw_scores) / sum(hw_maxes) * 100
        hw_contrib = hw_pct * weights["assignments"] / 100
        summary_parts.append(
            f"  Assignments: [bold]{hw_pct:.1f}%[/] × {weights['assignments']}% = "
            f"[bold]{hw_contrib:.1f}[/] pts"
        )
    else:
        hw_contrib = 0
        summary_parts.append(f"  Assignments: [dim]no scores yet[/]")

    if proj_score is not None and proj_max:
        proj_pct = proj_score / proj_max * 100
        proj_contrib = proj_pct * weights["project"] / 100
        summary_parts.append(
            f"  Project:     [bold]{proj_pct:.1f}%[/] × {weights['project']}% = "
            f"[bold]{proj_contrib:.1f}[/] pts"
        )
    else:
        proj_contrib = 0
        summary_parts.append(f"  Project:     [dim]not graded yet[/]")

    total = quiz_contrib + hw_contrib + proj_contrib
    max_possible = (
        (weights["quizzes"] if quiz_scores else 0)
        + (weights["assignments"] if hw_scores else 0)
        + (weights["project"] if proj_score is not None else 0)
    )

    summary_parts.append(f"\n  [bold]Weighted total: {total:.1f}[/] / {max_possible:.0f} earned so far")
    if max_possible > 0:
        current_pct = total / max_possible * 100
        summary_parts.append(f"  [bold]Current average: {current_pct:.1f}%[/]")

    console.print(Panel("\n".join(summary_parts), title="Grade Summary", border_style="blue"))
