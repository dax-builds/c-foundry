/* Original scratch exercises for the public C Foundry course. */
window.CFORM_EXAMPLES = {
  2: {
    label: 'A safe file to practice editing',
    code: 'vim scratch.txt',
    explain: 'Press i to type text, Esc to stop inserting, and Enter after :wq to save and quit. Reopen the file to check it saved.'
  },
  3: {
    label: 'A complete scratch program',
    code: '#include <stdio.h>\n\nint main(void)\n{\n\tputs("The workshop is open.");\n\treturn 0;\n}',
    explain: 'main is where execution begins. puts prints the text and a newline. Save this in scratch.c. Change the message and predict the output before you run it.'
  },
  4: {
    label: 'Build and run your own scratch program',
    code: 'gcc -std=c17 -Wall -Wextra -Werror -Wpedantic scratch.c -o scratch\n./scratch',
    explain: 'First run the GCC command. It produces an executable called scratch if compilation succeeds. Then run your own executable. The Week 1 mission instead runs through the app’s isolated grader.'
  },
  5: {
    label: 'Read the first diagnostic',
    code: 'scratch.c:5:9: error: ...',
    explain: 'The three parts identify the file, line, and column. Fix the earliest relevant issue, then compile again. A single mistake can produce several later messages.'
  },
  39: {
    label: 'Visit only valid array positions',
    code: 'for (size_t i = 0; i < count; ++i) {\n\tprintf("%d\\n", readings[i]);\n}',
    explain: 'With three readings, the loop visits indexes 0, 1 and 2. It stops before 3.'
  },
  49: {
    label: 'Write to the object through an address',
    code: 'int temperature = 15;\nint *sensor = &temperature;\n*sensor = 18;',
    explain: 'sensor stores the address of temperature. Assigning through *sensor changes temperature.'
  }
};
