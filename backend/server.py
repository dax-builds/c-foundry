#!/usr/bin/env python3
"""C Foundry — loopback-only Vim/GCC training server (stdlib only)."""
from __future__ import annotations

import errno
import hashlib
import io
import json
import os
import re
import secrets
import shlex
import shutil
import socket
import sqlite3
import stat
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from contextlib import closing, contextmanager

from backup import MAX_ARCHIVE_BYTES, restore
from challenges import MISSIONS, harness
from runner import LOG_LIMIT, cancel_active, run_limited
from style import lint as style_lint

ROOT = Path(__file__).resolve().parent.parent
WEB_ROOT = ROOT / 'web'
LEGACY_WORKSPACE = ROOT / 'workspace'
WORKSPACE = LEGACY_WORKSPACE
STATE_DIR = WORKSPACE / '.cform'
DB = STATE_DIR / 'evidence.sqlite3'
VIMRC = ROOT / 'vimrc'
PORT = int(os.environ.get('CFORM_PORT', '8765'))
HOST = '127.0.0.1'
AUTH = secrets.token_urlsafe(32)
AUTO_CHECK = threading.RLock()
WATCHED: dict[Path, tuple[int, int, int]] = {}
MAX_SOURCE = 128 * 1024
BASE_FLAGS = ['-std=c17', '-Wall', '-Wextra', '-Werror', '-Wpedantic', '-Wshadow',
              '-Wformat=2', '-Wstrict-prototypes', '-Wmissing-prototypes',
              '-Wvla', '-Wundef', '-Wpointer-arith', '-Wwrite-strings',
              '-fno-common', '-g', '-O1']
ADV_FLAGS = ['-Wconversion', '-Wsign-conversion']
SAN_FLAGS = ['-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-no-pie']
ALLOWED_STATIC = {'/', '/index.html', '/app-v2.js', '/styles.css', '/curriculum.js',
                  '/examples.js', '/sw.js', '/manifest.webmanifest', '/assets/icon.svg'}


@contextmanager
def database(path=None):
    with closing(sqlite3.connect(DB if path is None else path, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA journal_mode=WAL')
        with db:
            yield db


def init_db(path=None):
    path = DB if path is None else path
    path.parent.mkdir(parents=True, exist_ok=True)
    with database(path) as db:
        db.execute('''CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, day TEXT NOT NULL,
            week INTEGER NOT NULL, kind TEXT NOT NULL, source_hash TEXT NOT NULL,
            trigger TEXT NOT NULL, compiled INTEGER NOT NULL, styled INTEGER NOT NULL,
            passed INTEGER NOT NULL, checks INTEGER NOT NULL, diagnostics TEXT NOT NULL,
            duration_ms INTEGER NOT NULL, active INTEGER NOT NULL DEFAULT 0)''')
        if 'policy_version' not in {column[1] for column in db.execute('PRAGMA table_info(runs)')}:
            db.execute('ALTER TABLE runs ADD COLUMN policy_version INTEGER NOT NULL DEFAULT 1')
        db.execute('CREATE INDEX IF NOT EXISTS ix_runs_week ON runs(week, id DESC)')
        db.execute('CREATE INDEX IF NOT EXISTS ix_runs_day ON runs(day)')


def timestamp():
    return datetime.now().astimezone().isoformat(timespec='seconds')


def daykey():
    return datetime.now().astimezone().date().isoformat()


def workspace_path(relative):
    target = WORKSPACE
    for part in Path(relative).parts:
        target /= part
        if target.is_symlink():
            raise ValueError('Symbolic links are prohibited in assessment paths')
    return target


def source_bytes(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise ValueError('Expected a regular source file')
        data = source.read(MAX_SOURCE + 1)
    if len(data) > MAX_SOURCE:
        raise ValueError('Source file too large (maximum 128 KiB)')
    return data


def uses_organized_layout():
    marker = workspace_path('.cform-layout')
    if not marker.exists():
        return False
    if source_bytes(marker) != b'organized-v1\n':
        raise ValueError('Unrecognized workspace layout')
    return True


def mission_paths(week, organized):
    if isinstance(week, bool) or not isinstance(week, int) or not 1 <= week <= 24:
        raise ValueError('Week must be in range 1–24')
    folder = f'week_{week:02}'
    source = f'src/{folder}/solution.c' if organized else f'{folder}/solution.c'
    header = f'include/{folder}/challenge.h' if organized else f'{folder}/challenge.h'
    return source, header


def write_starter(relative, content):
    target = workspace_path(relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with target.open('x', encoding='utf-8') as file:
            file.write(content)
    except FileExistsError:
        pass
    return target


def ensure_mission(week):
    organized = uses_organized_layout()
    source_path, header_path = mission_paths(week, organized)
    m = MISSIONS[week - 1]
    write_starter(header_path, '#ifndef CFORM_CHALLENGE_H\n#define CFORM_CHALLENGE_H\n\n'
                  + m.header + '\n#endif\n')
    source = write_starter(source_path, m.scaffold)
    if organized:
        write_starter(f'grind/week_{week:02}.md',
                      f'# Week {week} - {m.name}\n\n## My plan\n\n'
                      '## Cases I tried\n\n## What I learned\n')
        write_starter(f'debug/week_{week:02}.md',
                      f'# Week {week} debugging\n\n## Symptom\n\n'
                      '## Smallest reproduction\n\n## Cause, fix, and retest\n')
    with AUTO_CHECK:
        st = source.stat()
        WATCHED.setdefault(source, (st.st_ino, st.st_mtime_ns, st.st_size))
    return source


def save_binary(week, executable):
    if not uses_organized_layout():
        return
    target = workspace_path(f'bin/week_{week:02}/assess')
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=target.parent, prefix='.assess-')
    try:
        with os.fdopen(fd, 'wb') as output, executable.open('rb') as source:
            shutil.copyfileobj(source, output)
            os.fchmod(output.fileno(), 0o700)
        os.replace(name, target)
    finally:
        Path(name).unlink(missing_ok=True)


def ensure_capstone():
    source = ROOT / 'project-starters' / '04-list-library'
    target = workspace_path('capstone')
    if not target.exists():
        shutil.copytree(source, target, ignore=shutil.ignore_patterns('*.o', 'liblist.a', 'demo', 'test_list'))
    return target


def source_info(week):
    src = ensure_mission(week)
    return {'week': week, 'source': source_bytes(src).decode('utf-8', 'replace'),
            'path': str(src), 'modified': datetime.fromtimestamp(src.stat().st_mtime).astimezone().isoformat(timespec='seconds')}


STYLE_MODE = 'Linux style mechanical checks (8-column tabs)'
POLICY_VERSION = 3


def test_summary(output, marker):
    match = re.fullmatch(re.escape(marker) + r' (\d{1,6})/(\d{1,6})\n',
                         output.splitlines(keepends=True)[-1]) if output else None
    return tuple(map(int, match.groups())) if match else (0, 0)


def tool_failed(status, output):
    return status == 127 or (status != 0 and output.startswith('Assessment sandbox unavailable'))


def record_run(week, kind, digest, trigger, compiled, styled, passed, checks, output, duration,
               *, credit_activity=True):
    with database() as db:
        # Active code day requires new source code that compiled, passed baseline style,
        # and is not just the untouched default scaffold. The streak is not a mind-skills score.
        original = MISSIONS[week - 1].scaffold if kind == 'mission' else ''
        is_scaffold = digest == hashlib.sha256(original.encode()).hexdigest()
        earlier = db.execute('SELECT 1 FROM runs WHERE week=? AND kind=? AND source_hash=? AND active=1 LIMIT 1',
                             (week, kind, digest)).fetchone()
        active = int(bool(credit_activity and compiled and styled and not is_scaffold and not earlier))
        db.execute('''INSERT INTO runs(ts, day, week, kind, source_hash, trigger, compiled,
                    styled, passed, checks, diagnostics, duration_ms, active, policy_version)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                   (timestamp(), daykey(), week, kind, digest, trigger, int(compiled),
                    int(styled), int(passed), checks, output[:LOG_LIMIT], duration, active, POLICY_VERSION))
        return {'active': bool(active)}


def compile_mission(mission, marker, flags, tmp):
    command = ['gcc', *flags, '-I', '.']
    if mission.mode == 'program':
        rc, output, _ = run_limited([*command, 'solution.c', '-o', 'assess'],
                                    cwd=tmp, timeout=14, compiler=True)
        return rc, output

    rc, output, _ = run_limited([*command, '-c', 'solution.c', '-o', 'solution.o'],
                                cwd=tmp, timeout=14, compiler=True)
    if rc:
        return rc, output
    (tmp / 'tests.c').write_text(harness(mission, marker), encoding='utf-8')
    rc, output, _ = run_limited([*command, 'tests.c', 'solution.o', '-o', 'assess'],
                                cwd=tmp, timeout=14, compiler=True)
    return rc, output


def grading(week, trigger='manual'):
    with AUTO_CHECK:
        started = time.monotonic()
        src = ensure_mission(week)
        m = MISSIONS[week - 1]
        raw = source_bytes(src)
        code = raw.decode('utf-8')
        digest = hashlib.sha256(raw).hexdigest()
        errors = style_lint(code, require_header=m.mode != 'program')
        style_mode = STYLE_MODE
        style_pass = not errors
        compile_pass = False
        test_pass = False
        tool_error = False
        test_count = 0
        out = []
        if errors:
            out.append('STYLE FAIL\n' + '\n'.join('• ' + s for s in errors[:30]))
        else:
            out.append('STYLE PASS — ' + style_mode)
        if shutil.which('gcc') is None:
            out.append('GCC missing. Install gcc to perform real compilation.')
        else:
            with tempfile.TemporaryDirectory(prefix='cform-run-') as temp:
                tmp = Path(temp)
                # Immutable canonical header and private test harness (never use user-modified header).
                (tmp / 'challenge.h').write_text('#ifndef CFORM_CHALLENGE_H\n#define CFORM_CHALLENGE_H\n\n'
                                                        + m.header + '\n#endif\n', encoding='utf-8')
                (tmp / 'solution.c').write_text(code, encoding='utf-8')
                marker = 'CFORM-' + secrets.token_hex(16)
                flags = BASE_FLAGS + (ADV_FLAGS if week >= 12 else [])
                flags += SAN_FLAGS
                with tempfile.TemporaryDirectory(prefix='cform-exec-') as execution:
                    rc, compilelog = compile_mission(m, marker, flags, tmp)
                    if rc == 0:
                        shutil.copy2(tmp / 'assess', Path(execution) / 'assess')
                        test_result = run_limited(['./assess'], cwd=Path(execution), timeout=4)
                        if style_pass and not tool_failed(*test_result[:2]):
                            try:
                                save_binary(week, tmp / 'assess')
                            except (ValueError, OSError) as exc:
                                out.append(f'Could not archive assessment binary: {exc}')
                compile_pass = rc == 0
                if rc:
                    tool_error = tool_failed(rc, compilelog)
                    title = 'TOOL ERROR' if tool_error else 'GCC FAIL'
                    out.append(title + '\n' + compilelog)
                else:
                    out.append('GCC PASS — strict warnings and ASan/UBSan instrumentation')
                    rc, testlog, _ = test_result
                    tool_error = tool_failed(rc, testlog)
                    if tool_error:
                        out.append('TOOL ERROR\n' + testlog)
                    elif m.mode == 'program':
                        test_pass = rc == 0 and testlog == m.cases[0]
                        test_count = int(test_pass)
                        out.append('OUTPUT ' + ('PASS' if test_pass else 'FAIL') + '\n' +
                                   'Expected exact output: ' + repr(m.cases[0]) + '\nActual: ' + repr(testlog))
                    else:
                        test_count, total = test_summary(testlog, marker)
                        test_pass = rc == 0 and test_count == total == len(m.cases)
                        out.append('TEST ' + ('PASS' if test_pass else 'FAIL')
                                   + '\n' + testlog.replace(marker, 'TESTS'))
        passed = style_pass and compile_pass and test_pass
        duration = int((time.monotonic() - started) * 1000)
        output = '\n\n'.join(out)
        data = record_run(week, 'mission', digest, trigger, compile_pass, style_pass,
                          passed, test_count, output, duration, credit_activity=not tool_error)
        return {'week': week, 'passed': passed, 'compiled': compile_pass,
                'styled': style_pass, 'checks': test_count, 'total': len(m.cases),
                'durationMs': duration, 'styleMode': style_mode, 'output': output[:LOG_LIMIT], **data}


def capstone_grading(trigger='manual'):
    """Compile a genuine static library and run trusted additional integration cases."""
    with AUTO_CHECK:
        start = time.monotonic()
        ensure_capstone()
        code = source_bytes(workspace_path('capstone/src/list.c')).decode('utf-8')
        head = source_bytes(workspace_path('capstone/include/list.h')).decode('utf-8')
        digest = hashlib.sha256((code + '\0' + head).encode()).hexdigest()
        errors = style_lint(code, require_header=False)
        errors.extend('list.h: ' + issue for issue in style_lint(head, require_header=False))
        if re.search(r'\bextern\s+(?:const\s+)?(?:int|char|long|float|double|struct)\b', code + head):
            errors.append('Review extern declarations for shared state')
        marker = 'CFORM-' + secrets.token_hex(16)
        out = []
        if errors:
            out.append('STYLE FAIL\n' + '\n'.join(errors[:30]))
        else:
            out.append('STYLE PASS — ' + STYLE_MODE)
        compiled = passed = False
        rc, msg = 0, ''
        cases = 0
        integration = r'''#include <stdio.h>
#include <stddef.h>
#include "list.h"
static int failures=0;
static int checks=0;
#define CHECK(x) do {++checks; if (!(x)) { ++failures; fprintf(stderr,"FAIL line %d\n",__LINE__); }} while(0)
int main(void)
{
    List *l=list_create();
    CHECK(l!=NULL);
    if (!l) return 1;
    CHECK(list_length(l)==0U);
    CHECK(list_push_back(l,11)==LIST_OK);
    CHECK(list_push_back(l,-4)==LIST_OK);
    CHECK(list_push_back(l,11)==LIST_OK);
    CHECK(list_length(l)==3U);
    size_t idx=999U;
    CHECK(list_find(l,-4,&idx)==LIST_OK && idx==1U);
    CHECK(list_find(l,99,&idx)==LIST_ERR_NOT_FOUND);
    CHECK(list_remove_first(l,11)==LIST_OK);
    CHECK(list_length(l)==2U);
    CHECK(list_find(l,11,&idx)==LIST_OK && idx==1U);
    CHECK(list_remove_first(l,11)==LIST_OK);
    CHECK(list_remove_first(l,-4)==LIST_OK);
    CHECK(list_length(l)==0U);
    CHECK(list_remove_first(l,99)==LIST_ERR_NOT_FOUND);
    list_destroy(l);
    printf("TESTS %d/%d\n",checks-failures,checks);
    return failures?1:0;
}'''
        if shutil.which('gcc') and shutil.which('ar'):
            with tempfile.TemporaryDirectory(prefix='cform-cap-') as temp:
                p = Path(temp)
                (p / 'list.h').write_text(head, encoding='utf-8')
                (p / 'list.c').write_text(code, encoding='utf-8')
                rc, msg, _ = run_limited(['gcc', *BASE_FLAGS, *ADV_FLAGS, *SAN_FLAGS,
                    '-I', '.', '-c', 'list.c', '-o', 'list.o'], cwd=p, timeout=14, compiler=True)
                if rc:
                    out.append('GCC FAIL\n' + msg)
                else:
                    rc, msg, _ = run_limited(['ar', 'rcs', 'liblist.a', 'list.o'], cwd=p, timeout=6, compiler=True)
                    if rc:
                        out.append('STATIC LIBRARY FAIL\n' + msg)
                    else:
                        (p / 'assess.c').write_text(integration.replace('TESTS', marker), encoding='utf-8')
                        rc, msg, _ = run_limited(['gcc', *BASE_FLAGS, *ADV_FLAGS, *SAN_FLAGS, '-I', '.',
                            'assess.c', 'liblist.a', '-o', 'assess'], cwd=p, timeout=14, compiler=True)
                        compiled = rc == 0
                        if rc:
                            out.append('INTEGRATION BUILD FAIL\n' + msg)
                        else:
                            out.append('liblist.a built and linked successfully')
                            with tempfile.TemporaryDirectory(prefix='cform-exec-') as execution:
                                shutil.copy2(p / 'assess', Path(execution) / 'assess')
                                rc, msg, _ = run_limited(['./assess'], cwd=Path(execution), timeout=4)
                            cases, total = test_summary(msg, marker)
                            tests_passed = rc == 0 and cases == total == 15
                            passed = tests_passed and not errors
                            out.append('TEST ' + ('PASS' if tests_passed else 'FAIL')
                                       + '\n' + msg.replace(marker, 'TESTS'))
        tool_error = tool_failed(rc, msg)
        if tool_error:
            out[-1] = 'TOOL ERROR\n' + msg
        result = '\n\n'.join(out)
        duration = int((time.monotonic() - start)*1000)
        activity = record_run(24, 'capstone', digest, trigger, compiled, not errors, passed,
                              cases, result, duration, credit_activity=not tool_error)
        return {'week': 24, 'passed': passed, 'compiled': compiled, 'styled': not errors,
                'checks': cases, 'total': 15, 'durationMs': duration, 'output': result, **activity}


def get_status():
    with database() as db:
        rows = [dict(row) for row in db.execute('''SELECT id, ts, day, week, kind, trigger, compiled,
                   styled, passed, checks, diagnostics, duration_ms, active, policy_version
                   FROM runs ORDER BY id DESC LIMIT 30''')]
        success = [dict(row) for row in db.execute('''SELECT week, kind, COUNT(*) AS passes,
            MAX(ts) AS last_at FROM runs WHERE passed=1 AND policy_version=? GROUP BY week, kind''', (POLICY_VERSION,))]
        days = [dict(row) for row in db.execute('''SELECT day, COUNT(*) AS checks,
            SUM(active) AS active, SUM(passed) AS passed FROM runs GROUP BY day ORDER BY day DESC LIMIT 365''')]
        active_days = {row[0] for row in db.execute('SELECT DISTINCT day FROM runs WHERE active=1')}
        totals = dict(db.execute('''SELECT COUNT(*) AS runs, COALESCE(SUM(compiled),0) AS builds,
            COALESCE(SUM(active),0) AS original_builds,
            COALESCE(SUM(passed),0) AS tests_passed FROM runs''').fetchone())
    proven = sorted({x['week'] for x in success if x['kind']=='mission'})
    # Calendar-day streak, ending today or yesterday.
    cursor = datetime.now().astimezone().date()
    if cursor.isoformat() not in active_days:
        cursor -= timedelta(days=1)
    streak = 0
    while cursor.isoformat() in active_days:
        streak += 1
        cursor -= timedelta(days=1)
    return {'missions': success, 'days': days, 'recent': rows, 'totals': totals,
            'verifiedWeeks': proven, 'streak': streak, 'verifiedCount': len(proven),
            'updated': timestamp(), 'policyVersion': POLICY_VERSION, 'capstonePassed': any(x['kind']=='capstone' for x in success)}


def environment():
    info = {}
    for tool in ('gcc', 'vim', 'clang-format', 'gdb', 'doxygen', 'ar', 'make', 'bwrap', 'prlimit'):
        path = shutil.which(tool)
        info[tool] = path or None
    return {'tools': info, 'flags': BASE_FLAGS, 'advanced': ADV_FLAGS,
            'sanitizers': SAN_FLAGS, 'workspace': str(WORKSPACE),
            'organizedWorkspace': uses_organized_layout(),
            'style': STYLE_MODE,
            'customDocumentLoaded': True,
            'executionWarning': 'Grading requires a working bubblewrap Linux namespace.'}


def open_vim(week, file_kind='mission'):
    if shutil.which('vim') is None:
        return {'launched': False, 'message': 'Vim is missing; install vim first.'}
    if file_kind == 'capstone':
        ensure_capstone()
        target = workspace_path('capstone/src/list.c')
    else:
        target = ensure_mission(week)
    # Use actual Vim, not a text area or Vim-like simulation. No user-provided commands.
    vim_cmd = ['vim', '-u', str(VIMRC), str(target)]
    options = []
    if os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY'):
        if shutil.which('kitty'):
            options.append(['kitty', '--hold', '-e', *vim_cmd])
        if shutil.which('gnome-terminal'):
            options.append(['gnome-terminal', '--', *vim_cmd])
        if shutil.which('konsole'):
            options.append(['konsole', '-e', *vim_cmd])
        if shutil.which('xfce4-terminal'):
            options.append(['xfce4-terminal', '--disable-server', '-e',
                            ' '.join(shlex.quote(a) for a in vim_cmd)])
        if shutil.which('xterm'):
            options.append(['xterm', '-fa', 'Monospace', '-fs', '12', '-e', *vim_cmd])
        if shutil.which('x-terminal-emulator'):
            options.append(['x-terminal-emulator', '-e', *vim_cmd])
    for command in options:
        try:
            subprocess.Popen(command, cwd=target.parent, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            return {'launched': True, 'message': f'Opened {target.name} in actual Vim. Save with :w. Auto-check runs on file changes.',
                    'path': str(target), 'command': shlex.join(vim_cmd)}
        except OSError:
            continue
    return {'launched': False, 'message': 'No supported graphical terminal found. Open a terminal and run: '
            + shlex.join(vim_cmd), 'path': str(target), 'command': shlex.join(vim_cmd)}


def backup_zip():
    memory = io.BytesIO()
    with AUTO_CHECK, zipfile.ZipFile(memory, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        manifest = {'version': 2, 'created': timestamp(), 'description': 'C Foundry evidence and Vim source backup'}
        z.writestr('BACKUP_INFO.json', json.dumps(manifest, indent=2))
        with database() as db:
            data = [dict(row) for row in db.execute('SELECT * FROM runs ORDER BY id')]
        evidence = json.dumps(data, indent=2).encode()
        z.writestr('evidence.json', evidence)
        size = len(evidence) + z.getinfo('BACKUP_INFO.json').file_size
        for file in sorted(WORKSPACE.rglob('*')):
            if not file.is_file() or file.is_symlink() or '.cform' in file.relative_to(WORKSPACE).parts:
                continue
            relative = file.relative_to(WORKSPACE)
            fd = os.open(workspace_path(relative), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(fd, 'rb') as source:
                mode = os.fstat(source.fileno()).st_mode
                if not stat.S_ISREG(mode):
                    raise ValueError('Expected a regular backup file')
                content = source.read(max(0, MAX_ARCHIVE_BYTES - size) + 1)
            size += len(content)
            if size > MAX_ARCHIVE_BYTES:
                raise ValueError('Uncompressed backup exceeds 128 MiB')
            entry = zipfile.ZipInfo('workspace/' + relative.as_posix())
            entry.external_attr = mode << 16
            z.writestr(entry, content, compress_type=zipfile.ZIP_DEFLATED)
        if size > MAX_ARCHIVE_BYTES:
            raise ValueError('Uncompressed backup exceeds 128 MiB')
    return memory.getvalue()


def scan_workspace():
    organized = uses_organized_layout()
    assessments = [(mission_paths(week, organized)[0], week) for week in range(1, 25)]
    assessments.extend([('capstone/src/list.c', None), ('capstone/include/list.h', None)])
    capstone_changed = False
    for relative, week in assessments:
        try:
            source = workspace_path(relative)
            st = source.stat()
            signature = (st.st_ino, st.st_mtime_ns, st.st_size)
            with AUTO_CHECK:
                prior = WATCHED.get(source)
                WATCHED[source] = signature
                if prior is not None and prior != signature:
                    if week is None:
                        capstone_changed = True
                    else:
                        grading(week, trigger='file-change')
        except FileNotFoundError:
            continue
        except (ValueError, OSError) as exc:
            print('Watch error:', exc, file=sys.stderr)
    if capstone_changed:
        capstone_grading('file-change')


def watch_files(stop, interval=1.6):
    """Poll on-disk revisions whether saved by Vim or another local process."""
    while not stop.is_set():
        try:
            scan_workspace()
        except (ValueError, OSError, sqlite3.Error) as exc:
            print('Watcher:', exc, file=sys.stderr)
        stop.wait(interval)


class Handler(BaseHTTPRequestHandler):
    server_version = 'CFormLocal/2.0'
    def _json(self, obj, status=200):
        payload = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'")
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _host_ok(self):
        host = self.headers.get('Host', '')
        return host in (f'{HOST}:{PORT}', f'localhost:{PORT}')

    def _authorized(self):
        origin = self.headers.get('Origin')
        token = self.headers.get('X-CFORM-Token', '').encode('latin-1')
        return (origin in (None, f'http://{HOST}:{PORT}', f'http://localhost:{PORT}')
                and secrets.compare_digest(token, AUTH.encode('ascii')))

    def _data(self):
        length = int(self.headers.get('Content-Length', '0'))
        if not 0 <= length <= 8192:
            raise ValueError('Request too large')
        return json.loads(self.rfile.read(length) or b'{}')

    def _page(self, path):
        target = WEB_ROOT / ('index.html' if path == '/' else path.lstrip('/'))
        if path not in ALLOWED_STATIC or not target.is_file() or not target.resolve().is_relative_to(WEB_ROOT.resolve()):
            return self._json({'error': 'Not found'}, 404)
        ctype = ('text/html' if path in ('/', '/index.html') else 'application/javascript' if path.endswith('.js')
                 else 'text/css' if path.endswith('.css') else 'image/svg+xml' if path.endswith('.svg')
                 else 'application/manifest+json' if path.endswith('.webmanifest') else 'application/octet-stream')
        payload = target.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy',
                         "frame-ancestors 'none'; base-uri 'none'; object-src 'none'; connect-src 'self'")
        if path in ('/', '/index.html', '/app-v2.js', '/sw.js'):
            self.send_header('Cache-Control', 'no-cache')
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if not self._host_ok():
            return self._json({'error': 'Invalid host'}, 403)
        parsed = urlparse(self.path)
        args = parse_qs(parsed.query)
        if parsed.path.startswith('/api/') and not self._authorized():
            return self._json({'error': 'Open the private link printed in the C Foundry terminal.'}, 403)
        try:
            if parsed.path == '/api/bootstrap':
                return self._json({'status': get_status(), 'environment': environment(),
                    'missions': [{'week': m.week, 'name': m.name, 'prompt': m.prompt, 'level': m.level,
                                  'total': len(m.cases)} for m in MISSIONS]})
            if parsed.path == '/api/status':
                return self._json(get_status())
            if parsed.path == '/api/mission':
                return self._json(source_info(int(args.get('week', [1])[0])))
            if parsed.path == '/api/backup':
                data = backup_zip()
                self.send_response(200)
                self.send_header('Content-Type', 'application/zip')
                self.send_header('Content-Disposition', 'attachment; filename="cform-v2-local-backup.zip"')
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                return self.wfile.write(data)
            return self._page(parsed.path)
        except (ValueError, UnicodeError) as exc:
            return self._json({'error': str(exc)}, 400)
        except Exception as exc:
            print('GET', exc, file=sys.stderr)
            return self._json({'error': 'Local service error'}, 500)

    def do_POST(self):
        if not self._host_ok() or not self._authorized():
            return self._json({'error': 'Open the private link printed in the C Foundry terminal.'}, 403)
        if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
            return self._json({'error': 'JSON required'}, 415)
        try:
            data = self._data()
            if not isinstance(data, dict):
                raise ValueError('Expected a JSON object')
            if self.path == '/api/check':
                return self._json(grading(data.get('week', 0)))
            if self.path == '/api/open-vim':
                kind = data.get('kind', 'mission')
                if kind not in ('mission', 'capstone'):
                    raise ValueError('Invalid target')
                return self._json(open_vim(data.get('week', 1), kind))
            if self.path == '/api/exit':
                self._json({'exited': True})
                self.server.shutdown()
                return
            if self.path == '/api/capstone-check':
                return self._json(capstone_grading())
            return self._json({'error': 'Not found'}, 404)
        except (ValueError, TypeError, UnicodeError) as exc:
            return self._json({'error': str(exc)}, 400)
        except Exception as exc:
            print('POST', exc, file=sys.stderr)
            return self._json({'error': 'Local service error'}, 500)

    def log_message(self, format, *args):
        if self.path.startswith('/api/status'):
            return
        print('[C Foundry]', format % args)


def configure_workspace(path):
    global WORKSPACE, STATE_DIR, DB
    WORKSPACE = path.absolute()
    STATE_DIR = WORKSPACE / '.cform'
    DB = STATE_DIR / 'evidence.sqlite3'


def doctor():
    """Check the local runtime without opening a browser or touching learner data."""
    failed = False
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind((HOST, 0))
            probe.listen(1)
    except OSError as exc:
        print(f'Local HTTP: unavailable ({exc})')
        failed = True
    else:
        print('Local HTTP: ready')

    with tempfile.TemporaryDirectory(prefix='cform-doctor-') as temp:
        directory = Path(temp)
        (directory / 'probe.c').write_text('int main(void)\n{\n\treturn 0;\n}\n')
        status, output, _ = run_limited(
            ['gcc', *BASE_FLAGS, *SAN_FLAGS, 'probe.c', '-o', 'probe'],
            cwd=directory, compiler=True)
        if not status:
            status, output, _ = run_limited(['./probe'], cwd=directory)
    if status:
        print(f'Isolated GCC and sanitizers: unavailable\n{output.strip()}')
    else:
        print('Isolated GCC and sanitizers: ready')
    return int(failed or bool(status))


def default_workspace():
    # Preserve an existing development workspace. Distributable packages omit it.
    return LEGACY_WORKSPACE if LEGACY_WORKSPACE.is_dir() else Path.home() / 'C-Foundry-Learning'


def main():
    global PORT
    import argparse
    parser = argparse.ArgumentParser(description='C Foundry offline GCC/Vim learning app')
    parser.add_argument('--port', type=int, default=PORT)
    parser.add_argument('--no-browser', action='store_true', help=argparse.SUPPRESS)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--doctor', action='store_true', help='check the desktop runtime and exit')
    parser.add_argument('--workspace', type=Path)
    mode.add_argument('--restore', type=Path, metavar='ZIP',
                        help='restore a backup into a new --workspace directory and exit')
    args = parser.parse_args()
    if args.doctor:
        raise SystemExit(doctor())
    workspace = args.workspace or default_workspace()
    if args.restore and args.workspace is None:
        parser.error('--restore requires --workspace pointing to a new directory')
    configure_workspace(workspace)
    if args.restore:
        try:
            restore(args.restore, WORKSPACE, init_db, database)
        except (ValueError, OSError, KeyError, sqlite3.Error, zipfile.BadZipFile) as exc:
            parser.exit(1, f'Restore failed: {exc}\n')
        print(f'Restored workspace to {WORKSPACE}')
        return
    PORT = args.port
    with launch_log() as log:
        try:
            serve_app(args, log)
        except (ValueError, OSError, sqlite3.Error) as exc:
            message = f'C Foundry did not start: {exc}'
            if isinstance(exc, OSError) and exc.errno == errno.EADDRINUSE:
                message += ('\nIf C Foundry is already running, use the private link from its terminal. '
                            'To use another port, run: bash start.sh --port 8766')
            elif isinstance(exc, OSError) and exc.errno in (errno.EACCES, errno.EPERM):
                message += '\nTry starting it from a regular Ubuntu desktop terminal.'
            write_launch_log(log, message)
            parser.exit(1, message + '\n')


@contextmanager
def launch_log():
    state = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state')
    directory = state / 'c-foundry'
    target = directory / 'launch.log'
    stream = None
    try:
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        stream = os.fdopen(fd, 'w', encoding='utf-8', buffering=1)
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError('Expected a regular launch log file')
        os.fchmod(fd, 0o600)
        os.ftruncate(fd, 0)
        stream.write(f'Starting C Foundry at {timestamp()}\n')
    except OSError as exc:
        if stream is not None:
            stream.close()
        print(f'Could not save a launch log: {exc}', file=sys.stderr)
        yield None
    else:
        with stream:
            print(f'Launch log: {target}', flush=True)
            yield stream


def write_launch_log(log, message):
    if log:
        try:
            log.write(message + '\n')
        except OSError as exc:
            print(f'Could not update launch log: {exc}', file=sys.stderr)


def serve_app(args, log):
    url = f'http://{HOST}:{PORT}/'
    if args.workspace is None and not WORKSPACE.exists():
        WORKSPACE.mkdir(mode=0o700, parents=True)
        write_starter('.cform-layout', 'organized-v1\n')
    init_db()
    ensure_mission(1)
    ensure_capstone()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    stop = threading.Event()
    threading.Thread(target=watch_files, args=(stop,), daemon=True).start()
    ready = (f'C Foundry is ready at {url}\n'
             f'Learning folder: {WORKSPACE}\n'
             'Keep this terminal open while you learn. Press Ctrl+C or use Exit C Foundry to stop.')
    print(ready, flush=True)
    write_launch_log(log, ready)
    print(f'Open this private link in your browser: {url}#access={AUTH}', flush=True)
    try:
        server.serve_forever(poll_interval=0.35)
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        cancel_active()
        server.server_close()
    print('C Foundry stopped.', flush=True)
    write_launch_log(log, 'C Foundry stopped.')


if __name__ == '__main__':
    main()
