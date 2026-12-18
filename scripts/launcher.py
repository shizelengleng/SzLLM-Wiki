"""Local Windows launcher. Remember a workspace, never a port or a course token."""
import argparse
import os
import subprocess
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
    if action=='stop':
        return hub.control(root,'stop')['url']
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


def shortcut(desktop=None):
    base=Path(__file__).resolve().parents[1]
    target=(base/'启动工作台.cmd').resolve(strict=True)
    icon=(base/'图标'/'SzLLM-Wiki.ico').resolve(strict=True)
    script="""
    $ErrorActionPreference='Stop'
    $dir=$env:SZ_DESKTOP
    if (!$dir) { $dir=[Environment]::GetFolderPath('DesktopDirectory') }
    $path=Join-Path $dir 'SzLLM-Wiki.lnk'
    $shell=New-Object -ComObject WScript.Shell
    $link=$shell.CreateShortcut($path)
    $mark='SzLLM-Wiki local workspace'
    if ((Test-Path -LiteralPath $path) -and $link.Description -ne $mark) { exit 2 }
    $link.TargetPath=$env:SZ_CMD
    $link.Arguments=''
    $link.WorkingDirectory=Split-Path -LiteralPath $env:SZ_CMD
    $link.Description=$mark
    $link.IconLocation=$env:SZ_ICON+',0'
    $link.Save()
    """
    try:
        result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],
            env=dict(os.environ,SZ_DESKTOP=str(desktop or ''),SZ_CMD=str(target),SZ_ICON=str(icon)),
            timeout=15,capture_output=True)
    except subprocess.TimeoutExpired as exc:
        raise ValueError('创建快捷方式超时。') from exc
    if result.returncode==2:
        raise ValueError('桌面已有同名快捷方式，请先将它改名。')
    if result.returncode:
        raise ValueError('无法写入桌面，请检查 PowerShell 和桌面权限。')


def remember(pref,root,interactive):
    state=records.load(pref) if pref.exists() else {}
    state['root']=str(root)
    if interactive and not state.get('desktop_configured'):
        try:
            shortcut()
        except (OSError,ValueError) as exc:
            print(exc,'可用工作台管理修复桌面入口。')
        else:
            state['desktop_configured']=True
    records.write(pref,state)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',nargs='?',default='serve',choices=['serve','choose','shortcut','doctor','status','stop'])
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
    if args.action=='shortcut':
        shortcut()
        if pref.exists():
            records.write(pref,dict(records.load(pref),desktop_configured=True))
        print('桌面入口已更新。')
        return
    root=args.root
    if root is None and args.action!='choose' and pref.exists():
        root=Path(records.load(pref)['root'])
    if root is None:
        if args.action in ('stop','status'):
            raise ValueError('尚未选择工作区。')
        root=choose()
        if root is None:return
    if args.action!='stop':
        root,folder=select(root)
        print('当前学科',folder.name,'　主目录',root)
    action='serve' if args.action=='choose' else args.action
    url=control(root,action)
    if action=='serve':
        if args.root is None:remember(pref,root,not args.no_browser)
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
