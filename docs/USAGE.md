# Using and maintaining C Foundry

## Daily use

Save with `:w` in Vim to trigger grading. Read the first relevant diagnostic
before changing your program. If Vim does not open, use the terminal command
shown on the page. Use **Exit C Foundry** or Ctrl+C in the launch terminal to
stop the app.

If grading tools are unavailable, run `bash start.sh --doctor` from the app
folder. If the port is busy, run `bash start.sh --port 8766`. Use the private
link printed by the latest launch and keep it out of support reports.

C Foundry checks [formatting conventions](STYLE_POLICY.md) and builds
submissions with strict C17 warnings. The grader runs compiler and test
commands under Bubblewrap and systemd user resource limits. It requires a
logged-in Ubuntu session with working cgroup v2 controllers. The beta is
intended for trusted coursework on a single-user desktop.

## Back up and restore

Save your files in Vim before exporting under **Settings → Download ZIP
backup**. The ZIP includes your learning files and local SQLite evidence.
Keep it private. To restore your own backup, choose a new directory whose
parent already exists:

```bash
python3 backend/server.py --restore /path/to/backup.zip --workspace /path/to/restored-workspace
bash start.sh --workspace /path/to/restored-workspace
```

For a walkthrough of the workspace folders and starter files, see the
[app guide (PDF)](guides/c-foundry-app-guide.pdf).

## Work on the project

- `web/` contains the browser interface and offline assets.
- `tools/` contains the optional desktop shortcut installer.
- `backend/` contains the local server, runner, and grading missions.
- `course-source/` contains the editable curriculum. After changing
  `course.txt`, run `python3 course-source/build_course.py .` from the repository
  root to regenerate the browser data in `web/`.
- `project-starters/` contains the linked-list capstone scaffold.
- `tests/` covers grading, backups, and local launch behavior. Run `make test`
  for the suite and `make release-check` on Ubuntu to require production grading.
  See the [release checklist](UBUNTU-BETA.md) for the laptop verification steps.
