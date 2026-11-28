# C Foundry coding conventions

Write C17. Build with warnings enabled and fix each diagnostic before
assessing program behavior. Keep source readable in a terminal set to
eight-column tab stops. Use tabs for indentation, keep source lines within
80 columns, and remove trailing whitespace. End each source file with a
newline. Put the opening brace of a function on its own line. For a control
block, put the opening brace on the same line as the closing parenthesis.
Keep a braced `else` on the same line as the preceding closing brace.

These project checks cover selected formatting patterns. Review naming,
ownership and cleanup, the length of each function, and the clarity of
interfaces separately. Use the compiler, tests, and sanitizers to check
behavior. For additional background, see the public
[Linux kernel coding style guide](https://docs.kernel.org/process/coding-style.html).
