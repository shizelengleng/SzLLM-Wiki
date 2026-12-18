"""Local Windows launcher. Remember a workspace, never a port or a course token."""
import argparse
from pathlib import Path
import sys
import webbrowser

if __name__ == '__main__':
    import integrity
    integrity.guard()

import desk
import hub
import records
import workspace


def select(root, name=''):
    root = root.expanduser().resolve()
    if not (root/'workspace.json').is_file():
        if not name:
            raise ValueError('首次创建工作区需要填写学科名称。')
        if root.exists() and any(root.iterdir()):
            raise ValueError('请选已有工作区主目录，或为新工作区选择空文件夹。')
        workspace.check(name)
        workspace.run(root,'init')
    if name:
        workspace.run(root,'create',name)
    state = workspace.config(root)
    active = state['active']
    if not active:
        raise ValueError('工作区还没有学科，请重新选择目录并填写学科名。')
    folder = workspace.subject(root,active)
    if not all(p.is_dir() for p in (folder/'raw',folder/'converted')) or not (folder/'subject.json').is_file():
        raise ValueError('上次学科目录不完整，请检查文件夹或重新选择学科。')
    return root,folder


def control(root, action):
    root,folder=select(root)
    url=hub.control(root,action,folder.name)['study_url']
    return url.rsplit('/',1)[0]+'/'+desk.appearance.startup(root) if url else None


def choose():
    import tkinter as tk
    from tkinter import filedialog
    window=tk.Tk()
    window.withdraw()
    try:
        chosen=filedialog.askdirectory(title='选择 SzLLM-Wiki 工作区主目录',mustexist=True)
    finally:
        window.destroy()
    if not chosen:return None
    root=Path(chosen)
    active=workspace.config(root)['active'] if (root/'workspace.json').is_file() else ''
    name='' if active else input('第一门学科的名称（留空取消）　').strip()
    if not active and not name:return None
    return select(root,name)[0]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',nargs='?',default='serve',choices=['serve','choose','doctor','status','stop'])
    parser.add_argument('--root',type=Path)
    parser.add_argument('--no-browser',action='store_true')
    args=parser.parse_args()
    if args.action=='doctor':
        import exam
        print('Python',sys.executable)
        print('可选组件显示 null 时，仍可阅读已有课程。')
        exam.doctor()
        return
    pref=Path.home()/'.exam-prep'/'launcher.json'
    root=args.root
    if root is None and args.action!='choose' and pref.exists():
        root=Path(records.load(pref)['root'])
    if root is None:
        if args.action in ('stop','status'):
            raise ValueError('尚未选择工作区。')
        root=choose()
        if root is None:return
    root,folder=select(root)
    print('当前学科',folder.name,'　主目录',root)
    action='serve' if args.action=='choose' else args.action
    url=control(root,action)
    if action=='serve':
        if args.root is None:records.write(pref,dict(root=str(root)))
        print(url)
        if not args.no_browser and not webbrowser.open(url):
            raise ValueError('浏览器未能自动打开，请复制上方网址。')
    elif action=='stop' and url:
        raise ValueError('服务尚未停止，请保存学习进度后重试。')
    else:print(url or '本地服务未运行')


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,ImportError,RuntimeError,TypeError) as exc:
        sys.exit('无法完成操作。请检查工作区目录或重新选择。'+str(exc))
