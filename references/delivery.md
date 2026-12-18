## 教学页与分组测评

新建知识页前读 [教材式样章](../examples/binary-bounds.md) 与 [审稿规则](wiki.md)。定义可直接从术语和必要条件写起，过程类可从具体任务引入。二级标题标明知识对象与性质或操作，三级标题说明特定条件、推导或分支。数字、人物、临时变量留在例题中，保留正式术语中的数字。目录单独读得懂，正文换一组数据仍能推算。讲评指出学生推理中第一个有证据的偏差，用中间结果帮助复核。

### 完整构建验收

先读 audit 的 delivery。structure_ok 只看结构。blocked 按 blockers 处理，继续其他章节。needs_teaching_review 表示程序检查无阻塞，仍需教学抽查。顶层 ok 仅表明程序检查通过。服务另查实际页面与健康状态。

- mapping 中 mapped_questions 是蓝图直接登记，review_only 是只由现行复审定位，unresolved 才是两者都没有覆盖的题。用 missing_preview 的题号进入 chapter_review，按正文小节核实。勿为追加题改写学生确认的蓝图。unmapped_questions 保留旧口径。
- 每章按 samples 抽查。先独立解题，再看解析，核对考查角度、错误选项、定义条件和例题中间步骤。重复角度、缺少出链只作线索。拓展页可以无题。发现问题沿用章节审稿的 revise，修订后再提交复验。报告列出页名、题号、依据和遗留，无法核验的保持待审。
- independent_prose.rechecks 对照上一次返修发现、两版指纹与本次处理。指纹包含样章与术语，变化本身不能证明已修复。独立身份以宿主执行记录为据。

分批入库用 check。整课交付另运行 `python -X utf8 scripts/agent.py audit --out "OUT"`。逐项查看 issues。每页检查分节和来源，重点页另查三道基础题。原题、改编题和自适应加练单列。旧题缺 angle 时可按题号在课程 question_angles 中补记，沿用已发布题目版本。

运行 `python -B -X utf8 scripts/wiki_plan.py report --out "OUT"`，查看 reverse.review 与 unavailable。逐项回看原页，区分遗漏、引用缺失和有理由的跳过。仅“第N页”定位会自动匹配逐页豁免，其他格式人工核查。ok 只说明目录登记检查结果。再按资料小节逐条核对 Wiki 落点，注明跳过或同源的依据。单独读目录，换数据复算例题，遮住答案解题，再逐项检查干扰项。保留尚未覆盖的小节、待核对原题与资料冲突。只有逐项核对完才能报告全资料覆盖。样例取自已验证的完整专题，清除私人路径、作答和批注，模拟讲评明确标注。

新建知识页显式填写 focus。普通页填 false，按需出题。旧页缺少标记时沿用重点页审查。重点页填 true，至少准备三道不同角度的 AI 题，原题和改编题另计。资料不足时先补充可靠来源并报告缺口。新题填写 angle 说明考查点。每道题独立解答，选择题验证干扰项，填空核对单位和等价写法。保留已作答题目的编号与版本。

收到 level 为自适应、count 为 3 的 generate 任务时，读取同一次 claim 返回的 student_state、attempts 和 existing。结合错答和提示使用情况，选择三种不同角度。独立答对较多时增加迁移题。一次填完 file 中三个对象，逐题复算后执行一次 apply。普通单题和验证题仍用原接口。用户要求连续陪练时，按 references/advanced.md 处理队列。

为操作过程添加分步图解时，阅读 docs/figures.md。按知识点 ID 保存到 OUT/figures，校对每一步与正文的输入、下标和结论。

### 词条速览与正文同步交付

创建或修订 Wiki 时，Agent 为每个知识点同时维护 preview。definition 用教材式完整句界定概念，condition 说明性质成立的条件、操作约定或适用边界，example 给出带推演结果的具体例子。aliases 是 2 至 40 字的无歧义术语数组，可为空。保留 summary 和速查 card，各自独立。以当前正文和核过的资料为准，禁止截取开头或沿用旧版 version_body 充当定义。例子为自拟时不要标为原文。

复核 links 目标与关系，优先排列有助于理解的前三项。依据沿用词条 evidence，逐条核对版本和定位，只有一个来源时如实保留。浏览时仅本地渲染。冲突别名不自动链接，课程 wiki/terms.json 中的有效人工指定优先。交付前逐项核对预览覆盖、原页可达性及题目版本，缺项须说明。旧课程兼容摘要模式。

交付前运行 python -B -X utf8 scripts/editorial.py --out "OUT"，加 --topic 编号可查看单页标题和题号。inventory 是资料目录登记；blueprint 是已确认目录的章节、标题、至少一处共同来源页以及显式小节与题号核对。任一为 null 代表未核验。逐项解释 gaps、unplanned 与未关联题，不用标题数量证明已覆盖。分批期间允许有缺口，整课有缺口不可宣告完成。

## 从题目反查知识分点

盲解时先运行 `python -B -X utf8 scripts/editorial.py --out "OUT" --topic 页编号 --question 题号 --blind`。只看题面，缺图或条件不足则记录缺口。写下自己的答案和推理，再追加 --reveal --revision "返回的指纹"。版本变化时重新解题。已读过答案的审稿人只能报告自查。独立盲解只给未接触答案的审稿人发送题面，遵循已获授权的复审范围。

定位正文时将 --blind 换为 --section "小节原名"，去掉 --revision。该视图含正文，可能泄露答案。首次审稿或无法判断时读 examples/editorial-contrasts.md。

逐对记录页号、小节、题号、revision、判断、支撑句或缺口、建议。区分直接支持、部分支持、错节、正文缺条件、答案待修、资料不足。多分点题分别说明贡献；未核实不记通过。只读审查不得改课或写学习记录。分批交付报告抽查范围，不以结构计数代替审稿。

整章审稿、批量返修或换宿主接续审稿时，按 references/chapter-review.md 操作。无章节的旧页以课程标题为章名；只读验收不提交审稿结果。

检查 audit 的 quality.review 和 multi_choice。对照确认的预计与实际题型数量，说明偏差。多选题按选项数分组看答案组合，再跨组检查是否总能排除末项。调整后同步核对答案、提示与解析，保留有自然顺序的选项。

交付时核对 audit.prose.chapters、question_reviews 和 quality.review。逐章列明正文已审、待审、过期与待修数，分开报告题目审稿进度。没有样章或仍有未核实页时说明局限。结构 ok 不能代替内容验收。

对照 audit.question_types 的 published、mapping 与第三轮提案，分题源列计划和实际数量。pending 单列，missing_originals 包含缺标签的待核对题，不重复加总。按卷回看原始题号与大题标题，解释拆题、改编和题型差异。

查看 audit.question_types.provenance，按原题和改编分别核对出处与提供者。provenance_gaps 含待核对题，provenance_preview 给出前五处缺项。仅凭证据补录，保留未知项。

用 question_types.originals_by_source 按资料核对已发布原题、待核对题与补充出处。未出现的文件也要逐份检查。对照原始题号另列跳过项和原因，不从入库数量推断全覆盖。分列 answer_sources、candidate_groups、sample_check 和 question_reviews。检查提示已说明后继续其他工作。

验收前读 references/course-checks.md，核实 audit.course_checks 的遗漏、跳过、未盘点资料和分歧。章节抽查包含已绑定的样章。分列未审、变更、返修和通过，不能将保存成功当作审稿通过。
