"""Run the public course and its dedicated tunnel together in the foreground."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
CONFIG = Path.home()/'.cloudflared'/'szllm-wiki.yml'
DOMAIN = 'wiki.shizelengleng.site'
PORT = 58119


def main():
    course = Path(os.environ['SZLL_COURSE'])
    deps = PROJECT.parent/'SzLLM-Wiki-previews'/'share-deps'
    if deps.exists():
        sys.path.insert(0, str(deps))
    import waitress
    import share
    tool = shutil.which('cloudflared')
    if not tool:
        raise RuntimeError('未找到 cloudflared，请检查安装。')
    config = CONFIG.read_text('utf-8-sig')
    tunnel = re.search(r'^tunnel: *([a-f0-9-]{36}) *$', config, re.M)
    if (not tunnel or re.findall(r'hostname: *(\S+)', config) != [DOMAIN]
            or re.findall(r'service: *(\S+)', config) != [f'http://127.0.0.1:{PORT}', 'http_status:404']):
        raise RuntimeError('专用隧道配置与分享服务不匹配，已取消。')
    cmd = [tool, 'tunnel', '--config', str(CONFIG)]
    subprocess.run(cmd+['ingress','validate'], check=True)
    with tempfile.TemporaryDirectory(prefix='szll-share-') as base:
        app = share.create(course, base, DOMAIN)
        with app.test_client() as client:
            page = client.get('/study', base_url='https://'+DOMAIN)
            if page.status_code != 200 or '数据结构与算法' not in page.text:
                raise RuntimeError('课程首页检查失败。')
        app.expire(all_visitors=True)
        print('课程、依赖、隧道配置检查通过。')
        if '--check' in sys.argv:
            return
        server = waitress.create_server(app, host='127.0.0.1', port=PORT,
            threads=4, connection_limit=48, max_request_body_size=32000)
        worker = threading.Thread(target=server.run, daemon=True)
        worker.start()
        proc = None
        try:
            print('正在连接公网，出现 Registered tunnel connection 后访问')
            print(f'https://{DOMAIN}/study')
            print('请保留此窗口，按 Ctrl+C 停止分享。')
            proc = subprocess.Popen(cmd+['run',tunnel[1]])
            while worker.is_alive():
                try:
                    code = proc.wait(timeout=60)
                    raise RuntimeError(f'隧道已退出，退出码 {code}')
                except subprocess.TimeoutExpired:
                    app.expire()
            raise RuntimeError('本地服务已停止。')
        finally:
            if proc and proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=10)
            server.close()
            worker.join(timeout=3)
            app.expire(all_visitors=True)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('已停止分享。')
    except ImportError as exc:
        print(exc)
        print(f'请执行 python -m pip install -r "{PROJECT / "requirements-share.txt"}"')
        sys.exit(1)
    except Exception as exc:
        print('启动或运行失败：', exc)
        sys.exit(1)
