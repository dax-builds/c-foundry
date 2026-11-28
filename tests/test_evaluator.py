"""Exercise the production grading contract with controlled local C fixtures."""

from contextlib import ExitStack
from datetime import datetime, timedelta
import io
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import zipfile
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import runner
import server
from style import lint


CORRECT = '#include "challenge.h"\n\nint sum_two(int a, int b)\n{\n\treturn a + b;\n}\n'
HELLO = ('#include <stdio.h>\n\nint main(void)\n{\n\tputs("Hello, C!");\n'
         '\tputs("I am learning programming.");\n\treturn 0;\n}\n')


class StyleTests(unittest.TestCase):
    def test_tabs_and_unbraced_control_are_valid(self):
        code = 'int sample(int n)\n{\n\tif (n)\n\t\treturn 1;\n\treturn 0;\n}\n'
        self.assertEqual(lint(code, require_header=False), [])

    def test_physical_and_brace_rules(self):
        code = ('int sample(int n) {\n    if (n)\n\t{\n\t\treturn 1; \n\t}\n'
                '\telse {\n\t\treturn 0;\n\t}\n}\n\t/*' + 'x' * 70 + '*/\n')
        errors = '\n'.join(lint(code, require_header=False))
        for expected in ('function opening', 'with tabs', 'opening control',
                         'trailing whitespace', 'place else', 'columns'):
            self.assertIn(expected, errors)


    def test_wrapped_controls_and_multiple_statements(self):
        code = ('int f(int x)\n{\n\tif (x > 0 &&\n\t    x < 5)\n'
                '\t{\n\t\tx++; x++;\n\t}\n\treturn x;\n}\n')
        errors = lint(code, require_header=False)
        self.assertIn('L5: opening control brace belongs on the control line', errors)
        self.assertIn('L6: put each statement on its own line', errors)

    def test_80_column_boundary_and_comment_mask(self):
        for width in (80, 81):
            code = '\t/* ' + 'x' * (width - 14) + ' */\n'
            issues = lint(code, require_header=False)
            self.assertEqual(bool(issues), width == 81, issues)
        self.assertEqual(lint('/* if(x) { gets(text); } */\n', require_header=False), [])


class EvaluatorTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.enter = stack.enter_context
        workspace = Path(self.enter(tempfile.TemporaryDirectory()))
        state = workspace / '.cform'
        self.enter(patch.multiple(server, WORKSPACE=workspace, STATE_DIR=state,
                                         DB=state / 'evidence.sqlite3', WATCHED={}))
        server.init_db()

    def trusted_fixture_runner(self):
        # These test-owned programs are the only inputs to this substitution.
        # Production still requires bubblewrap for both GCC and execution.
        self.enter(patch.dict(os.environ, {'ASAN_OPTIONS': 'detect_leaks=0',
                                                 'UBSAN_OPTIONS': 'halt_on_error=1'}))
        self.enter(patch.object(runner, 'bounded_command',
                                side_effect=lambda command, cwd, timeout: (command, None)))
        self.enter(patch.object(runner, 'isolated_command',
                                       side_effect=lambda command, cwd, compiler: command))

    def grade(self, week, code):
        server.ensure_mission(week).write_text(code, encoding='utf-8')
        return server.grading(week)

    @unittest.skipUnless(shutil.which('gcc') and shutil.which('prlimit'), 'needs GCC and prlimit')
    def test_correct_wrong_empty_and_early_exit(self):
        self.trusted_fixture_runner()
        self.assertTrue(self.grade(2, CORRECT)['passed'])
        self.assertTrue(self.grade(1, HELLO)['passed'])
        for code in ('', CORRECT.replace('a + b', 'a - b'),
                     CORRECT.replace('a + b', '(void)a, (void)b, 5')):
            self.assertFalse(self.grade(2, code)['passed'])
        forged = ('#include <stdio.h>\n#include <stdlib.h>\n' + CORRECT)
        forged = forged.replace('return a + b;',
                                '(void)a;\n\t(void)b;\n\tputs("TESTS 5/5");\n\texit(0);')
        result = self.grade(2, forged)
        self.assertTrue(result['compiled'])
        self.assertFalse(result['passed'])
        self.assertEqual(result['checks'], 0)

    @unittest.skipUnless(shutil.which('gcc') and shutil.which('prlimit'), 'needs GCC and prlimit')
    def test_memory_and_undefined_behavior(self):
        self.trusted_fixture_runner()
        code = ('#include <stdlib.h>\n' + CORRECT).replace(
            '\treturn a + b;', '\tvolatile size_t len = 1;\n'
            '\tvolatile char *p = malloc(len);\n'
            '\tp[1] = 0;\n\tfree((void *)p);\n\treturn a + b;')
        with patch.dict(os.environ, {'UBSAN_OPTIONS': 'halt_on_error=0'}):
            result = self.grade(2, code)
        self.assertTrue(result['compiled'], result['output'])
        self.assertFalse(result['passed'])
        self.assertIn('AddressSanitizer', result['output'])
        code = CORRECT.replace('\treturn a + b;', '\tvolatile int zero = 0;\n'
                               '\treturn (a + b) / zero;')
        result = self.grade(2, code)
        self.assertFalse(result['passed'])
        self.assertIn('division by zero', result['output'])

    @unittest.skipUnless(all(shutil.which(t) for t in ('gcc', 'prlimit', 'vim')),
                         'needs GCC, prlimit and Vim')
    def test_actual_vim_save_reaches_sqlite(self):
        self.trusted_fixture_runner()
        target = server.ensure_mission(1)
        with tempfile.TemporaryDirectory() as temp:
            fixture = Path(temp) / 'hello.c'
            fixture.write_text(HELLO, encoding='utf-8')
            subprocess.run(['vim', '-Nu', str(server.VIMRC), '-i', 'NONE', '-n', '-es',
                            str(target), '-c', 'silent %delete _',
                            '-c', f'0read {fixture}', '-c', 'wq'], check=True, timeout=5)
        server.source_info(1)
        stop = threading.Event()
        watcher = threading.Thread(target=server.watch_files, args=(stop, 0.02), daemon=True)
        watcher.start()
        try:
            deadline = time.monotonic() + 5
            while not server.get_status()['recent'] and time.monotonic() < deadline:
                time.sleep(0.02)
        finally:
            stop.set()
            watcher.join(timeout=5)
        status = server.get_status()
        self.assertEqual(status['verifiedWeeks'], [1], status['recent'])
        self.assertEqual(status['recent'][0]['trigger'], 'file-change')
        self.assertEqual(status['recent'][0]['policy_version'], server.POLICY_VERSION)
        self.assertEqual(status['streak'], 1)

    @unittest.skipUnless(all(shutil.which(tool) for tool in ('gcc', 'bwrap', 'prlimit')),
                         'needs GCC, bubblewrap and prlimit')
    def test_production_launcher(self):
        result = self.grade(1, HELLO)
        if ('No permissions to create a new namespace' in result['output']
                or 'Creating new namespace failed: Operation not permitted' in result['output']
                or 'Failed to connect to user scope bus' in result['output']
                or 'Failed to connect to bus' in result['output']):
            self.assertFalse(result['compiled'])
            self.assertFalse(result['active'])
            self.assertEqual(server.get_status()['verifiedWeeks'], [])
            if os.environ.get('C_FOUNDRY_REQUIRE_PRODUCTION') == '1':
                self.fail(result['output'])
            self.skipTest(result['output'].splitlines()[-1])
        self.assertTrue(result['passed'], result['output'])
        wrong = self.grade(1, HELLO.replace('Hello, C!', 'Incorrect output'))
        self.assertTrue(wrong['compiled'], wrong['output'])
        self.assertFalse(wrong['passed'])
        fault = CORRECT.replace('return a + b;', 'volatile int zero = 0;\n'
                                '\treturn (a + b) / zero;')
        sanitizer = self.grade(2, fault)
        self.assertTrue(sanitizer['compiled'], sanitizer['output'])
        self.assertFalse(sanitizer['passed'])
        self.assertIn('division by zero', sanitizer['output'])
        status, logs, timed_out = runner.run_limited(
            ['/usr/bin/sleep', '10'], cwd=server.WORKSPACE, timeout=2)
        self.assertEqual(status, 124, logs)
        self.assertTrue(timed_out, logs)

    @unittest.skipUnless(all(shutil.which(tool) for tool in ('gcc', 'prlimit', 'bash')),
                         'needs GCC, prlimit and bash')
    def test_copied_setup_script_and_organized_workspace(self):
        self.trusted_fixture_runner()
        script = server.WORKSPACE / 'setup-learning.sh'
        shutil.copyfile(server.ROOT / script.name, script)
        command = ['bash', script.name]
        subprocess.run(command, cwd=server.WORKSPACE, check=True, capture_output=True)
        source = server.ensure_mission(1)
        self.assertEqual(source.relative_to(server.WORKSPACE).as_posix(),
                         'src/week_01/solution.c')
        for relative in ('include/week_01/challenge.h', 'grind/week_01.md',
                         'debug/week_01.md'):
            self.assertTrue((server.WORKSPACE / relative).is_file(), relative)
        notes = server.WORKSPACE / 'grind/week_01.md'
        notes.write_text('learner notes')
        source.write_text(HELLO)
        subprocess.run(command, cwd=server.WORKSPACE, check=True, capture_output=True)
        server.scan_workspace()
        self.assertEqual(notes.read_text(), 'learner notes')
        self.assertEqual(server.get_status()['verifiedWeeks'], [1])
        self.assertTrue(os.access(server.WORKSPACE / 'bin/week_01/assess', os.X_OK))

    def test_runtime_setup_failure_does_not_earn_activity(self):
        def runner_result(command, *, cwd, **options):
            if options.get('compiler'):
                (cwd / 'assess').touch()
                return 0, '', False
            return 1, 'Assessment sandbox unavailable: test control', False

        with patch.object(server, 'run_limited', side_effect=runner_result):
            result = self.grade(1, HELLO)
        self.assertTrue(result['compiled'])
        self.assertFalse(result['passed'])
        self.assertFalse(result['active'])
        self.assertIn('TOOL ERROR', result['output'])

    def test_missing_sandbox_fails_closed(self):
        target = server.ensure_mission(1)
        target.write_text(HELLO, encoding='utf-8')
        with patch.object(runner, 'isolated_command', side_effect=OSError('namespace unavailable')):
            result = server.grading(1)
        self.assertFalse(result['passed'])
        self.assertEqual(server.get_status()['verifiedWeeks'], [])
        if shutil.which('gcc'):
            self.assertIn('namespace unavailable', result['output'])

    @unittest.skipUnless(shutil.which('gcc') and shutil.which('prlimit'), 'needs GCC and prlimit')
    def test_strict_warnings_are_fatal(self):
        self.trusted_fixture_runner()
        fixtures = [
            (CORRECT.replace('return a + b;', 'int b = a;\n\treturn b;'), 'redeclared'),
            (CORRECT.replace('return a + b;', 'int unused;\n\treturn a + b;'),
             '-Werror=unused-variable'),
            (CORRECT.replace(
                'int sum_two', 'int helper();\n\nint sum_two'), '-Werror=strict-prototypes'),
            (CORRECT.replace('return a + b;', 'if (a) {\n\t\tint b = a;\n'
                             '\t\treturn b;\n\t}\n\treturn b;'), '-Werror=shadow'),
        ]
        for code, warning in fixtures:
            with self.subTest(warning=warning):
                result = self.grade(2, code)
                self.assertFalse(result['compiled'])
                self.assertFalse(result['passed'])
                self.assertIn(warning, result['output'])

    @unittest.skipUnless(all(shutil.which(tool) for tool in ('gcc', 'ar', 'prlimit')),
                         'needs GCC, ar and prlimit')
    def test_capstone_starter_fails_reference_passes(self):
        self.trusted_fixture_runner()
        capstone = server.ensure_capstone()
        self.assertFalse(server.capstone_grading()['passed'])
        fixture = Path(__file__).parent / 'fixtures/capstone/list.c'
        shutil.copyfile(fixture, capstone / 'src/list.c')
        result = server.capstone_grading()
        self.assertTrue(result['passed'], result['output'])
        self.assertEqual(result['checks'], 15)
        self.assertTrue(server.get_status()['capstonePassed'])

    @unittest.skipUnless(shutil.which('gcc') and shutil.which('prlimit'), 'needs GCC and prlimit')
    def test_streak_deduplication_and_gaps(self):
        self.trusted_fixture_runner()
        today = datetime.now().astimezone().date()
        yesterday = (today - timedelta(days=1)).isoformat()
        with patch.object(server, 'daykey', return_value=yesterday):
            self.assertTrue(self.grade(1, HELLO)['active'])
        self.assertFalse(self.grade(1, HELLO)['active'])
        self.assertEqual(server.get_status()['streak'], 1)
        self.assertTrue(self.grade(2, CORRECT)['active'])
        self.assertEqual(server.get_status()['streak'], 2)
        with server.database() as db:
            db.execute('UPDATE runs SET active=0 WHERE day=?', (yesterday,))
            before_gap = (today - timedelta(days=2)).isoformat()
            db.execute('UPDATE runs SET day=?, active=1 WHERE id=1', (before_gap,))
        self.assertEqual(server.get_status()['streak'], 1)

    def test_streak_uses_more_than_one_year_of_history(self):
        today = datetime.now().astimezone().date()
        for offset in range(367):
            day = (today - timedelta(days=offset)).isoformat()
            with patch.object(server, 'daykey', return_value=day):
                server.record_run(1, 'mission', str(offset), 'file-change',
                                  True, True, True, 1, '', 1)
        status = server.get_status()
        self.assertEqual(len(status['days']), 365)
        self.assertEqual(status['streak'], 367)

    def test_backup_and_cli_restore_round_trip(self):
        server.record_run(1, 'mission', 'distinct', 'file-change',
                          True, True, True, 1, 'example', 42)
        source = server.ensure_mission(1)
        source.write_text(HELLO)
        large_file = server.WORKSPACE / 'large.sh'
        large_file.write_bytes(b'x' * (server.MAX_SOURCE + 1))
        large_file.chmod(0o750)
        link = server.WORKSPACE / 'outside'
        link.symlink_to(server.ROOT / 'README.md')
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / 'backup.zip'
            archive.write_bytes(server.backup_zip())
            target = Path(temporary) / 'restored'
            command = [sys.executable, str(server.ROOT / 'backend/server.py'),
                       '--restore', str(archive), '--workspace', str(target)]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((target / source.relative_to(server.WORKSPACE)).read_text(), HELLO)
            self.assertEqual((target / large_file.name).read_bytes(), large_file.read_bytes())
            self.assertEqual((target / large_file.name).stat().st_mode & 0o777, 0o750)
            self.assertFalse((target / link.name).exists())
            with server.database() as original, server.database(
                    target / '.cform/evidence.sqlite3') as restored:
                self.assertEqual(original.execute('SELECT * FROM runs').fetchall(),
                                 restored.execute('SELECT * FROM runs').fetchall())
                self.assertEqual(restored.execute('PRAGMA quick_check').fetchone()[0], 'ok')
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual((target / source.relative_to(server.WORKSPACE)).read_text(), HELLO)

    def test_restore_legacy_evidence_without_policy_version(self):
        server.record_run(1, 'mission', 'old', 'manual', True, True, True, 1, '', 0)
        legacy = io.BytesIO()
        with server.database() as db:
            record = dict(db.execute('SELECT * FROM runs').fetchone())
        record.pop('policy_version')
        with zipfile.ZipFile(legacy, 'w') as package:
            package.writestr('BACKUP_INFO.json', '{"version": 2}')
            package.writestr('evidence.json', json.dumps([record]))
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'restored'
            server.restore(legacy, target, server.init_db, server.database)
            with server.database(target / '.cform/evidence.sqlite3') as db:
                self.assertEqual(db.execute('SELECT policy_version FROM runs').fetchone()[0], 1)

    def test_local_http_routes_without_network_transport(self):
        # Exercise the real HTTP handler over byte streams when loopback is unavailable.
        class Connection:
            def __init__(self, payload):
                self.reader = io.BytesIO(payload)
                self.output = bytearray()

            def makefile(self, *args):
                return self.reader

            def sendall(self, data):
                self.output.extend(data)

        def request(path, token=None, expected=200, origin=None):
            raw = f'GET {path} HTTP/1.0\r\nHost: 127.0.0.1:{server.PORT}\r\n'
            if token is not None:
                raw += f'X-CFORM-Token: {token}\r\n'
            if origin is not None:
                raw += f'Origin: {origin}\r\n'
            connection = Connection((raw + '\r\n').encode())
            server.Handler(connection, ('127.0.0.1', 0), None)
            headers, body = bytes(connection.output).split(b'\r\n\r\n', 1)
            self.assertTrue(headers.startswith(f'HTTP/1.0 {expected}'.encode()), headers)
            if path.startswith('/api/'):
                self.assertIn(b'Cache-Control: no-store', headers)
                self.assertNotIn(server.AUTH.encode(), body)
            return body

        for path in sorted(server.ALLOWED_STATIC):
            self.assertTrue(request(path), path)
        for path in ('/api/bootstrap', '/api/status', '/api/mission', '/api/backup'):
            request(path, expected=403)
            request(path, token='old-launch-token', expected=403)
            request(path, token=server.AUTH, origin='https://example.invalid', expected=403)

        bootstrap = json.loads(request('/api/bootstrap', token=server.AUTH))
        self.assertEqual(len(bootstrap['missions']), 24)
        self.assertNotIn('token', bootstrap)
        self.assertEqual(json.loads(request('/api/status', token=server.AUTH))['verifiedWeeks'], [])
        self.assertEqual(json.loads(request('/api/mission', token=server.AUTH))['week'], 1)
        with zipfile.ZipFile(io.BytesIO(request('/api/backup', token=server.AUTH))) as package:
            self.assertEqual(json.loads(package.read('evidence.json')), [])

        local_server = Mock()
        for token, origin, expected in (
                ('', f'http://127.0.0.1:{server.PORT}', 403),
                (server.AUTH, 'https://example.invalid', 403),
                (server.AUTH, f'http://127.0.0.1:{server.PORT}', 200)):
            raw = (
                f'POST /api/exit HTTP/1.0\r\nHost: 127.0.0.1:{server.PORT}\r\n'
                f'Origin: {origin}\r\nX-CFORM-Token: {token}\r\n'
                'Content-Type: application/json\r\nContent-Length: 2\r\n\r\n{}'
            )
            connection = Connection(raw.encode())
            server.Handler(connection, ('127.0.0.1', 0), local_server)
            self.assertTrue(connection.output.startswith(f'HTTP/1.0 {expected}'.encode()))
            if expected == 403:
                local_server.shutdown.assert_not_called()
        local_server.shutdown.assert_called_once_with()

    def test_restore_rejects_archive_paths(self):
        blob = io.BytesIO()
        with zipfile.ZipFile(blob, 'w') as package:
            package.writestr('BACKUP_INFO.json', json.dumps({'version': 2}))
            package.writestr('evidence.json', '[]')
            package.writestr('workspace/../../escaped', 'must not be created')
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'restored'
            blob.seek(0)
            with self.assertRaisesRegex(ValueError, 'Invalid backup path'):
                server.restore(blob, target, server.init_db, server.database)
            self.assertEqual(list(Path(temporary).iterdir()), [])

    def test_invalid_week_and_unsafe_source(self):
        for value in (True, 0, 25, [], '1'):
            with self.assertRaises(ValueError):
                server.grading(value)
        target = server.ensure_mission(1)
        target.unlink()
        target.symlink_to(server.ROOT / 'README.md')
        with self.assertRaises(ValueError):
            server.grading(1)

    def test_legacy_pass_is_retained_as_history(self):
        with server.database() as db:
            db.execute('INSERT INTO runs (ts, day, week, kind, source_hash, trigger, '
                       'compiled, styled, passed, checks, diagnostics, duration_ms) '
                       "VALUES ('2000-01-01', '2000-01-01', 1, 'mission', 'old', "
                       "'manual', 1, 1, 1, 1, 'old result', 1)")
        status = server.get_status()
        self.assertEqual(status['recent'][0]['policy_version'], 1)
        self.assertEqual(status['recent'][0]['passed'], 1)
        self.assertEqual(status['verifiedWeeks'], [])


if __name__ == '__main__':
    unittest.main()
