"""Main CLI entry point for coursepilot."""

import click

from coursepilot.commands.init import init_cmd
from coursepilot.commands.sync import sync_cmd
from coursepilot.commands.grade import grade_cmd
from coursepilot.commands.status import status_cmd
from coursepilot.commands.notes import notes_cmd


@click.group()
@click.version_option(package_name="coursepilot")
def main():
    """coursepilot — automate your course management from the terminal.

    Track grades, sync repos, manage study notes, and never miss a deadline.
    """
    pass


main.add_command(init_cmd, "init")
main.add_command(sync_cmd, "sync")
main.add_command(grade_cmd, "grade")
main.add_command(status_cmd, "status")
main.add_command(notes_cmd, "notes")
