"""Detect distribution drift. This is not a signature or a security sandbox."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'distribution.sha256.json'
PACKAGED = False


def verify(root=ROOT, packaged=PACKAGED):
    manifest = root / MANIFEST
    if not packaged and not manifest.exists():
        return {'status': 'source', 'verified': False}
    bad = []
    try:
        hashes = json.loads(manifest.read_text('utf8'))
        names = (root / 'release-files.txt').read_text('utf-8-sig').splitlines()
        if not isinstance(hashes, dict) or sorted(hashes) != names or 'scripts/integrity.py' not in names:
            raise ValueError('invalid file list')
    except (ValueError, OSError):
        return {'status': 'blocked', 'verified': False, 'code': 'INVALID_RELEASE_MANIFEST'}
    for name in names:
        try:
            path = (root / name).resolve(strict=True)
            if path.relative_to(root).as_posix() != name or not path.is_file():
                raise ValueError(name)
            with path.open('rb') as stream:
                if hashlib.file_digest(stream, 'sha256').hexdigest() != hashes[name]:
                    bad.append(name)
        except (OSError, ValueError, RuntimeError):
            bad.append(name)
    if bad:
        return {'status': 'blocked', 'verified': False, 'code': 'RELEASE_DRIFT', 'files': bad}
    return {'status': 'ready', 'verified': True, 'checked': len(names)}


def guard():
    report = verify()
    if report['status'] == 'blocked':
        report['next_action'] = '停止写入，重新解压可信发行包到新目录，保留课程目录。'
        raise SystemExit(json.dumps(report, ensure_ascii=False))
    return report


if __name__ == '__main__':
    print(json.dumps(guard(), ensure_ascii=False))
