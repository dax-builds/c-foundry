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

## 3. Get your first verified pass

In the browser, open **Daily learning** and choose the first lesson. Then open
**Vim & GCC lab**, select **Week 1**, and click **Open actual Vim**. If Vim
doesn’t open, paste the command shown on the page into a new terminal.

The Week 1 program should print exactly these two lines:

```text
Hello, C!
I am learning programming.
```

The starter already includes `<stdio.h>` and `main`. Add one `puts` call per
line immediately above `return 0;`. Each call prints the text inside its
quotes and adds a newline.

1. Press **Esc**, type `/return 0;`, and press **Enter** to find that line.
2. Press **Shift+O** (the letter O) to open a line above it. Vim handles the
   tab indentation. Type the first call, press **Enter**, then type the second.
3. Press **Esc**, type `:w`, and press **Enter** to save.
4. Return to the browser. After a few seconds, **Compiler & test evidence**
   should show **Verified**, **All gates passed**, and one successful assertion.
   Saving triggers the check automatically.

<details>
<summary>See the complete Week 1 program</summary>

```c
#include <stdio.h>

int main(void)
{
	puts("Hello, C!");
	puts("I am learning programming.");
	return 0;
}
```

</details>

If GCC reports an error, start with the first line referring to
`solution.c`. Check the quotes and semicolons on both calls. If compilation
passes but the output doesn’t match, compare punctuation, capitalization, and
extra spaces. For **Grading tools unavailable**, run `bash start.sh --doctor`
in a terminal opened in the app folder.

When you’re done, press **Esc**, type `:q`, and press **Enter** to close Vim.
Click **Exit C Foundry** in the browser to stop the app.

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
