from pathlib import Path
import shutil,sys,subprocess,zipfile,tempfile
base=Path(__file__).resolve().parent
src=base.parent
import argparse, hashlib, importlib.util
parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,default=base/'dist')
args=parser.parse_args()
root=args.output.resolve()
root.mkdir(parents=True,exist_ok=True)
stage=tempfile.TemporaryDirectory(dir=root)
dest=Path(stage.name)/'win64'
if sys.version_info[:2]!=(3,14):raise SystemExit('Run with py -3.14')
def tree(a,b):
    shutil.copytree(a,b,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc','*.pyo','test','tests','site-packages','idlelib'))
def copy(a,b):
    b.parent.mkdir(exist_ok=True,parents=True)
    shutil.copy2(a,b)
tree(base/'runtime/bin',dest/'runtime/bin')
py=Path(sys.base_prefix)
out=dest/'python'
def bundle_python():
    for name in ('Lib','DLLs','tcl'):tree(py/name,out/name)
    for name in ('python.exe','pythonw.exe','python3.dll','python314.dll','vcruntime140.dll','vcruntime140_1.dll'):copy(py/name,out/name)
    for module,dist in [('pymupdf','pymupdf'),('PIL','pillow'),('pptx','python_pptx'),('docx','python_docx'),('typing_extensions','typing_extensions'),('xlsxwriter','xlsxwriter'),('lxml','lxml')]:
        spec=importlib.util.find_spec(module)
        if not spec:raise RuntimeError('Missing dependency: '+module)
        item=Path(spec.origin)
        if spec.submodule_search_locations:item=item.parent
        packages=out/'Lib/site-packages'
        (tree if item.is_dir() else copy)(item,packages/item.name)
        for meta in item.parent.glob(dist+'-*.dist-info'):tree(meta,packages/meta.name)
    fitz=Path(importlib.util.find_spec('pymupdf').origin).parent.parent/'fitz'
    if fitz.is_dir():tree(fitz,out/'Lib/site-packages/fitz')
    copy(py/'LICENSE.txt',out/'LICENSE.txt')
bundle_python()
with tempfile.TemporaryDirectory() as tmp:
    archive=Path(tmp)/'skill.zip'
    subprocess.run([sys.executable,str(src/'scripts/build_release.py'),str(archive)],check=True)
    zipfile.ZipFile(archive).extractall(dest/'skill')
subprocess.run(['node',str(base/'desktop/electron/build-reader.cjs')],check=True)
for file in ('plugins/flashcards/src/scheduler.cjs','components/question-layout.ts','components/sidebar.tsx','components/side-thread-float.ts','components/selection-text.ts','components/anchored-popup-placement.ts','src/core/citations.ts','src/core/side-chat.ts','src/core/random-id.ts','src/core/native-messages.ts'):
    copy(base/'desktop'/file,dest/'desktop'/file)
for name in ('cards.cjs','cards-ui.js','thread-memory.cjs','recent-context.cjs','answer-provider.cjs','codebuddy.cjs','source-window.cjs','source-reader.cjs','library-ui.js','qa-window.cjs','pin-view.cjs','pin-base.js','qa-bridge.cjs','lh-side.cjs','study-threads.cjs','thread-ui.js','reader-base.cjs','desktop-shell.js','desktop-theme.cjs','appearance-ui.js','controls-base.js','build-reader.cjs','wiki.cjs','wiki-reader.cjs','wiki-panel.cjs','wiki-controls.cjs','workspace.cjs','course-bridge.py','study-mcp.py','context-menu.cjs','right-panel-layout-codec.cjs','dev-server-readiness.cjs'):
    copy(base/'desktop/electron'/name,dest/'desktop/electron'/name)
for name in ('desktop/LICENSE','Start.cmd','Desktop.md'):copy(base/name,dest/name)
subprocess.run([str(out/'python.exe'),'-Es','-B','-X','utf8',str(dest/'skill/scripts/integrity.py')],check=True)
with (dest.parent/'uninstall.nsh').open('w',encoding='utf-8-sig') as f:
    for item in sorted(dest.rglob('*'),reverse=True):
        op='RMDir' if item.is_dir() else 'Delete'
        print(op+' "$INSTDIR\\'+str(item.relative_to(dest)).replace('$','$$')+'"',file=f)

subprocess.run([str(out/'python.exe'),'-I','-B','-c','import pymupdf,PIL.Image,pptx,docx,lxml.etree,xlsxwriter,typing_extensions'],check=True)
with (dest.parent/'files.sha256').open('w',encoding='utf8') as f:
    for item in sorted(dest.rglob('*')):
        if item.is_file():
            with item.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
            print(digest,item.relative_to(dest).as_posix(),sep='  ',file=f)
# Only compile removal commands from a trusted prior build, never from the installation.
prior=base/'dist/uninstall.nsh'
current=set((dest.parent/'uninstall.nsh').read_text(encoding='utf-8-sig').splitlines())
with (dest.parent/'obsolete.nsh').open('w',encoding='utf-8-sig') as f:
    if prior.exists():
        for line in prior.read_text(encoding='utf-8-sig').splitlines():
            if line not in current:print(line,file=f)
previous=root/'win64.previous'
target=root/'win64'
if target.exists():
    if not (root/'uninstall.nsh').is_file() or previous.exists():
        raise SystemExit('Choose a fresh --output or archive the previous build first')
    target.rename(previous)
try:dest.rename(target)
except OSError:
    if previous.exists():previous.rename(target)
    raise
for name in ('uninstall.nsh','files.sha256','obsolete.nsh'):(dest.parent/name).replace(root/name)
stage.cleanup()
