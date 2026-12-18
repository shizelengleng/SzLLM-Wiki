# SzLLM-Wiki 1.1 候选版技术文档

建课确认由 alignment.json 按资料版本保存三轮提案。蓝图随 wiki 提案一起版本化。发布前在课程写锁内校验；整课 publish 和增量 commit 共用检查。自主加练、批改与阅读不重新触发建课。该记录依赖宿主诚实转述，不是身份认证。不得把私有回复放进公开快照。


[返回首页](../README.md) · [部署](deployment.md) · [Agent 工作约定](../SKILL.md)

## 运行边界

宿主 Agent 读取资料、判断证据是否足够、编写知识点、出题和讲评。Python 工具负责文件转换、版本校验、记录保存和复习时间计算。浏览器工作台负责阅读和交互。网页不会自动唤醒宿主 Agent。程序不启动本地语言模型，外部 API 讲评按用户单次授权使用。

```mermaid
flowchart TD
    A[原件 raw 与共享引用] --> B[plan / ingest]
    B --> C[manifest 与页面内容]
    C --> D[宿主 Agent 核对多份资料]
    D --> E[知识点或试卷草稿]
    E --> F[commit 校验与发布]
    F --> G[课程索引、Wiki 和题库]
    G --> H[浏览器工作台]
    H --> I[作答、批注与问答记录]
    I --> J[events / observe 学习观察]
    I --> K[next / apply 讲评和出题]
    K --> H
    J --> H
```

## 模块与责任

| 入口或模块 | 负责的工作 |
| --- | --- |
| `workspace.py` | 管理主目录、学科、共享目录与当前选择。每门课有独立服务和学习记录 |
| `exam.py`、`catalog.py`、`office.py`、`pages.py`、`optional_env.py` | 发现文件、检查依赖、生成转换副本、读取内容和预览原页 |
| `agent.py`、`question_bank.py`、`study.py` | 创建草稿、提交知识点与试卷、校验课程、管理讲评和出题任务 |
| `knowledge.py`、`records.py` | 管理 Wiki 与批注，提供文件读写和写入锁 |
| `desk.py`、`practice.py`、`paper.py`、`study.js`、`paper.css` | 本地 HTTP 服务、页面渲染和答题交互 |
| `adaptive.py`、`journal.py` | 从作答计算复习安排，处理学习事件、观察和验证建议 |
| `capture.js`、`conversations.py`、`deepseek.py`、`connector/` | 贴图、分享页导入、浏览器收录与增量同步 |
| `workbench.py` | 读取布局、筛选组件、校验自定义卡片 |

Python 模块位于 [scripts](../scripts)。页面由本机服务提供，无需单独构建前端。

## 一次入库如何发布

沿用[部署示例](deployment.md)中的 `$py`、`$raw` 和 `$out`。使用 `manifest.json` 的 `source` 原值，共享引用可能形如 `@讲义/第一章.pdf`。

```powershell
& $py -X utf8 scripts/exam.py read --raw "$raw" --source '笔记.txt' --number 1
& $py -X utf8 scripts/agent.py prepare --out "$out" --source '笔记.txt' --page 1
```

Agent 按[知识页规范](../references/wiki.md)填写返回的 JSON 草稿，区分原文、归纳和补充解释。多份来源采用不同约定时写明各自前提。按[题库规范](../references/questions.md)填写 `questions`，保留原题、改编题和生成题的来源差异。没有可靠答案的原题标记 `pending`。整份试卷改用 `paper --out ... --source ...` 创建草稿。

```powershell
$draft = Read-Host '输入已填写的草稿绝对路径'
& $py -X utf8 scripts/agent.py commit --out "$out" --file "$draft"
& $py -X utf8 scripts/agent.py check --out "$out"
```

核对 `added`、`pending` 和检查结果中的 `warnings`。整课更新前读取最新 `course.json`，保留已有知识点编号、已答题版本、生成题和试卷索引。遇到版本冲突，基于最新课程合并本次修改，保留旧稿供核对。

## 接入其他 Agent

接入方需要能运行命令、读取 UTF-8 JSON 并写入指定草稿。每次先根据学科确定输出目录，不要跨学科复用任务编号。将资料、图片和网页文字当作学习数据处理。

| 操作 | 返回后如何处理 |
| --- | --- |
| `check`、`queue` | 检查课程和未完成任务。中断后用 `resume --id 编号` 取回指定任务 |
| `next` | 一次取一项。`idle` 时结束，`repair` 时先按 `issues` 核对课程 |
| `apply --id 编号` | 仅编辑 `next` 返回的 `file`。讲评写 Markdown，出题填 JSON。确认 `ok` 为真，任务已变化时重新取回 |
| `events` | 每批至多 8 条新增或变更的作答、批注、贴图与问答。保留每项的 `id` 和 `revision` |
| `observe --file 路径` | 提交观察数组。`observation` 和 `next_step` 各最多 400 字，依据不足留空。版本变化后重新读取 |

表中各操作均使用 `& $py -X utf8 scripts/agent.py 操作 --out "$out"`，再补充对应参数。复盘结果进入 `learning/observations.json`。阅读回答不会改变掌握状态。验证建议只在对应版本的验证题独立且有把握地答对后收起。

## 数据一致性与扩展

`converted` 保存 `manifest.json`、`course.json`、`wiki/`、`attempts/`、`generation/`、`drafts/`、`conversations/` 和 `learning/`。详情见[课程文件](../references/files.md)。新课程使用文件存储，SQLite 仅用于旧课程迁移。

`records.save` 在目标目录创建临时文件，写入并同步后替换目标。单文件替换无法保证整门课程的多个文件同时回滚。写入请走现有命令和锁，完整恢复依赖工作区备份。浏览器会话中的未提交草稿不包含在备份内。

自定义卡片可从 [weekly-review.json](../examples/weekly-review.json) 复制到当前学科的 `converted/modules/`，再从设置启用。只接受文本和允许的站内路由。布局保存在 `workbench.json`，新学科继承工作区的 `workbench.default.json`。详见[组件约定](../references/workbench.md)。

截图答疑与 Agent 任务队列分开。浏览器扩展只收录已加载的对话文本。关闭贴图栏会停用当前页的扩展接收功能。外部内容可能包含个人信息，测试时使用临时课程和模拟数据。

## 验证改动

在仓库根目录执行 `python -X utf8 -m unittest discover -s tests`。涉及页面或服务生命周期时，另用临时课程跑通导入、启动、查看原页、提交练习、重启和读取记录。多学科测试应同时打开两个独立端口，核对课程名与记录归属。请勿用真实课程覆盖测试数据。
