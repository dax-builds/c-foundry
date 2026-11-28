"""Deterministic checks for the mechanically verifiable Linux style subset."""

import re

# Preserve spacing and line numbers while hiding comments and literal contents.
NON_CODE = re.compile(r'/\*.*?(?:\*/|\Z)|//[^\n]*|"(?:\\.|[^"\\])*"|'
                      r"'(?:\\.|[^'\\])*'", re.DOTALL)
CONTROL = r'(?:if|for|while|switch)'


def mask(match):
    if match[0].startswith(('"', "'")):
        return re.sub(r'[^\n]', '@', match[0])
    return re.sub(r'[^\n]', ' ', match[0])


def lint(source, require_header=True):
    issues = []
    if not source.endswith('\n'):
        issues.append('File must end with a newline')
    if '\r' in source:
        issues.append('Use Unix LF line endings')
    if require_header and not re.search(r'^\s*#\s*include\s*"challenge\.h"',
                                        source, re.MULTILINE):
        issues.append('Include the provided challenge.h file')
    raw_lines = source.split('\n')
    code_lines = NON_CODE.sub(mask, source).split('\n')
    previous = ''
    control_pending = False
    parens = 0
    macro_continues = False
    for number, (raw, code) in enumerate(zip(raw_lines, code_lines), 1):
        line = code.strip()
        prefix = f'L{number}: '
        if raw.rstrip() != raw:
            issues.append(prefix + 'trailing whitespace')
        width = len(raw.expandtabs(8))
        if width > 80:
            issues.append(prefix + f'{width} columns; limit is 80')
        if not line:
            continue
        if re.match(r'\t* ', raw):
            issues.append(prefix + 'indent C code with tabs at 8-column stops')
        if re.search(r'\b' + CONTROL + r'\(', line):
            issues.append(prefix + 'space required after control keyword')
        if line.startswith('{') and control_pending:
            issues.append(prefix + 'opening control brace belongs on the control line')
        if re.match(r'^else\b', line) and previous == '}':
            issues.append(prefix + 'place else after the closing brace on the same line')
        if (not raw.startswith('\t') and re.match(r'^[\w* ]+\([^;]*\)\s*\{', line)
                and not re.match(CONTROL + r'\b', line)):
            issues.append(prefix + 'function opening brace belongs on its own line')
        macro = re.match(r'^#\s*define\s+(\w+)(\s+\S.*)$', line)
        if macro and re.fullmatch(r'\s+(?:[0-9][\w.]*|@+)', macro[2]):
            if macro[1] != macro[1].upper():
                issues.append(prefix + 'capitalize names of constant macros')
        if re.search(r'\bgets\s*\(', line):
            issues.append(prefix + 'unsafe gets() is prohibited')
        directive = line.startswith('#') or macro_continues
        macro_continues = directive and line.endswith('\\')
        if not directive:
            if not parens:
                control_pending = bool(re.match(
                    r'^(?:}\s*)?(?:' + CONTROL + r'\b|else\b|do\b)', line))
            statements = 0
            for token in re.findall(r'[();]', line):
                if token == '(':
                    parens += 1
                elif token == ')':
                    parens = max(0, parens - 1)
                elif not parens:
                    statements += 1
            if statements > 1:
                issues.append(prefix + 'put each statement on its own line')
            if statements or '{' in line:
                control_pending = False
        previous = line
    return issues
