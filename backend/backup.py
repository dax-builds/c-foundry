"""Portable local workspace archives, including restoration of existing v2 ZIPs."""

import json
from pathlib import Path, PurePosixPath
import stat
import tempfile
import zipfile

MAX_ARCHIVE_BYTES = 128 * 1024 * 1024


def restore(archive, destination, init_database, connect):
    """Restore into a new workspace without overwriting existing files."""
    destination = Path(destination)
    with tempfile.TemporaryDirectory(prefix='.cform-restore-', dir=destination.parent) as temp:
        stage = Path(temp) / 'workspace'
        stage.mkdir()
        with zipfile.ZipFile(archive) as package:
            entries = package.infolist()
            names = {entry.filename for entry in entries}
            if len(names) != len(entries):
                raise ValueError('Duplicate backup entry')
            if sum(entry.file_size for entry in entries) > MAX_ARCHIVE_BYTES:
                raise ValueError('Uncompressed backup exceeds 128 MiB')
            info = json.loads(package.read('BACKUP_INFO.json'))
            if not isinstance(info, dict) or info.get('version') != 2:
                raise ValueError('Unsupported backup version')
            history = json.loads(package.read('evidence.json'))
            if not isinstance(history, list):
                raise ValueError('Invalid evidence history')
            for entry in entries:
                if entry.filename in ('BACKUP_INFO.json', 'evidence.json'):
                    continue
                name = PurePosixPath(entry.filename)
                parts = name.parts
                if (len(parts) < 2 or parts[0] != 'workspace'
                        or '..' in parts or '.cform' in parts
                        or name.as_posix() != entry.filename or '\\' in entry.filename
                        or stat.S_ISLNK(entry.external_attr >> 16)):
                    raise ValueError(f'Invalid backup path {entry.filename!r}')
                file = stage.joinpath(*parts[1:])
                file.parent.mkdir(parents=True, exist_ok=True)
                with file.open('xb') as output, package.open(entry) as source:
                    while chunk := source.read(65536):
                        output.write(chunk)
                if mode := (entry.external_attr >> 16) & 0o777:
                    file.chmod(mode)
        db_path = stage / '.cform' / 'evidence.sqlite3'
        init_database(db_path)
        with connect(db_path) as db:
            columns = list(db.execute('PRAGMA table_info(runs)'))
            fields = ', '.join(row[1] for row in columns)
            placeholders = ', '.join('?' for _ in columns)
            sql = f'INSERT INTO runs ({fields}) VALUES ({placeholders})'
            for record in history:
                if not isinstance(record, dict):
                    raise ValueError('Invalid evidence record')
                values = []
                for _, field, data_type, *_ in columns:
                    value = record.get(field, 1 if field == 'policy_version' else None)
                    expected = int if data_type == 'INTEGER' else str
                    if type(value) is not expected:
                        raise ValueError(f'Invalid evidence field {field}')
                    values.append(value)
                db.execute(sql, values)

        destination.mkdir()
        try:
            stage.rename(destination)
        except OSError:
            destination.rmdir()
            raise
