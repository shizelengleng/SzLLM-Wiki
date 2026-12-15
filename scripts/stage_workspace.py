"""Stage a verified workspace copy without switching the active desk."""
import argparse
import hashlib
import shutil
import tempfile
from pathlib import Path

import records
import study
import workspace


def inventory(root):
    files = {}
    def walk(folder):
        for path in folder.iterdir():
            if path.is_symlink() or path.resolve() != path:
                raise ValueError(f'发现重定向路径 {path}')
            if path.is_dir():
                walk(path)
                continue
            if path.name == '.writing' or (path.parent.name == 'converted' and path.name in {'.desk.json', 'desk.log'}):
                continue
            with path.open('rb') as stream:
                files[path.relative_to(root)] = hashlib.file_digest(stream, 'sha256').hexdigest()
    walk(root)
    return files


def stage(source, destination, purpose='review'):
    source = Path(source).resolve(strict=True)
    destination = Path(destination).resolve()
    if destination.exists() or destination.is_relative_to(source):
        raise ValueError('需要独立且尚不存在的目标目录')
    if purpose not in ('review','personal','demo','test'):
        raise ValueError('未知工作区用途')
    state = workspace.config(source)
    before = inventory(source)
    with tempfile.TemporaryDirectory(dir=destination.parent) as scratch:
        target = Path(scratch).resolve() / 'workspace'
        for path in source.rglob('*'):
            if path.is_dir():
                (target / path.relative_to(source)).mkdir(parents=True, exist_ok=True)
        for name in before:
            shutil.copyfile(source / name, target / name)
        if inventory(target) != before or inventory(source) != before:
            raise ValueError('迁移期间文件发生变化，请重新核对')
        for name in workspace.names(target):
            subject = workspace.subject(target, name)
            out = subject / 'converted'
            if (out / 'course.json').exists():
                manifest = records.load(out / 'manifest.json')
                study.validate(study.load(out / 'course.json'), manifest)
                for entry in manifest:
                    original = workspace.original(subject / 'raw', entry)
                    with original.open('rb') as stream:
                        if hashlib.file_digest(stream,'sha256').hexdigest() != entry['sha256']:
                            raise ValueError(f'原件已变化 {original.name}')
        records.write(target / 'workspace.json', dict(state, purpose=purpose))
        target.rename(destination)
    return len(before)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('destination')
    parser.add_argument('--purpose', default='review')
    args = parser.parse_args()
    print(stage(args.source, args.destination, args.purpose))
