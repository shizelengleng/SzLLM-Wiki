## 首次进入、换机或接手：先检查，再写入

### Windows 桌面优先

用户要求桌面版或已在桌面安装目录的 skill 中时，使用 %LOCALAPPDATA%\Programs\SzLLM-Wiki-Desktop（自定义安装以实际位置为准）。未安装时从 https://github.com/shizelengleng/SzLLM-Wiki/releases/tag/v1.1.1 下载 SzLLM-Wiki-Desktop-x64.exe 和 SHA256SUMS.txt，用 Get-FileHash -Algorithm SHA256 比对同名条目，缺失或不符立即停止。安装前退出旧版，禁止覆盖工作区。已有安装不自动降级。

切到安装目录的 skill，用上一级 python\python.exe -Es 代替下文 python，无需枚举系统解释器。检查完整性后从安装根目录运行 Start.cmd，已有窗口则复用。首次让用户选工作区，通过 Ctrl+Shift+A 核对当前课程任务。只要求启动时到此结束。建课时分轮确认，发布后保存输入再 Ctrl+R，核对课程与答疑面板。不要重建网页快捷方式，也不要另起网页服务。启动失败先报告具体原因。

### 通用检查

使用可信 Python 3.11+ 运行 `python -B -X utf8 scripts/integrity.py`。发行版须返回 verified=true；source 表示开发源码，不能视为已验证发行版。缺少检查器、清单异常或文件改变时，停止写入并报告，禁止 Agent 重算清单、自行修补或覆盖原课程。

选定解释器后、导入前必跑 `python -B -X utf8 scripts/exam.py preflight --raw "RAW" --out "OUT"`。blocked 停止写入，partial 先说明不可处理的格式或组件，ready 仅表示环境初查通过。不要把环境检查当作课程验收。

1. 仅使用可信的 Python 3.11+。Windows 用 py -0p 和 where.exe python 列候选；用选定解释器的绝对路径运行 python -B -X utf8 scripts/exam.py doctor，后续命令保持一致。记录解释器路径及版本，不沿用其他机器的盘符、端口或安装假设。无可用解释器则停止并说明所需环境。
2. 先核实用户指定的资料目录存在可读、输出不覆盖原件。用 exam.py plan --raw "RAW" 核对实际缺件与不支持的格式；新学科关联后再检查一次。缺件先比较已有可信环境，再征得同意按需安装。告知受影响的资料，禁止把跳过的文件算作已完成。
3. 受管课程启动前运行 scripts/hub.py status --root "ROOT"，独立目录运行 exam.py status --raw "RAW"。核对 /health、返回的学科 URL 和实际课程，再跨一次宿主操作复查。若反复掉线、出现重复实例或程序异常，停止重试，报告环境、失败步骤与脱敏日志。禁止自行改源码、另建代理或守护、写入登录自启、修改全局环境或结束其他进程。课程保存与服务可用分别报告。

## 多学科工作区

用户指定主目录后，用 `python -X utf8 scripts/workspace.py init --root "ROOT"` 初始化。后续命令均带 `--root "ROOT"`，保留该目录，旧单科 RAW 也可独立使用。

- `list` 查看学科，`current` 恢复上次选择，`create --name "学科"` 新建，`switch --name "学科"` 切换。使用返回 JSON 的 raw 和 out，禁止猜测上次会话的目录。
- `copy --name "学科" --source "文件或文件夹"` 复制原件，不覆盖同名项。`link --name "学科" --source "外部目录" --alias "讲义"` 保留原位，多次运行可添加多个目录。每次添加后对该学科 RAW 运行 plan 和 ingest。引用资料按 manifest 的完整 source 读取，如 `@讲义/第一章.pdf`。外部目录离线时保留原索引。
- `serve --name "学科"` 返回带学科编号的学习页地址。工作区共用一个端口，保留 /s/编号/ 前缀，禁止拼接根路径 /study。受管课程优先使用 scripts/hub.py status --root "ROOT" 检查；stop 会关闭整个空间，不得用来退出单门课。下文 exam.py status 仅适用于独立 RAW；导入页使用返回的学科地址，将末尾 study 替换为 import。

## 工作台与升级

设置中的三套布局按学科保存。用户要求添加个性化卡片时，阅读 references/workbench.md，在学科 OUT/modules 中写入 JSON 并让用户选择开启。控制台只加载卡片数据。课程整合之前先读取最新 course.json。新题、试卷和待核对题使用 prepare 或 paper 与 commit 追加。整课发布时保留已有知识点编号、已答题目版本、已生成题目和试卷索引。冲突时核对最新课程并合并草稿。升级和备份步骤见 README.md。

Windows 首次交互启动会配置桌面入口。自动化测试用 --root 或 --no-browser，避免写入桌面。用户需要修复入口时，在正式安装目录执行 python -X utf8 scripts/launcher.py shortcut。日常阅读和练习不需要 Agent。

