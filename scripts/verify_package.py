#!/usr/bin/env python3
"""Create a ZIP from a prepared submission directory and verify every entry."""

import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile


def digest(stream):
    h = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b''):
        h.update(chunk)
    return h.hexdigest()


def file_digest(path):
    with path.open('rb') as stream:
        return digest(stream)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True, help='Prepared submission directory')
    parser.add_argument('--zip', dest='archive', type=Path, required=True)
    parser.add_argument('--overwrite', action='store_true')
    opts = parser.parse_args()
    source = opts.source.resolve(strict=True)
    archive = opts.archive.resolve()
    if not source.is_dir():
        parser.error('--source must be a directory')
    if archive.is_relative_to(source):
        parser.error('ZIP must be outside the submission directory')
    if archive.exists() and not opts.overwrite:
        parser.error('ZIP exists; choose another path or pass --overwrite')
    if archive.exists() and not archive.is_file():
        parser.error('ZIP target is not a file')
    paths = sorted(source.rglob('*'))
    if any(p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()) for p in paths):
        parser.error('Submission must not contain symbolic links or junctions')
    files = [p for p in paths if p.is_file() and p != source / 'SHA256SUMS.txt']
    if not files:
        parser.error('Submission directory has no files')
    hashes = {p.relative_to(source).as_posix(): file_digest(p) for p in files}
    manifest = source / 'SHA256SUMS.txt'
    manifest.write_text(''.join(f'{value}  {name}\n' for name, value in hashes.items()), encoding='utf-8')
    files.append(manifest)
    expected = {source.name + '/' + p.relative_to(source).as_posix(): file_digest(p) for p in files}
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='network-zip-', dir=archive.parent) as tmp:
        draft = Path(tmp) / 'submission.zip'
        with zipfile.ZipFile(draft, 'w', zipfile.ZIP_DEFLATED, compresslevel=7) as z:
            for p in files:
                z.write(p, source.name + '/' + p.relative_to(source).as_posix())
        with zipfile.ZipFile(draft) as z:
            if set(z.namelist()) != set(expected) or len(z.namelist()) != len(expected):
                raise RuntimeError('ZIP entry list mismatch')
            bad = z.testzip()
            if bad is not None:
                raise RuntimeError(f'ZIP CRC failure: {bad}')
            for name, value in expected.items():
                with z.open(name) as stream:
                    if digest(stream) != value:
                        raise RuntimeError(f'ZIP content differs: {name}')
        for p in files:
            name = source.name + '/' + p.relative_to(source).as_posix()
            if file_digest(p) != expected[name]:
                raise RuntimeError(f'Source changed during packaging: {p}')
        if archive.exists() and not opts.overwrite:
            raise FileExistsError(f'ZIP appeared during packaging: {archive}')
        draft.replace(archive)
    print(json.dumps({'zip': str(archive), 'file_count': len(files),
                      'bytes': archive.stat().st_size, 'sha256': file_digest(archive),
                      'crc_verified': True, 'file_hashes_verified': len(files)}, indent=2))


if __name__ == '__main__':
    main()
