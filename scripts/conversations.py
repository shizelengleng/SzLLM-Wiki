"""Course-local pins. Historical turns are read without initiating handoffs."""
import base64, re, secrets, time
import records, deepseek


def request(root, data):
    folder = root / 'conversations'
    op = data.get('op')
    if op == 'preview':
        return deepseek.preview(data.get('source'))
    if op not in ('collect','list', 'new', 'get', 'answer', 'delete'):
        raise ValueError('请刷新页面后使用贴图栏')
    with records.writing(root):
        if op == 'collect':
            return deepseek.collect(folder,data)
        if op == 'list':
            rows = []
            for path in folder.glob('*.json'):
                if not re.fullmatch('[a-f0-9]{32}', path.stem):
                    continue
                try:
                    thread = records.load(path)
                    rows.append(dict(id=path.stem, chat=bool(thread.get('source')), created=thread.get('created') or
                                     thread['turns'][0]['created']))
                except (OSError, ValueError, AttributeError, IndexError, KeyError, TypeError):
                    continue
            return dict(items=sorted(rows, key=lambda row: row['created'], reverse=True))
        key = secrets.token_hex(16) if op == 'new' else data.get('id')
        if not isinstance(key, str) or not re.fullmatch('[a-f0-9]{32}', key):
            raise ValueError('无效的贴图编号')
        path = folder / (key + '.json')
        image = path.with_suffix('.png')
        if op == 'new':
            encoded = data.get('png')
            if not isinstance(encoded, str):
                raise ValueError('请选择图片')
            png = base64.b64decode(encoded, validate=True)
            if not png.startswith(b'\x89PNG\r\n\x1a\n') or len(png) > 4194304:
                raise ValueError('请使用 4 MB 以内的 PNG 图片')
            folder.mkdir(exist_ok=True, parents=True)
            image.write_bytes(png)
            try:
                records.write(path, dict(id=key, created=time.time(), turns=[]))
            except OSError:
                image.unlink(missing_ok=True)
                raise
            return dict(id=key)
        thread = records.load(path)
        if op == 'get':
            pin=thread.get('pin','')
            if thread.get('source') and isinstance(pin,str) and re.fullmatch('[a-f0-9]{32}',pin):
                image=folder/(pin+'.png')
            return dict(turns=thread['turns'], source=thread.get('source',''),
                        png=base64.b64encode(image.read_bytes()).decode() if image.is_file() else '')
        if op == 'delete':
            image.unlink(missing_ok=True)
            path.unlink()
        else:
            answer = data.get('answer')
            if not isinstance(answer, str) or not 1 <= len(answer.strip()) <= 32000:
                raise ValueError('请填写 1 至 32000 字的回复')
            thread['turns'].append(dict(created=time.time(), question='', answer=answer.strip(), route='web'))
            records.write(path, thread)
        return dict(ok=True)
