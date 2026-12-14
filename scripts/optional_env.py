from pathlib import Path
import sys, subprocess, shutil, importlib.util

BASE = Path.home()/'.exam-prep'/sys.implementation.cache_tag
GROUPS = {'word':('Word 文档','docx','python-docx==1.2.0'), 'pdf':('PDF 读取','pymupdf','PyMuPDF==1.28.2'), 'slides':('PPTX 课件','pptx','python-pptx==1.0.2'), 'image':('图片与多页扫描','PIL','Pillow==12.3.0')}

GROUPS.update(share=('DeepSeek 分享读取','playwright','playwright==1.65.3'),markdown=('Wiki 排版','mistune','mistune==3.3.3'),math=('数学公式','latex2mathml','latex2mathml==3.81.1'))

def activate():
    for key in GROUPS:
        folder=str(BASE/key)
        if Path(folder).is_dir() and folder not in sys.path:
            sys.path.insert(0,folder)


def available(key):
    activate()
    return importlib.util.find_spec(GROUPS[key][1]) is not None


def install(key):
    if available(key):
        return
    subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check','--only-binary=:all:','--target',str(BASE/key),GROUPS[key][2]],check=True,timeout=300,capture_output=True)
    activate()

activate()
