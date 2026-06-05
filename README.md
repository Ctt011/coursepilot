# coursepilot

A command-line tool that automates course management for students. Track grades with quiz redemption logic, sync your course repo, organize study materials by quiz, and stay on top of deadlines — all from the terminal.

## Usage

### Set up a course

```bash
coursepilot init --name dsc190 --repo https://github.com/dsc-courses/dsc190-tools-2026-sp.git
```

This clones the course repo, creates a config with grading weights, and sets up your data directory at `~/.coursepilot/courses/dsc190/`.

### Sync the latest content

```bash
coursepilot sync
```

Pulls the latest changes from the course repo, detects new files (lectures, assignments, YSK quiz-prep files), and copies YSK files into a `quiz-prep/` folder with clear naming.

### Log grades

```bash
# Log a quiz score
coursepilot grade add quiz 3 --score 9

# Log a redemption attempt (keeps the best score)
coursepilot grade add quiz 3 --score 10 --redemption

# Log an assignment score
coursepilot grade add assignment 5 --score 18 --out-of 18
```

### View your grades

```bash
coursepilot grade show
```

Displays a breakdown of all quiz scores (original vs. redemption, keeping the best), assignment scores, and a weighted grade summary based on your course's grading policy.

### Check deadlines and reminders

```bash
coursepilot status
```

Shows upcoming quizzes and assignment due dates, tells you which YSK files to study for the next quiz, and gives a snapshot of your current grade.

### Browse study materials

```bash
# List all lectures and their available materials
coursepilot notes list

# View the YSK study content for a specific quiz
coursepilot notes quiz 5
```
