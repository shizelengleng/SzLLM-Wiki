"""Build and verify a deterministic Windows source distribution."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LIST = 'release-files.txt'


def build(dest):
    names = (ROOT / LIST).read_text('utf-8-sig').splitlines()
    if names != sorted(set(names)) or LIST not in names:
        raise ValueError('清单须排序、去重并包含自身')
    required = {'scripts/integrity.py', 'scripts/launcher.py', 'scripts/desk.py',
                'scripts/hub.py', 'scripts/workspace.py', 'SKILL.md'}
    if required.difference(names):
        raise ValueError('缺少发行入口：' + ', '.join(sorted(required.difference(names))))
    hashes = {}
    manifest = 'distribution.sha256.json'
    with zipfile.ZipFile(dest, 'x') as z:
        for name in names:
            path = ROOT / name
            if path.resolve(strict=True).relative_to(ROOT).as_posix() != name:
                raise ValueError(name)
            data = path.read_bytes()
            if name == 'scripts/integrity.py':
                if data.count(b'PACKAGED = False') != 1:
                    raise ValueError('请使用源码目录构建')
                data = data.replace(b'PACKAGED = False', b'PACKAGED = True')
            hashes[name] = hashlib.sha256(data).hexdigest()
            z.writestr(zipfile.ZipInfo(name), data, zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo(manifest), json.dumps(hashes, sort_keys=True), zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(dest) as z:
        if z.namelist() != names + [manifest] or z.testzip():
            raise ValueError('归档校验失败')
    with Path(dest).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


if __name__ == '__main__':
    print(build(sys.argv[1]))
