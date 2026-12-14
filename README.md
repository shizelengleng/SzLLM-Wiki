# StudyWiki 1.0.0

StudyWiki 是供宿主 Agent 使用的期末复习 Skill。程序和课程分开保存。已有课程沿用原来的 raw 与 converted，无需重新入库。

## 开始使用

将压缩包解压到固定目录。将 exam-prep 文件夹交给支持本地文件及命令执行的 Agent，指定课程 raw 文件夹，请它按 SKILL.md 导入资料、整理 Wiki 并发布练习。首次使用需要 Python 3.11 或更高版本。PDF、Word、课件、图片和分享页读取组件可以在设置中按需安装。旧版 Office 和扫描识别可能还需外部转换工具。

已发布的课程可在 exam-prep 目录独立启动。把示例路径换成课程资料夹。

```powershell
python -X utf8 scripts/exam.py serve --raw "D:\课程\数据结构\raw"
```

打开命令返回的网址。进入「设置 → 我的工作台」选择布局。在浏览器里练题、查看原页、写笔记和复习已有内容时，无需启动模型。语义拆题、Wiki 整理、主观讲评和学习复盘需要宿主 Agent 主动处理。题目和待核对试卷的操作见 references/questions.md。

## 更新和数据保留

1. 提交或另存重要草稿。停止旧服务，备份整个课程文件夹。共享资料若保存在其他目录，请单独备份。
2. 使用新版本程序启动原来的 raw。新旧版本不要同时写同一学科。已有 Connector 0.8.3 可以继续使用，保留原浏览器扩展目录。DeepSeek 小窗只在选择带图打开后向官网附图，发送前请检查图片和文字。使用说明见 references/connector.md。
3. 确认 Wiki、练习、答疑和作答记录可读。遇到资料版本冲突时，先让 Agent 运行 check 并核对原件。不要通过重新生成整门课程处理冲突。
4. 如果升级后需要整体回退，停止服务并在独立位置恢复先前备份，再从恢复目录启动。history/course.previous.json 仅保存最近一次变更前的课程索引，可用于比对。它不含全部 Wiki、批注、作答和图片，无法替代整门课程备份。

## 开发和验收

```powershell
python -X utf8 -m unittest discover -s tests
```

基础工作台配置、可选 JSON 卡片和会话草稿的规则见 references/workbench.md。软件不启动本地语言模型。通过扩展同步或分享导入的外部回答仅供学习参考。
