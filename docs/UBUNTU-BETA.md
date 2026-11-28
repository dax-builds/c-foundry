# C Foundry Ubuntu preview

This public-edition candidate is for Ubuntu testing. The first candidate targets Ubuntu 24.04 LTS on x86-64. Support is provisional
until a clean laptop passes this checklist. Internet is needed to download the
package and install prerequisites. Lessons and grading run offline after setup.

## Maintainer acceptance check

Learners can follow [START HERE](../START-HERE.md) to start the app.
The checks below qualify the release on a specific laptop. On a clean Ubuntu login, copy the preview ZIP and its matching .sha256 file
into Downloads. Then run:

```bash
(
  set -e
  cd "$HOME/Downloads"
  # Substitute the actual ZIP filename here, leaving out the .sha256 suffix.
  archive=c-foundry-public-candidate-COMMIT.zip
  sha256sum -c "$archive.sha256"
  sudo apt update
  sudo apt install python3 build-essential vim xterm bubblewrap util-linux systemd unzip
  target=$(mktemp -d "$HOME/c-foundry-preview.XXXXXX")
  unzip "$archive" -d "$target"
  cd "$target/C-Foundry"
  printf 'App folder: %s\n' "$PWD"
  make release-check
)
```

If the test fails, stop and send just the relevant error excerpt. Remove
private paths and data from every report. Keep your learner files, SQLite
database, and backup ZIP on your laptop. Leave OS security settings in place.
For the next steps, open a terminal in the printed app folder.

## First lesson with the network disconnected

1. Turn off Wi-Fi and unplug Ethernet after the prerequisites are installed.
2. Run `./start.sh`. Copy the complete private link printed in the terminal
   into your browser. Do not share the link.
   The clean package defaults to `~/C-Foundry-Learning`. Check that no learner
   source or evidence appears in the extracted installation folder.
3. Open the Week 1 lesson and then the Week 1 mission in **Vim & GCC lab**.
   Click **Open actual Vim** or use the displayed terminal command. Save
   `int main(void)` on its own line as an incomplete program. Verify that
   the browser shows a compiler failure from the save.
4. Implement the two lines the mission asks for. Use tabs for indentation and
   save with `:w`. Check for a verified pass and the new activity day in
   **Evidence & insights**. Use the app guide if you are new to Vim.
5. Download a backup from Settings. Click **Exit C Foundry**, relaunch and
   confirm that the pass remains. Exit again and restore the ZIP into a path
   that does not exist, substituting the archive path below.

```bash
python3 backend/server.py --restore "$HOME/Downloads/YOUR-BACKUP.zip" \
  --workspace "$HOME/C-Foundry-Restored"
./start.sh --workspace "$HOME/C-Foundry-Restored"
```

Verify that the restored copy contains the source and its recorded pass.
Exit the app when finished.

## Send a short test report

Report which steps passed and where you got stuck. Include these versions:

```bash
. /etc/os-release && printf '%s\n' "$PRETTY_NAME"
uname -m
uname -r
gcc -dumpfullversion
bwrap --version
```

If you have time, report the first launch time, the approximate idle CPU and
memory footprint, and the wait from Vim save to browser result across five
saves. Say which measurement was the first save. Share only excerpts you
reviewed for private paths or data.
