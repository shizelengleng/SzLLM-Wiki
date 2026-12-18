## 首次整理

临时脚本统一放在工作区的 `_build/<学科目录名>/`，按用途复用。保留恢复所需的脚本与输入说明。禁止用辅助脚本直接改课程数据。audit 的 build_files 分列旧目录和本学科目录顶层 Python 文件数，旧文件仅报告，不自动移动或清理。


先查 alignment.py handoff。confirmed 是当前资料版本已确认的偏好，previous_versions 只表示有历史记录。资料变化后先对照历史与当前范围说明差异，不代替学生重新确认。missing_preview 只列前八个未匹配标题，按 status 的蓝图核实章节、已有正文和草稿。同名或改名需人工核实，禁止凭标题直接覆盖。若 awaiting_student 为真，展示已保存的本轮提案并等学生回复，不自动重提。仅导入时只执行下方 1、2。目录和样章按 references/curriculum.md 办理。只有 stage=ready 才可进入正式写稿、认领与提交。

已导入资料的课程在交接或中断后先运行 `python -X utf8 scripts/agent.py builds --out "OUT"`。按 references/wiki.md 处理知识页和试卷的状态。主动换宿主时先保存草稿，再运行 `python -X utf8 scripts/agent.py release-build --out "OUT" --id 编号 --lease 认领码`。答疑和讲评使用references/tutor.md 的 queue。

## 导入与盘点

1. 运行 `python -X utf8 scripts/exam.py plan --raw "RAW"` 查看文件类型。需要组件时运行 `python -X utf8 scripts/exam.py serve --raw "RAW" --port 0`，打开返回网址的 /import 页面按需安装。运行 `python -X utf8 scripts/exam.py ingest --raw "RAW"`。读取 OUT/manifest.json，出错文件留待重试。
2. 用 `python -X utf8 scripts/exam.py read --raw "RAW" --source "相对文件名" --number 1` 读取内容，按需要改编号。图表查看 preview。选定知识点并核对资料。

## 三轮确认后

先核对现有进度，完成的课程不要自动重建。每章对照确认的样章，动笔时读 references/editorial.md，涉及题目读 references/questions.md。发布前按 references/wiki.md 检查术语、链接和预览摘要，保留已有映射。整合已有课程按 references/setup.md 的升级说明保留历史。

每章提交后按 references/chapter-review.md 对照正文和题目，按已确认的 review_mode 处理独立复审。整课发布时先逐章检查草稿，发布后复核实际版本。先修共性问题再扩写。交付时读 references/delivery.md，分列结构结果、未核实范围和实际审稿进度。

按已确认的目录分章编写，不再重复询问。按 references/wiki.md 的资料核对记录执行 sync、record、confirm、report。交付前执行 agent.py check，未核对小节单列。

3. 用 `python -X utf8 scripts/agent.py prepare --out "OUT" --source "相对文件名" --page 1` 创建一份草稿。先读 references/wiki.md；出题另读 references/questions.md。按知识点核对多份资料，填写正文和可用的配套题。默认将 question 置为 null，批量填写 questions。先保留原题，再按覆盖缺口补充改编或生成题。没有可靠答案的原题保留题干并标记 pending。仅发布知识点时 questions 留空。
4. 对试卷或习题册，另用 `python -X utf8 scripts/agent.py paper --out "OUT" --source "相对文件名"`，按原卷顺序填写返回的草稿，分批检查题号和跨页题。Wiki 和试卷草稿都通过 `python -X utf8 scripts/agent.py commit --out "OUT" --file "草稿路径" --lease "返回的lease" --revision "返回的revision"` 提交。核对 added、pending 和 issues。ready 仅表示结构检查通过，样章与原页仍需人工核对。续租和接管见 references/wiki.md。不要整本覆盖 course.json。
5. 运行 `python -X utf8 scripts/exam.py serve --raw "RAW" --port 0`，打开返回网址的 /study。预览期间保持服务运行。

范围确认后、认领草稿前按 references/course-checks.md 独立盘点原题和资料分歧，分批保存。prepare 返回已确认样章、术语决定和未决项。样章先发布，随后分章对照。
