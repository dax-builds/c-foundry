# Start C Foundry on Ubuntu

## 1. Open the app folder

1. Open **Files**, then **Downloads**.
2. If you downloaded a ZIP, right-click it and choose **Extract Here**.
3. Open the extracted folders until you can see the file **start.sh**.
4. Right-click an empty spot in that folder and choose **Open in Terminal**.
   If the menu is missing, open Terminal with **Ctrl+Alt+T**. Type `cd `
   with a space after it, drag the folder that contains **start.sh** into
   the terminal, and press Enter.

## 2. Start the app

Type or paste this line and press Enter:

```bash
bash start.sh
```

When you see **C Foundry is ready**, leave the terminal open. Copy the
entire link on the line **Open this private link in your browser**. Paste it
into your browser’s address bar and press Enter. You should see **Your C
workspace**. Use the new link each time you restart C Foundry. Keep the
link private. The number and letters after `#access=` are your temporary
browser key.

If the terminal says **Missing tools**, run the two `sudo apt` lines it
shows, one at a time. Ubuntu may ask for your password without showing what
you type. When installation finishes, run `bash start.sh` again. These
packages need internet to install. Lessons and grading can run offline
afterwards.

## 3. Check that your work is being graded

1. In the browser, open **Daily learning** and choose the first lesson.
2. Open **Vim & GCC lab**, choose **Week 1**, and click **Open actual Vim**.
   If an editor does not appear, copy the command shown on the page and
   paste it into a new terminal.
3. Press **i** to edit. When you have made a change, press **Esc**, type
   **:w**, and press **Enter** to save.
4. Return to the browser and look under **Compiler & test evidence**. A
   compiler error is feedback you can work with. **Verified** after saving
   the correct program confirms the whole save-and-grade workflow ran.
   **Grading tools unavailable** means the app needs setup help. Run
   `bash start.sh --doctor` in another terminal in the app folder.
5. To finish, save your Vim file, click **Exit C Foundry** in the browser,
   and confirm. In Vim, type **:q** and press **Enter** to close the editor.

## If the terminal closes or the page stays blank

Open a new terminal and run:

```bash
tail -30 "${XDG_STATE_HOME:-$HOME/.local/state}/c-foundry/launch.log"
```

Check that the timestamp matches your latest attempt. If **Missing tools**
appeared before the app started, follow the terminal's install instructions
first. Read the last lines for the reason and the next step. If the file does not
exist, go back to step 1 and run `bash start.sh` from an already-open terminal
so you can read the message. Share only the relevant lines and remove any
private paths or data.
