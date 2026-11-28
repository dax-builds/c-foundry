# C Foundry v2 — Actual Vim, GCC and verified C progress

An offline-first, dependency-light Ubuntu learning workstation with an original public course (144 planned learning sessions, 24 weeks). The app
has **24 automatically graded weekly coding missions**. It also retains the
original static-library capstone and all 144 daily learning outlines.

This version intentionally replaces the old self-reported progress screen.
Only compiler results, automated tests and source-file activity are credited
as evidence. It does not pretend that watching lessons or clicking a checkbox
means you have mastered C.

## Start here

- [App guide (PDF)](output/pdf/c-foundry-app-guide.pdf) explains the workspace, your first Vim session, grading, and backups.
- [Learning roadmap (PDF)](output/pdf/c-foundry-learning-roadmap.pdf) pairs each of the 24 weeks with a practice goal and a skill to develop.

K&R and other optional reading are listed in [References](REFERENCES.md).

## Everyday commands

Run these from this directory after installing the dependencies below.

| Command | Purpose |
| --- | --- |
| `./start.sh` | Open the local app. Click **Exit C Foundry** in the top bar to stop it, or press Ctrl+C in the launch terminal. |
| `./start.sh --doctor` | Check localhost and isolated GCC before troubleshooting. This check leaves the workspace untouched. |
| `make test` | Run the evaluator and backup/restore tests in temporary workspaces. |

Keep learner work in the selected workspace. The preview package defaults to `~/C-Foundry-Learning`. Existing repository workspaces still open in place. Save Vim buffers before using
**Settings → Download ZIP backup**. Keep the ZIP outside the project directory
so you can recover it if the project directory is lost. Use the
[restore instructions](#restore-a-backup) if needed.

## Launch on Ubuntu

Follow [START HERE](START-HERE.md) for the beginner walkthrough. After you
extract the ZIP and open a terminal in the extracted `C-Foundry` folder,
the launch command is:

```bash
bash start.sh
```

Keep the terminal open. Wait for **C Foundry is ready**, then copy the
entire private link from Terminal into your browser. Use the new link after
a restart and keep it private. C Foundry listens on your own computer.
Use **Exit C Foundry** or Ctrl+C to stop.

The first launch tells you if required Ubuntu packages are missing and prints
the commands to install them. Once installed, C Foundry runs offline.
The [Ubuntu beta checklist](docs/UBUNTU-BETA.md) has extra verification steps
for maintainers and pilot testers.

Optional Ubuntu launcher: `./install-desktop-shortcut.sh`.

## Real Vim workflow

1. Open **Vim & GCC lab** in the website and choose a week.
2. Click **Open actual Vim**. The app launches the installed Vim in an Ubuntu
   terminal, editing the mission source in the selected workspace. The preview layout uses `src/week_XX/solution.c`.
3. Press `i` to insert text, `Esc`, then type `:w` and press Enter to save.
4. A local file watcher detects the save and automatically builds and tests
   the new code. Results appear in the website within a few seconds.
5. Fix the errors in Vim. Repeat until the strict build, formatting baseline,
   and all independent tests pass.
6. Use `:q` to exit Vim. Saving the same unchanged code again does not create
   a fresh verified coding day.

If graphical terminal launching is unavailable, the app displays the exact
`vim -u ...` command to paste into your Ubuntu terminal. **The web interface
never acts as a substitute code editor.**

## GCC / style enforcement

Compilation uses a reproducible fixed command with:

```text
-std=c17 -Wall -Wextra -Werror -Wpedantic -Wshadow
-Wformat=2 -Wstrict-prototypes -Wmissing-prototypes
-Wvla -Wundef -Wpointer-arith -Wwrite-strings -fno-common
-g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -no-pie
```

Weeks 12–24 additionally use `-Wconversion -Wsign-conversion`.
The correct spellings are **`-Wall`** and **`-Wextra`**, not lowercase variants.

Vim uses tabs at 8-column stops and highlights the 80-column boundary.
The built-in grader checks selected C Foundry coding conventions. The style policy lists the required review checks and how they
differ from the automated gates. See [STYLE_POLICY.md](STYLE_POLICY.md).

## What is tracked automatically?

- Save-triggered builds, strict warnings, style checks, ASan/UBSan runs
- Unit-test pass/fail evidence and latest diagnostics
- Unique source hashes, attempt timestamps and pass history
- Per-week automated milestone passes (24 total)
- Active coding days backed by **new code** that compiles and passes the
  available style checks; repeated identical code doesn't count as new work
- Consecutive calendar-day streaks based on that evidence
- Static-library build and 15 integration assertions for the final project

Policy-versioned records keep earlier results in history. Current completion requires a pass with the current evaluator.

Local evidence lives in `.cform/evidence.sqlite3` inside the selected workspace. The dashboard
reads that database; refreshing or changing browser profiles does not erase
records. Click **Settings → Download ZIP backup** to export the evidence plus
all source files. Do not replace source files while Vim is open in multiple
windows; standard Vim swap-file warnings may appear.

Streaks show unique *compiling* source revisions, not hours truly focused or
psychological mastery. Weekly mission passes are earned only when all
specified tests pass. Tests are finite, so they cannot mathematically prove
correctness for every possible input.

## Final capstone

Open **Capstone → Edit list.c in Vim**. Your files are stored in
`capstone/` inside the selected workspace, including the public `include/list.h` and the supplied
starter project. The app compiles `src/list.c`, archives it into a real
`liblist.a` using `ar`, links a separate integration tester, and executes 15
checks. The capstone project's Doxygen and additional tests remain separate
engineering tasks; the app does **not** falsely claim those are completed.

## Safety and privacy

- Server binds strictly to `127.0.0.1`, checks request tokens and allowed
  origins, and only exposes a fixed set of assessment and editor operations.
- The checker does not execute arbitrary shell commands submitted from a
  webpage; it uses fixed `gcc`, `ar`, and Vim command argument arrays.
- Grading uses Bubblewrap to keep the compiler and learner executable away
  from the home directory, learning workspace, and network. Each command
  runs in a systemd user service with a 768 MiB memory cap, zero swap, a
  32-task cap, and a service-side deadline. The service checks that the
  limits are installed before starting the isolated command.
- Grading requires a logged-in Ubuntu user session with systemd, cgroup v2,
  and Bubblewrap working. Use `bash start.sh --doctor` to test them.
  Grading fails closed when isolation or required cgroup limits are
  unavailable. The intended use is trusted coursework on a single-user
  desktop. Keep downloaded backups private and restore your own exports.
- The harness checks exact assertion totals and a per-build marker. Learner
  functions still share an address space with the harness. Its result is
  evidence for ordinary coursework and cannot attest adversarial integrity.
- No user source code leaves the laptop. Optional links to official
  documentation require internet when opened.
- **The GUI requires the local Python server to be running.** Offline means
  "no internet needed", not "the browser alone can run GCC".

## Common troubleshooting

- **Browser access:** copy the full private link from the running launch terminal.
  Each restart creates a new link. Keep it out of support reports.
- **Port in use:** close the existing C Foundry process, or run
  `./start.sh --port 8766` and browse to the corresponding URL.
- **Vim not opening:** install `xterm` or use the terminal command shown in
  the app. For Ubuntu desktop, ensure a valid graphical session is available.
- **GCC missing:** run `sudo apt install build-essential` when you have
  access to repositories.
- **Stale old app:** hard-refresh the browser tab (Ctrl+Shift+R) to replace
  an old service-worker cache.
- **Tests fail after recompilation:** inspect the captured diagnostics and
  sanitizer errors; these are ordinary learning feedback.

## Official references

- GCC warnings: https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html
- Clang Format options: https://clang.llvm.org/docs/ClangFormatStyleOptions.html
- GNU Make: https://www.gnu.org/software/make/manual/
- Vim help: https://www.vim.org/docs.php
- Sanitizers: https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html
- Linux coding style: https://www.kernel.org/doc/html/latest/process/coding-style.html

## Evaluator tests

Run `python3 -m unittest discover -s tests -v` from this directory.

### Restore a backup

Close Vim before exporting to capture saved files. ZIP export includes regular
workspace files, including files larger than the grader's source size limit,
and SQLite evidence. Archives have a 128 MiB uncompressed limit.

Restore into a new directory. The target's parent must already exist.
Existing workspaces are preserved.

```bash
python3 backend/server.py --restore /path/to/backup.zip --workspace /path/to/restored-workspace
./start.sh --workspace /path/to/restored-workspace --no-browser
```

The restore command accepts existing v2 ZIPs. Files omitted by older exports
cannot be recovered from those archives.

## A separate learning folder

Copy [setup-learning.sh](setup-learning.sh) into a new folder, then run it
there. The script prepares directories and starter notes without installing
software or overwriting practice files. The app stays in its original folder.

```bash
app="$PWD"
mkdir -p "$HOME/learning"
cp setup-learning.sh "$HOME/learning/"
cd "$HOME/learning"
bash setup-learning.sh
"$app/start.sh" --workspace "$PWD"
```

Use the actual path to your app if you moved it. Open a weekly mission to
create its `src/week_XX/solution.c`, `include/week_XX/challenge.h` and note
templates in `grind/` and `debug/`. When a mission compiles and passes the
mechanical style checks, `bin/week_XX/assess` keeps the latest such build.
That file may still have failing functional tests. Use the app to run the
assessment in its sandbox. Its temporary test files are rebuilt every run.

The capstone remains a self-contained project under `capstone/`, with its
own source, headers, tests, and Makefile. SQLite evidence is stored under
`.cform/`. The original workspace layout also works with existing files.
