![SzLLM-Wiki · 你的学期，写成自己的手札](docs/showcase/cover.png)

# <img src="connector/icon128.png" width="56" alt=""> SzLLM-Wiki

SzLLM-Wiki 是面向大学生的轻量复习工作台。宿主 Agent 将课件、笔记和往年试卷整理成带出处的知识页和配套题库。读到疑惑处，你可以回看原页、截图提问，或就地做一道练习。课程和学习记录保存在本地，离开 Agent 后仍可阅读、答题和按计划复习。

[页面示例](docs/showcase.md) · [使用说明](docs/guide.md) · [部署与环境](docs/deployment.md) · [技术文档](docs/architecture.md) · [Agent 入口](SKILL.md) · [MIT 许可证](LICENSE)

## 工作台预览

下图来自 [v1.1.0-rc.1 候选版](https://github.com/shizelengleng/SzLLM-Wiki/releases/tag/v1.1.0-rc.1)。示例课程用一份 PDF 讲义、一份 Word 笔记和一份 PPTX 练习，演示同一知识点的多份资料如何汇入一页 Wiki。

![二叉树的中序遍历知识页，左侧为知识点目录，右侧为页内导航](docs/showcase/wiki.png)

**为什么先访问 G？** 把树形图贴到侧栏，翻页时仍能对照。需要外部答疑时，可自行选择把图片交给 DeepSeek 网页版。回复可以保存到本地，再关联到这节 Wiki。

![本地工作台的分步图解与贴图答疑侧栏](docs/showcase/ask.png)

[查看资料导入、动态图解、答疑记录和配套练习 →](docs/showcase.md)

## 一门课的复习流程

![从资料整理、原页阅读到五题练习和三题测评](docs/figures/workflow.svg)

## 分步图解

在 Wiki 正文下方逐步查看指针、访问次序和中间结果。支持前进、回退和重置。二叉树提供四种遍历次序，图搜索可切换 DFS 与 BFS。

[六份图解示例](examples/figures) · [图解数据格式](docs/figures.md)

## 技术架构

![本地文件转换、宿主 Agent、课程发布与学习记录](docs/figures/architecture.svg)

## 第一次使用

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
