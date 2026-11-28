"""Verify workspace defaults used by the clean distribution."""

import errno
import io
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
import server
import runner


class ReleaseTests(unittest.TestCase):
    def test_bundle_defaults_outside_installation_and_preserves_legacy(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            legacy = base / 'install/workspace'
            with patch.object(server, 'LEGACY_WORKSPACE', legacy), patch.object(
                    Path, 'home', return_value=base / 'learner'):
                self.assertEqual(server.default_workspace(),
                                 base / 'learner/C-Foundry-Learning')
                legacy.mkdir(parents=True)
                self.assertEqual(server.default_workspace(), legacy)

    def test_restore_requires_an_explicit_workspace(self):
        with patch.object(sys, 'argv', ['server.py', '--restore', 'backup.zip']):
            errors = io.StringIO()
            with redirect_stderr(errors), self.assertRaises(SystemExit) as failure:
                server.main()
            self.assertEqual(failure.exception.code, 2)
            self.assertIn('--restore requires --workspace', errors.getvalue())

    def test_launch_failure_leaves_a_private_log(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary) / 'state'
            workspace = Path(temporary) / 'learner'
            argv = ['server.py', '--workspace', str(workspace), '--no-browser']
            failure = OSError(errno.EADDRINUSE, 'Address already in use')
            with (
                patch.dict('os.environ', {'XDG_STATE_HOME': str(state)}),
                patch.object(sys, 'argv', argv),
                patch.multiple(server, WORKSPACE=server.WORKSPACE, STATE_DIR=server.STATE_DIR,
                               DB=server.DB),
                patch.object(server, 'serve_app', side_effect=failure),
                redirect_stderr(io.StringIO()),
                self.assertRaises(SystemExit) as exit_status,
            ):
                server.main()
            self.assertEqual(exit_status.exception.code, 1)
            log = state / 'c-foundry' / 'launch.log'
            self.assertIn('bash start.sh --port 8766', log.read_text())
            self.assertEqual(log.stat().st_mode & 0o777, 0o600)
            self.assertFalse(workspace.exists())

    def test_bounded_runner_requests_effective_limits_and_cleanup(self):
        with patch.object(runner.shutil, 'which', side_effect=lambda tool: '/usr/bin/' + tool):
            command, unit = runner.bounded_command(['/usr/bin/true'], Path('/tmp/with space'), 4)
        self.assertIn(f'--unit={unit}', command)
        self.assertIn('--working-directory=/tmp/with space', command)
        self.assertIn('--property=KillMode=control-group', command)
        self.assertIn('--property=MemorySwapMax=0', command)
        self.assertIn(f'--property=MemoryMax={runner.MEMORY_LIMIT}', command)
        self.assertIn(f'--property=TasksMax={runner.TASK_LIMIT}', command)
        self.assertIn('--property=RuntimeMaxSec=6s', command)
        self.assertIn(runner.VERIFY_LIMITS, command)
        client = object()
        with (
            patch.multiple(runner, ACTIVE_UNITS={unit: client}, SHUTTING_DOWN=False),
            patch.object(runner, 'kill_client') as kill,
            patch.object(runner, 'stop_unit') as stop,
        ):
            runner.cancel_active()
            kill.assert_called_once_with(client)
            stop.assert_called_once_with(unit)
            with self.assertRaisesRegex(OSError, 'is stopping'):
                with runner.launch_process(command, unit):
                    self.fail('Started after shutdown')
