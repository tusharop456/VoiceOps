import csv
import subprocess
import sys
import zipfile
from pathlib import Path


def extract(archive, destination):
    """Validate every member before extraction; never overwrite supplied files."""
    root = Path(destination).resolve()
    with zipfile.ZipFile(archive) as z:
        if sum(i.file_size for i in z.infolist()) > 100_000_000:
            raise ValueError('Archive exceeds dataset size limit')
        for i in z.infolist():
            p = (root / i.filename).resolve()
            if ('\\' in i.filename or ':' in i.filename or not p.is_relative_to(root)
                    or (i.external_attr >> 16) & 0o170000 == 0o120000):
                raise ValueError('Unsafe archive member')
            if p.exists() and not i.is_dir():
                raise ValueError('Destination already contains files; refusing overwrite')
        z.extractall(root)


def rows(root, relative):
    with (Path(root) / relative).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def validate(root):
    script = Path(root) / 'validate_dataset.py'
    if not script.is_file():
        raise RuntimeError('Dataset missing. Run extract or set DATASET_DIR.')
    return subprocess.run([sys.executable, str(script.resolve())], cwd=root, check=True)
