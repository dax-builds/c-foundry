"""Run assessment tools with bounded output and a private Linux namespace."""

import os
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from contextlib import contextmanager

LOG_LIMIT = 17000
FILE_LIMIT = 16 * 1024 * 1024


MEMORY_LIMIT = 768 * 1024 * 1024
TASK_LIMIT = 32
ACTIVE_LOCK = threading.Lock()
ACTIVE_UNITS = {}
SHUTTING_DOWN = False

# This trusted check runs inside the transient service before any learner code.
# Some hosts accept unit properties without exposing both controllers.
VERIFY_LIMITS = """
import os
import sys
from pathlib import Path

try:
    group = next(line[3:] for line in Path('/proc/self/cgroup').read_text().splitlines()
                 if line.startswith('0::'))
    root = Path('/sys/fs/cgroup') / group.lstrip('/')
    for name, expected in (('memory.max', sys.argv[1]), ('pids.max', sys.argv[2]),
                           ('memory.swap.max', '0')):
        if (root / name).read_text().strip() != expected:
            raise ValueError(f'{name} was not applied')
except (OSError, StopIteration, ValueError) as exc:
    sys.exit(f'Assessment sandbox unavailable: resource controls: {exc}')
os.execv(sys.argv[3], sys.argv[3:])
"""


def bounded_command(command, cwd, timeout):
    systemd = shutil.which('systemd-run')
    if not systemd or not shutil.which('systemctl'):
        raise OSError('Assessment sandbox unavailable: systemd user services are required')
    unit = f'c-foundry-{secrets.token_hex(12)}.service'
    args = [systemd, '--user', '--wait', '--pipe', '--quiet', '--collect',
            '--expand-environment=no', f'--unit={unit}', f'--working-directory={cwd}',
            '--property=Type=exec', '--property=KillMode=control-group',
            f'--property=MemoryMax={MEMORY_LIMIT}', '--property=MemorySwapMax=0',
            f'--property=TasksMax={TASK_LIMIT}', '--property=OOMPolicy=kill',
            f'--property=RuntimeMaxSec={timeout + 2}s',
            '--property=TimeoutStopSec=1s', '--', sys.executable, '-I', '-c', VERIFY_LIMITS,
            str(MEMORY_LIMIT), str(TASK_LIMIT)]
    return [*args, *command], unit


def stop_unit(unit):
    if unit is None:
        return
    try:
        subprocess.run(['systemctl', '--user', 'stop', unit], timeout=2,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=False)
    except (OSError, subprocess.TimeoutExpired):
        # systemd still owns the unit's independent runtime and stop deadlines.
        pass


def kill_client(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def cancel_active():
    global SHUTTING_DOWN
    with ACTIVE_LOCK:
        SHUTTING_DOWN = True
        units = list(ACTIVE_UNITS.items())
    for unit, client in units:
        kill_client(client)
        stop_unit(unit)


@contextmanager
def launch_process(launch, unit, **kwargs):
    with ACTIVE_LOCK:
        if SHUTTING_DOWN:
            raise OSError('Assessment sandbox unavailable: C Foundry is stopping')
        process = subprocess.Popen(launch, start_new_session=True, **kwargs)
        if unit:
            ACTIVE_UNITS[unit] = process
    try:
        with process:
            yield process
    finally:
        if unit:
            with ACTIVE_LOCK:
                ACTIVE_UNITS.pop(unit, None)


def isolated_command(command, cwd, compiler):
    bwrap = shutil.which('bwrap')
    if not bwrap or not shutil.which('prlimit'):
        raise OSError('Assessment needs bubblewrap and prlimit.')
    args = [bwrap, '--unshare-all', '--unshare-user', '--disable-userns', '--die-with-parent', '--new-session',
            '--clearenv', '--setenv', 'PATH', '/usr/bin:/bin',
            '--setenv', 'LC_ALL', 'C', '--setenv', 'TMPDIR', '/tmp',
            '--setenv', 'ASAN_OPTIONS', 'detect_leaks=1:halt_on_error=1',
            '--setenv', 'UBSAN_OPTIONS', 'halt_on_error=1',
            '--ro-bind', '/usr', '/usr']
    for path in ('/bin', '/lib', '/lib64'):
        if os.path.islink(path):
            args.extend(('--symlink', os.readlink(path), path))
        elif os.path.isdir(path):
            args.extend(('--ro-bind', path, path))
    args.extend(('--dev', '/dev', '--proc', '/proc', '--size', str(FILE_LIMIT), '--tmpfs', '/tmp',
                 '--bind' if compiler else '--ro-bind', str(cwd), '/work',
                 '--chdir', '/work', '--'))
    return [*args, *command]


def run_limited(command, *, cwd, timeout=8, input_bytes=None, compiler=False):
    try:
        isolated = isolated_command(command, cwd, compiler)
        limits = [shutil.which('prlimit'), f'--cpu={timeout}:{timeout + 1}', '--core=0',
                  f'--fsize={FILE_LIMIT}', '--nofile=64', '--']
        launch, unit = bounded_command([*limits, *isolated], cwd, timeout)
        with tempfile.TemporaryFile() as log, tempfile.TemporaryFile() as errors:
            with launch_process(launch, unit, cwd=cwd, stdin=subprocess.PIPE,
                                stdout=log, stderr=errors) as process:
                timed_out = False
                try:
                    process.communicate(input_bytes, timeout=timeout + 1 if unit else timeout)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    kill_client(process)
                    stop_unit(unit)
                    process.wait()
                except BaseException:
                    kill_client(process)
                    stop_unit(unit)
                    raise
                log.seek(0)
                errors.seek(0)
                stdout = log.read(LOG_LIMIT + 1)
                stderr = errors.read(LOG_LIMIT + 1)
                data = stdout + stderr
                output = data[:LOG_LIMIT].decode('utf-8', 'replace')
                if len(data) > LOG_LIMIT:
                    return 125, output + '\nOutput limit exceeded.', timed_out
                if timed_out:
                    return 124, output + '\nTime limit exceeded.', True
                status = process.returncode
                if status and stderr.startswith((b'bwrap:', b'Failed to ',
                                                 b'Failed:', b'Could not ')):
                    output = 'Assessment sandbox unavailable.\n' + output
                if not (compiler or status) and stderr:
                    return 1, output + '\nUnexpected standard error output.', False
                return status, output, False
    except OSError as exc:
        return 127, str(exc), False
