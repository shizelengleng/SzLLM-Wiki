![SzLLM-Wiki · 你的学期，写成自己的手札](docs/showcase/cover.png)

https://github.com/user-attachments/assets/bf4c84c7-dd99-4e6e-9fc6-d79baf49b968

[下载原片 · 56 秒 · 1080p MP4](https://github.com/shizelengleng/SzLLM-Wiki/releases/download/v1.1.0/SzLLM-Wiki-Orbit-v2.mp4)　跟着小黄书探索分步图解、截图答疑和多学科工作台。


**[下载 Windows x64 桌面版 v1.1.1](https://github.com/shizelengleng/SzLLM-Wiki/releases/download/v1.1.1/SzLLM-Wiki-Desktop-x64.exe)** · [校验文件与更新说明](https://github.com/shizelengleng/SzLLM-Wiki/releases/tag/v1.1.1) · [桌面操作手册](windows/Desktop.md)

先退出旧版，运行安装程序，再打开 **SzLLM-Wiki Desktop**。自带 Python 和 Electron。首次选择含 workspace.json 的工作区，或选一个空目录并关联资料。课程请放在安装目录外。

### 一句话开启桌面版

把下面这句话发给能操作本机文件的 Agent，可把资料路径附在末尾。

> 请在 Windows x64 上打开 SzLLM-Wiki Desktop，已安装就复用 %LOCALAPPDATA%\Programs\SzLLM-Wiki-Desktop 下的 Start.cmd，未安装请从 https://github.com/shizelengleng/SzLLM-Wiki/releases/tag/v1.1.1 获取桌面安装包并对照 SHA256SUMS.txt 验证后安装，读取安装目录下 skill/SKILL.md，用内置 Python 核验环境，等我选好工作区后按需分轮确认资料范围、Wiki 样章和题型样题，完成后在桌面版刷新验收。

桌面端基于 [LearnHarness](https://github.com/amosblomqvist/learnharness) 改编，见 [AGPL-3.0 许可](windows/desktop/LICENSE) 和[构建说明](windows/BUILD.md)。独立 Skill 保留 MIT 许可。

**浏览器版** · [Windows 程序包](https://github.com/shizelengleng/SzLLM-Wiki/releases/download/v1.1.0/SzLLM-Wiki-v1.1.0-Windows.zip) · [数据结构与算法课程包](https://github.com/shizelengleng/SzLLM-Wiki/releases/download/v1.1.0/SzLLM-Wiki-Data-Structures-v1.1.0.zip) · [更新及升级说明](CHANGELOG.md)

安装 Python 3.11+ 后分别解压两个包，双击程序目录的「启动工作台.cmd」，选择课程包中含 workspace.json 的目录即可试用。也可以选择空目录创建自己的课程。

首次在 Windows 双击启动成功后，程序会创建带项目图标的 **SzLLM-Wiki** 桌面快捷方式。以后直接双击即可启动或复用本机服务，在默认浏览器阅读和练习，无需 Agent 在线。移动程序目录后，在新目录打开「工作台管理.cmd」选 5 修复入口。

首次建课请让 Agent 先展示资料偏好表，等你确认后再给出课程蓝图与样章、题型与样题。每轮都能修改或暂缓。参见[建课流程](docs/guide.md)。


# <img src="connector/icon128.png" width="56" alt=""> SzLLM-Wiki

SzLLM-Wiki 是面向大学生、与 Agent 协作的本地学习工作台。宿主 Agent 将课件、笔记和往年试卷整理成带出处的知识页和配套题库。读到疑惑处，你可以回看原页、截图提问，或就地做一道练习。课程和学习记录保存在本地，离开 Agent 后仍可阅读、答题和按计划复习。

[产品形态与版本计划](docs/product.md) · [页面示例](docs/showcase.md) · [使用说明](docs/guide.md) · [部署与环境](docs/deployment.md) · [技术文档](docs/architecture.md) · [Agent 入口](SKILL.md) · [MIT 许可证](LICENSE)

## 工作台预览

下图来自 [v1.1.0-rc.1 候选版](https://github.com/shizelengleng/SzLLM-Wiki/releases/tag/v1.1.0-rc.1)。示例课程用一份 PDF 讲义、一份 Word 笔记和一份 PPTX 练习，演示同一知识点的多份资料如何汇入一页 Wiki。

![二叉树的中序遍历知识页，左侧为知识点目录，右侧为页内导航](docs/showcase/wiki.png)

**为什么先访问 G？** 把树形图贴到侧栏，翻页时仍能对照。需要外部答疑时，可自行选择把图片交给 DeepSeek 网页版。回复可以保存到本地，再关联到这节 Wiki。

![本地工作台的分步图解与贴图答疑侧栏](docs/showcase/ask.png)

[查看资料导入、动态图解、答疑记录和配套练习 →](docs/showcase.md)

## 一门课的复习流程

![从资料整理、原页阅读到三题练习和三题测评](docs/figures/workflow.svg)

## 分步图解

在 Wiki 正文下方逐步查看指针、访问次序和中间结果。支持前进、回退和重置。二叉树提供四种遍历次序，图搜索可切换 DFS 与 BFS。

[六份图解示例](examples/figures) · [图解数据格式](docs/figures.md)

## 技术架构

![本地文件转换、宿主 Agent、课程发布与学习记录](docs/figures/architecture.svg)

## 浏览器版首次使用

准备 Python 3.11 或更高版本，把一门课的资料放进独立的 `raw` 文件夹。用能读写本地文件、执行命令的 Agent 打开项目根目录，将下面这段话发给它。请换成自己的路径。

> 请读取 SKILL.md，整理 `D:\课程\数据结构\raw`。先检查缺少哪些组件，再从第一章开始，结合讲义和试卷建立 Wiki。保留出处，把原题和补充题分别标明，缺答案的原题留待核对。发布后用 `--port 0` 启动工作台，告诉我网址和本次入库结果。

已有课程可以直接在项目根目录运行以下命令，打开返回的网址。

```powershell
python -X utf8 scripts/exam.py serve --raw "D:\课程\数据结构\raw" --port 0
```

首次部署或想先用一份笔记试跑，请看[部署指南](docs/deployment.md)。

## 可以独立使用哪些功能？

| 使用环境 | 可以做的事 |
| --- | --- |
| 本机工作台 | 阅读已发布的 Wiki、查看原页、写批注、练习已有题目、查看复习记录 |
| 宿主 Agent | 对照多份资料整理知识、拆分试卷、补题、讲评和复盘 |
| 可选的 DeepSeek 网页与扩展 | 带图打开解释小窗、收录问答、同步当前对话 |

SzLLM-Wiki 1.0 使用本地文件保存课程，无需安装 Obsidian、数据库服务或本地语言模型。基础使用无需 API 密钥。宿主 Agent 和外部答疑服务可能处理你交给它们的内容。

## 更新和数据保留

先保存草稿、停止各学科服务，备份整个工作区和外部引用资料。更新程序后用原 `raw` 启动，核对 Wiki、批注和作答记录。遇到冲突，先让 Agent 运行 `check`，保留原课程和草稿。完整恢复步骤见[部署与恢复](docs/deployment.md)。

## 开发与许可

在仓库根目录运行 `python -X utf8 -m unittest discover -s tests`。扩展工作台可从[示例卡片](examples/weekly-review.json)开始。

项目代码采用 [MIT 许可证](LICENSE)。第三方依赖各自保留原许可证。导入的教材、试卷和个人学习记录不在项目授权范围内。

## 建课模块与编辑决策

见[编写决策与验收](docs/wiki-decisions.md)。建课时按 alignment.py status 返回的 read_next 读取当前阶段；awaiting_student 为真时等学生确认。
