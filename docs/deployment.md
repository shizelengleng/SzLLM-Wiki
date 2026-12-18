# 本机部署与环境

安装后试跑一门空课。先导入允许使用的资料，再让宿主按 references/alignment.md 提案。未确认前分批提交和整课发布都应被拒绝。只读旧课无需补填。旧课首次通过新版重发需补齐确认，先备份学科目录。


[返回首页](../README.md) · [学生使用说明](guide.md) · [开发者文档](architecture.md)

以下命令适用于 Windows PowerShell，在同一个窗口按顺序运行。服务仅监听本机 `127.0.0.1`，按单用户使用设计。请勿将端口转发到公网。以下示例使用 Python 3.11+，在 Windows 和 Python 3.14.6 上验证过文本导入和工作台启停。

## Windows 双击启动

安装 Python 3.11 或更新版本，包含 Tcl/Tk，并确保命令行能找到 python 或 py。双击根目录的「启动工作台.cmd」。首次选择包含 workspace.json 的主目录，或选择空目录并填写第一门学科。不要选择学科内的 raw 或 converted。后续双击复用上次选择的工作区和共享服务，浏览器打开学习页。

「工作台管理.cmd」可以重新选择工作区、诊断环境、查看或停止所选工作区的共享服务，停止会影响其中全部学科。先保存草稿并等导入结束。切换工作区不会关闭之前的服务。启动器将路径保存在用户目录 .exam-prep/launcher.json。网页内另行打开的工作区需要在启动器中重新选择。仅启动本机服务，文件转换组件仍按需安装。

## 1. 取得程序

有仓库读取权限时，可用 Git 克隆。也可以下载 ZIP，解压后直接进入包含 `SKILL.md` 和 `scripts` 的目录，跳过下面两行。

```powershell
git clone https://github.com/shizelengleng/SzLLM-Wiki.git
Set-Location SzLLM-Wiki
```

建议把虚拟环境和资料都放在源码目录之外。直接使用解释器路径，无需激活脚本。

```powershell
python --version
$envDir = Join-Path $HOME 'SzLLM-Wiki-venv'
python -m venv "$envDir"
$py = Join-Path $envDir 'Scripts\python.exe'
& $py -X utf8 scripts/exam.py doctor
```

`doctor` 输出解释器、文档组件和外部工具的检测结果。纯文本试跑可以跳过可选依赖。让 Agent 使用同一个 `$py` 对应的绝对路径。新开终端时重新设置 `$envDir`、`$py`、`$root`、`$raw` 和 `$out`。

## 2. 试跑一门新课

使用一个空目录做演示。已有课程可直接指定已有 `raw` 和同级 `converted`，跳到第 3 步，无需重建或重新导入。

```powershell
$root = Join-Path $HOME 'SzLLM-Wiki-示例'
& $py -X utf8 scripts/workspace.py init --root "$root"
$course = & $py -X utf8 scripts/workspace.py create --root "$root" --name 数据结构 | ConvertFrom-Json
$raw = $course.raw
$out = $course.out
$note = Join-Path $raw '笔记.txt'
if (-not (Test-Path -LiteralPath $note)) {
    '栈的特性是后进先出。' | Set-Content -LiteralPath $note -Encoding utf8
}
& $py -X utf8 scripts/exam.py plan --raw "$raw"
& $py -X utf8 scripts/exam.py ingest --raw "$raw"
```

`plan` 中 `.txt` 的 `missing` 应为空，`ingest` 应列出 `笔记.txt`，并生成 `converted/manifest.json`。如果中文路径显示乱码，在当前 PowerShell 窗口执行 `[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)` 后，使用 `scripts/workspace.py current --root "$root"` 重新获取路径。

## 3. 启动与停止

```powershell
& $py -X utf8 scripts/exam.py serve --raw "$raw" --port 0
& $py -X utf8 scripts/exam.py status --raw "$raw"
```

打开输出的 `url`。在地址末尾追加 `import` 检查资料，`settings` 打开设置，`study` 进入学习页。新课还没有知识点时，把实际的 `$raw` 路径交给 Agent，按[使用说明](guide.md)发布第一章。

关闭标签页后服务仍可能运行。先保存草稿，等导入结束后执行以下命令。

```powershell
& $py -X utf8 scripts/exam.py stop --raw "$raw"
& $py -X utf8 scripts/exam.py status --raw "$raw"
```

确认 `running` 为 `false`。仅使用 exam.py 独立启动的单科服务需逐门停止。通过启动器打开的共享工作台在管理菜单中一次停止整个工作区。`--port 0` 在新启动时自动选端口。已有服务会复用原网址。Windows 上若多个学科共用默认端口 50828，可能打开其他课程或收到「服务未确认停止」。此时暂停写入，核对服务进程命令行中的课程路径和 `converted/desk.log`。只关闭已确认属于该课程的服务，再用自动端口启动，不要批量结束 Python 进程。

## 4. 按资料类型补充环境

先在「导入」或「设置」安装缺少的组件，再重新导入。网页安装需要 pip、网络以及与当前解释器匹配的二进制包。组件保存在用户目录 `.exam-prep/<Python 缓存标记>/<组件名>`，同一用户下相同缓存标记的解释器可共用。

| 需求 | 组件或外部工具 |
| --- | --- |
| PDF、DOCX、PPTX、图片 | PyMuPDF、python-docx、python-pptx、Pillow，按格式选用 |
| 老版 Office 文件、扫描识别 | 按检测结果配置外部转换工具、Tesseract 和所需语言包，中文检查 `chi_sim` |
| Wiki 排版、公式 | Mistune、latex2mathml |
| DeepSeek 公开分享页读取 | Playwright 和本机 Edge 或 Chrome |
| 带图解释与网页收录 | 在浏览器加载仓库中的 `connector`，见[配对步骤](../references/connector.md) |

如要一次安装四个文档组件，可执行 `& $py -m pip install -r requirements.txt`。该清单不含表中其余组件。安装失败时核对 `& $py -m pip --version` 和 `doctor` 输出，已发布内容可继续阅读。

## 5. 共享资料、升级与恢复

要引用仓库外的共享讲义，可在工作区中执行以下命令，替换示例路径。随后对目标学科重跑 `plan` 和 `ingest`。

```powershell
& $py -X utf8 scripts/workspace.py link --root "$root" --name 数据结构 --source 'D:\共享讲义' --alias 讲义
```

1. 保存草稿并停止服务。备份整个工作区，包括 `workspace.json`、各学科 `raw` 和 `converted`。原位引用的外部目录另行备份。单科用户备份课程父目录。
2. 更新程序，保留旧版程序和备份。使用原 `raw` 启动，核对课程名、原页、批注、试题、历史作答和问答。扩展目录变化后重新加载并配对。
3. 若校验出现异常，停止服务，将备份恢复到独立目录，用对应版本启动恢复副本。核对外部引用路径。不要同时用两个版本写同一学科。
4. `converted/history/course.previous.json` 只有上一次课程索引，无法单独恢复批注、作答或图片。不要把课程、日志或 `.desk.json` 提交到代码仓库。

## 2026-12-16 候选版进度

[R1 至 R6 测试证据、复审修正和未验范围](rc-2026-12-16.md)

### 发行完整性检查（2026-12-17）

源码构建生成 distribution.sha256.json。解压后在程序目录运行 python -B -X utf8 scripts/integrity.py；ready 代表清单所列文件与打包时相同，source 仅表示源码模式。核心入口在加载业务模块前检查，不在每次网页请求时扫描。课程与插件应放在发行目录之外。校验失败请保留课程，从可信来源重新解压到新目录，不要自行修改校验值。

这是误改检测，不是数字签名，不检测新增文件，也不能对抗检查器和清单同时被替换。包外的 Python、可选组件和系统环境仍需单独检查。备份时保留原压缩包；解压后的发行副本不用于重新打包。

Windows 首次交互启动成功后，启动器使用系统 PowerShell 和 WScript.Shell 在当前用户桌面创建 SzLLM-Wiki.lnk。快捷方式指向程序目录的启动脚本，端口由本机服务动态分配。使用 --root 或 --no-browser 不自动创建快捷方式。删除入口后不会重复添加。若写入失败或移动了程序目录，打开新位置的「工作台管理.cmd」选 5。遇到同名的其他快捷方式，请先改名保留。
