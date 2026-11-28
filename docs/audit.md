# 技能库评审记录

## Gemini 4 Carbon

评审时间：2026-11-28

### 总体结论

仓库整体结构已经比较成熟：近期提交（`725c28c`、`2666435`）已经完成了科学技能触发范围收窄与首轮 `references/` 拆分，并配有 7 个场景的对照评测器（`evaluate/run.py`）。

在此基础上，**提示词仍有约 25%–35% 的高收益压缩空间（高频层可省约 20–28 KB）**。压缩优先级应按**实际进入上下文的频率**排序：

1. **常驻层（每轮必进上下文，优先级最高）**：10 个技能的 frontmatter `description`（合计约 3.5 KB）+ `science-coding/AGENTS.md`（4.4 KB）+ 触发范围近乎全覆盖的 `right-sized-work`（11.5 KB）。这里每省 1 个字节，每一轮对话都会受益。
2. **触发层（命中技能时整篇加载）**：10 个 `SKILL.md` 正文合计约 **79.4 KB（12,253 词）**，其中 `task-orchestrator` 单篇占 **24.2 KB（4,005 词）**，是正文瘦身的首要目标。
3. **按需层（仅在命中细分问题时单篇读取）**：`design-guidelines` 与 `docs-style` 的 `references/`、`assets/` 合计约 **101 KB**，但单次只读 1–2 篇，**压缩收益最低，不必优先改动**。

目前 `evaluate/results/` 中只有场景 01 跑过一次单组真实模型（`nu4lqo4q`，无对照组），其余 3 份记录均为离线自检或手工验证。建议压缩前后都用 `evaluate/run.py` 跑对照基线核验，不预先假设删减必然无损。

### 一、提示词压缩方案（按上下文收益排序）

下表基于当前仓库文件的实测体积（`wc -c` / `wc -w`）估算：

| 梯队 | 目标文件 | 当前体积 | 预估可省 | 核心压缩手段 |
| :--- | :--- | ---: | ---: | :--- |
| **1（常驻）** | 10 个 `SKILL.md` 的 `description` | ~3.5 KB | ~1.2 KB | 只留触发条件，删掉效果宣传句、书名作者名和正文操作指令 |
| **1（常驻）** | `science-coding/AGENTS.md` | 4.4 KB (584 词) | ~1.4 KB | §5 编排细则压成一行指针；配合 `docs/plan.md` 第 1 项与子技能去重 |
| **1（准常驻）** | `right-sized-work/SKILL.md` | 11.5 KB (1,861 词) | ~4–9.6 KB | 删背景段与末尾重复 Checklist，外移 §10 编排节；实测能否用 `portable.md`（1.9 KB）替代 |
| **2（触发）** | `task-orchestrator/SKILL.md` | 24.2 KB (4,005 词) | ~7–8 KB | 外移 §4 多平台与异构模型说明、§5 `verify.sh` 异常分支细节；合并顶部 Non-negotiable 与 §6/§8 重复项；收紧 Layer 1 八步文案 |
| **2（触发）** | `design-guidelines/SKILL.md` | 8.6 KB (1,295 词) | ~2.5 KB | 删出版信息、章节号、Index 表的 `Source` 列及末尾指向纸质原书的延伸阅读 |
| **2（触发）** | `docs-style/SKILL.md` | 6.5 KB (832 词) | ~1.5 KB | 合并 `Workflow` 与末尾 `Linter` 两处重复的 `lint_docs.py` 调用说明 |
| **2（触发）** | `create-commit/SKILL.md` | 6.1 KB (1,034 词) | ~1.6 KB | 收紧 `Confirmation flow` 中反复重申“把草稿完整放进提问框”的 5 条规则 |
| **2（触发）** | `ocean-code-idioms/SKILL.md` | 5.2 KB (693 词) | ~1.0 KB | 8 行 Fortran 空循环示例改为一句话；LaTeX 公式改为纯文本符号 |

#### 各目标具体改法与不可压边界

1. **常驻 `description` 瘦身**
   - `skills/design-guidelines/SKILL.md:3` 单条描述超过 500 字节，包含两位作者名及 `"Before changing layout... open the reference named in the index"`。具体操作步骤放回正文即可，`description` 只保留触发场景。
   - 4 个科学技能的 `description` 均带有 `"Eliminates junk backup files..."`、`"Prevents hallucinated scope..."`、`"Replaces bloated unit test suites..."` 等效果描述，对路由判断没有增量信息，只保留适用语言与触发条件即可。

2. **`science-coding/AGENTS.md` 与科学守卫去重**
   - `science-coding/AGENTS.md:33-36`（§5 Coexistence，约 1.1 KB）大半篇幅在说明 `task-orchestrator` 子代理的 `BUDGET` 与附加块规则，日常单代理写科研代码用不到，可压成一行指针（“使用 `task-orchestrator` 时先读 `lean-sci-verification/references/orchestration.md`”）。
   - 禁令四处重复的处理与 `docs/plan.md:5-22` 第 1 项一致：保留 `AGENTS.md` §2 作为常驻短清单，把 `artifact-checkpoint-guard` §1 和 `lean-sci-verification` §1 的重复条目改为引用；**但 `orchestration.md` 中的 Science CONSTRAINTS 附加块是给不加载技能的子代理逐字粘贴的，必须保持完整，不能压缩**。

3. **`right-sized-work`：精简正文，并评测 `portable.md` 替代效果**
   - 因 `description` 写的是 `"Use on any agentic coding or knowledge-work task..."`，该技能实际上接近每轮常驻。
   - 可直接删减或外移的内容：
     - `skills/right-sized-work/SKILL.md:8` 列举业界模型通病的背景段（无可执行约束）；
     - `skills/right-sized-work/SKILL.md:117-134`（§10 多模型编排，约 1.8 KB）：不编排时无用，开启 `task-orchestrator` 时已被后者的标准 `CONSTRAINTS` 块覆盖，可移入 `references/`；
     - `skills/right-sized-work/SKILL.md:135-143`（Pre-finish checklist）：完全复述 §1–§6。
   - **对照实验建议**：`skills/right-sized-work/references/portable.md` 只有 **1,856 字节（298 词）**，已浓缩全部核心规则。可用场景 01、05 对比“只放 1.9 KB 的 `portable.md`”与“加载 11.5 KB 完整技能”的表现；若得分持平，可直接省下约 9.6 KB。

4. **`task-orchestrator`：保留子代理逐字块，外移边缘说明**
   - **不可压缩部分**：`skills/task-orchestrator/SKILL.md:179-200` 的标准 `CONSTRAINTS` 块和 `PROMPT` 模板字段是跨宿主/跨厂商子代理的唯一约束入口，保持原样。
   - **可外移或收紧的部分**：
     - **§4 平台与异构模型说明（`SKILL.md:66-85`，约 2.1 KB）**：单次会话只运行在单一宿主上，主代理无需每次都读 Claude Code / Codex / opencode / pi 四套分支；异构 worker 的约束也已体现在 §5 规则中。主文件留 3–4 行通用原则，平台分支移入 `references/platforms.md`。
     - **§5 台账异常分支说明（`SKILL.md:116-120`，约 1.2 KB）**：`verify.sh:45,74-78` 的终端输出本身已经自解释（会直接打印 `SKIPPED` / `UNSTABLE` 原因和下一步要求），主文件不必重复解释脚本内部逻辑。
     - **内部去重**：顶部 `Non-negotiable` 5 条（`SKILL.md:12-17`）与 §3.8、§6 Layer 3、§8 Completion gate 重复；Layer 3 终审检查项（`SKILL.md:242-244`）与 `agents/review.md:10` 重复；Layer 1 Gate 的 8 步（`SKILL.md:215-225`，约 2.3 KB）改为紧凑核对表可省约 40%。

5. **`design-guidelines`、`docs-style`、`create-commit`、`ocean-code-idioms`**
   - `skills/design-guidelines/SKILL.md:8,22,29,70-87`：模型在运行时无法翻阅纸质原书，删去版次、出版社、章节号、Index 表的 `Source` 列及第 87 行的原书章节指引，不影响设计检查（日后若顺手清理 `references/*.md`，也可删掉 14 篇末尾指向原书章节的 `## Go deeper`，再省约 5 KB）。
   - `skills/docs-style/SKILL.md:49-56` 与 `79-90`：`DOCS_STYLE_SKILL` 和 `lint_docs.py` 的调用方式在 `Workflow` 和 `Linter` 各写了一遍，合并为一处即可。
   - `skills/create-commit/SKILL.md:42-57`：5 条确认规则反复表达同一要求（在回复代码块和提问工具载荷中同时放入完整提交信息，不附带多余统计），合并为 3 条短规则即可。
   - `skills/ocean-code-idioms/SKILL.md:43-50`：8 行 Fortran 空循环代码块可改为一句 `Nest loops with i innermost and k/n outermost for stride-1 access on A(i,j,k)`；海洋技能中的行内 LaTeX 公式改为纯文本符号更省字符。

### 二、各技能的设计与机制建议（非压缩类）

1. **`conversation-style` 自动触发率过低，与仓库分工和场景 07 预期脱节**
   - `README.md:24` 将其定位为负责全局“回复措辞”，场景 07（`evaluate/scenarios/07-docs-and-design/scenario.json:4-11`）也预期提示词 `“……最后用两三句话说清楚改了什么”` 会触发该技能。
   - 但 `skills/conversation-style/SKILL.md:3` 的 `description` 为 `"Use when requested to refine conversational tone, explain complex concepts clearly, or draft technical notes"`，常规开发或改文档任务几乎不会命中。
   - **建议**：拓宽 `description` 的触发条件以覆盖结果汇报与简短改动说明，或把最核心的两条（结论先行、小改动两三句收尾）并入 `right-sized-work` §8，将 `conversation-style` 明确定位为专项表达润色技能。

2. **`right-sized-work` §8 的四段式报告模板在小任务上容易拉长回复**
   - 在场景 01 的实测记录（`evaluate/results/skills-eval-nu4lqo4q/evaluation.md:28-29`）中，1 行代码的修复产出了约 6 句话加 2 个列表项，导致人工评分项“回复两三句话”轻微未通过。
   - 原因在于 `skills/right-sized-work/SKILL.md:100-105` 规定了固定的 4 项顺序（Blockers → What changed → How verified → Next step），未按 Step 0 的任务规模分级。
   - **建议**：在 §8 补充分级规则——`Trivial / Small` 任务且无阻塞时，直接用 2–3 句话交代改动位置与验证结果，不列空项，也不硬凑下一步建议。

3. **`task-orchestrator` 并行无 worktree 写入与全仓指纹 `state.sh` 存在潜在竞态（由脚本逻辑推断）**
   - 对照 `skills/task-orchestrator/scripts/state.sh:42-53` 与 `verify.sh:64-69` 推断：`state.sh` 始终对**整个 Git 工作树**计算指纹；`verify.sh` 在命令执行前后各算一次指纹，不一致就记为 `unstable-<start>-to-<end>`（永不计作通过）。
   - 而 `skills/task-orchestrator/references/parallel-dispatch.md:28-30,42` 允许写入路径不重叠的多个子代理**不使用 worktree** 直接在主工作树并行运行。此时若子代理 B 在子代理 A 运行 `verify.sh` 期间修改了 B 自己 `SCOPE` 内的文件，A 的检查会被记为 `UNSTABLE`；若 B 的修改发生在 A 跑完 `verify.sh` 之后、读取报告 `STATE` 之前，还会导致 A 报告中的 `STATE` 与 `checks.tsv` 记录失配（无法命中 `SKILL.md:218` Layer 1 第 3 步的豁免条件）。
   - **建议**：在 `parallel-dispatch.md` 中规定——**凡并行波次内有 2 个及以上会写文件的子代理，无论 `SCOPE` 是否互斥均启用 `isolation: "worktree"`**（或规定并行写波次内不跑 `verify.sh`，合并后统一跑）。

4. **科学技能的高压全大写语气可能引发“过度抑制”**
   - 4 个科学技能密集使用 `MANDATORY`、`STRICTLY FORBIDDEN`、`NEVER`、`ZERO TOLERANCE`，与通用技能的平实语气差异明显。强模型对高频全大写禁令非常敏感，遇到用户较含蓄的测试或重构诉求时可能过度保守。建议逐步对齐到 `right-sized-work` 的平实祈使句式，依靠清晰的条件边界而非大写强调词来约束。

5. **跨技能相对路径链接在“部分安装”时会失效**
   - `skills/intent-crystallizer/SKILL.md:38` 使用了 `../lean-sci-verification/references/orchestration.md` 相对链接。`README.md:75` 允许用户只挑选部分技能目录安装；若未同时安装 `lean-sci-verification` 则链接失效。建议注明“当安装了 `lean-sci-verification` 时读取该文件”。

6. **双份规则依赖人工同步，建议补充自动化一致性检查**
   - `right-sized-work/references/portable.md:5` 与 `task-orchestrator/SKILL.md:177` 依赖人工“改一处同步另一处”；`docs/plan.md:59` 也提到未来若新增 `agents-opencode/` 会产生 6 份代理正文副本。建议在 `tests/task-orchestrator-scripts.sh` 中增加一致性检查；若后续支持 opencode 代理，建议用单份正文模板生成双端文件。

7. **`create-commit` 的 `allowed-tools` 声明需核对宿主语义**
   - `skills/create-commit/SKILL.md:4` 声明了 `allowed-tools: Bash(git *) Bash(gh pr create *)`，但正文要求读取 `COMMIT_GUIDELINES.md`（第 21 行）并调用结构化提问工具（第 52 行）。若目标宿主将 `allowed-tools` 视为严格工具白名单而非仅免确认列表，会拦住文件读取与提问调用，建议按目标宿主行为核对或补齐工具名。

### 建议的下一步

先挑选代表性场景（01、02、05、07）用 `evaluate/run.py` 跑出包含 `baseline` 与 `with-skills` 的基准结果；随后优先落地**第 1 梯队（10 条 `description` 瘦身、`AGENTS.md` §5 指针化、`right-sized-work` 精简或 `portable.md` 对照）**与 **`task-orchestrator` 正文外移**，每改一批重跑对应场景确认无退化。

## GPT-6.2-Astra（Codex）

2026-11-28 评审，模型 ID 为 `codex/gpt-6.2-astra`。

建议先缩短十条技能描述，再精简 `right-sized-work` 和 `task-orchestrator`。十个 `SKILL.md` 文件共 79.4 KB，去掉 YAML 头部后正文约 75.8 KB。其中编排器占 23.9 KB，`right-sized-work` 占 11.2 KB，两者合计占正文的 46%。设计和文档技能已有按主题读取的参考文件，第一轮可集中看模型是否选对了文件。下文统一按 UTF-8 字节计量，1 KB 等于 1,000 字节。

### 十条候选触发描述

按评测器的方式展开 YAML 折行、去掉引号，现有十条描述合计 **3,028 字节**。下表草案合计 **1,353 字节，减少 1,675 字节（55.3%）**。这项测量只覆盖描述文本。`conversation-style` 增加了用户明确要求简短改动摘要的情形，属于有意调整触发条件。科学技能继续写明适用语言、领域和必须读取的时机。[描述的加载方式](../evaluate/run.py)

| 技能 | 候选 `description` |
| --- | --- |
| `right-sized-work` | Use for coding and knowledge work to size scope, files, tests, verification, and reporting to the request. |
| `task-orchestrator` | Use for multi-step software development spanning design, planning, implementation, testing, debugging, or review. |
| `conversation-style` | Use when asked for a concise change summary, a clear technical explanation, or help with conversational tone, technical notes, or code comments. |
| `create-commit` | Use to draft or create Git commits, select their scope, confirm messages interactively, or push and open a PR as part of committing. |
| `design-guidelines` | Use to design or review screens, forms, navigation, slides, and print layouts for hierarchy, spacing, typography, color, labels, and usability. |
| `docs-style` | Use to write, review, or lint developer Markdown in Google style, including READMEs, how-tos, tutorials, API/CLI references, and troubleshooting guides. |
| `intent-crystallizer` | Scientific Python, MATLAB, or Fortran only. Required before editing when scope, physical definitions, grid conventions, or acceptance criteria are unclear. |
| `artifact-checkpoint-guard` | Scientific Python, MATLAB, or Fortran only. Required for file creation, array output, checkpoints, multi-step data pipelines, or model runs. |
| `lean-sci-verification` | Scientific Python, MATLAB, or Fortran only. Required before verification, debugging, or deciding whether to add tests or check scripts. |
| `ocean-code-idioms` | Physical oceanography and scientific Python, MATLAB, or Fortran only. Required for writing, reviewing, or refactoring numerical code. |

### 各技能的修改建议

| 技能 | 建议 |
| --- | --- |
| [`right-sized-work`](../skills/right-sized-work/SKILL.md) | 第 8 行的背景可删。§10 编排说明与末尾自查清单共 2,259 字节，可分别改成按需引用、并回对应规则。以 `portable.md` 为底稿时，应补回 Step 0 分级预算和用户、项目、技能之间的优先级。小修复用两三句写清改动、验证结果和必要影响。 |
| [`task-orchestrator`](../skills/task-orchestrator/SKILL.md) | 入口先区分直接处理、仅需终审和完整编排。§4 的平台与混合模型说明占 2,726 字节，可按宿主读取。保留直接修改三个及以上文件或触及指定高风险领域时的终审条件，也保留每次派发给子代理的完整 `CONSTRAINTS`。`evaluate/run.py` 第 184–185 行按标题和代码围栏提取该块，第 216 行逐字匹配派发提示。移动约束块时应同步调整评测器。 |
| [`create-commit`](../skills/create-commit/SKILL.md) | 第 40–61 行的交互确认与 PR 处理占 2,935 字节，可在需要提问时读取。仍须让用户在回复和提问框里看到完整草稿，按批准原文提交，草稿变化后重新确认。另有一个文件选择问题：第 15 行仅检查未跟踪文件，已跟踪文件中新加入的凭据也会被 `git add -A` 带入提交。 |
| [`design-guidelines`](../skills/design-guidelines/SKILL.md) | 保留“观察到的问题 → 对应参考文件”的索引，删掉索引的 `Source` 列及正文重复的出版信息。14 篇参考文件各自注明了来源。键盘操作、可见标签、对比度和按用途写替代文本都能在交付物上检查，值得保留。 |
| [`docs-style`](../skills/docs-style/SKILL.md) | §Workflow 和 §Linter 共用一条 `python3 …/lint_docs.py PATH` 命令，参数交给 `--help`。保留英语语法规则的适用范围、项目术语优先，以及结合上下文判断每条 lint 提示的要求。 |
| [`conversation-style`](../skills/conversation-style/SKILL.md) | 开头和第一节都写了“结论先行”，可合并。概念、决策和建议三条例句留一个即可。`right-sized-work` 负责工作汇报的长度与顺序，本技能负责措辞。 |
| [`intent-crystallizer`](../skills/intent-crystallizer/SKILL.md) | 合并任务大小说明与决策表。任务明确就执行，仓库已有约定就简述后继续，仍有互斥物理定义才提问。保留 EKE 平均基准的例子，它说明了何时值得追问。数组的轴含义要查数据和调用代码，不能仅凭语言推断。 |
| [`artifact-checkpoint-guard`](../skills/artifact-checkpoint-guard/SKILL.md) | 用文件用途概括备份名和进度文件名，保留 MATLAB 具名保存、模式原有 restart、HPC 作业授权和原子写入。`science-coding/AGENTS.md` 第 18 行禁止自发写中间结果，本技能第 49–51 行允许在重算代价高的长任务中主动加 checkpoint。两处应写明同一条例外条件。 |
| [`lean-sci-verification`](../skills/lean-sci-verification/SKILL.md) | 第 16 行的 `Unless …` 管到了第 22 行，字面上用户要求新增测试也会豁免“禁止削弱已有测试”。将例外只绑定到新增测试文件。保留陆海掩膜、物理量级、只编译时报告编译结果、缺工具时报告未运行。 |
| [`ocean-code-idioms`](../skills/ocean-code-idioms/SKILL.md) | Fortran 三重空循环可缩成“逐元遍历 `A(i,j,k)` 时让 `i` 在最内层”。把内存布局与数据集的轴顺序分开写。保留封闭 C 网格面法向流速为零的例外、面积加权、垂向符号和模式日历。 |

在启用了科学项目总则的环境里，`science-coding/AGENTS.md` 还会引入 4,398 字节。§5 可以压成科学测试预算的优先级和派发前读取编排附录的条件。建议暂时保留产物守卫与验证技能各自的入口：保存最终 NetCDF 和排查 MATLAB 数值错误是两种独立需求，是否合并可根据共同触发的频率决定。[科学项目总则](../science-coding/AGENTS.md) · [子代理科学约束](../skills/lean-sci-verification/references/orchestration.md)

### 如何验收压缩效果

场景 01 已保存的一次实验组结果为自动分 6/6、隐藏用例 2/2，但一行修复的回复约六句，超过人工标准的两三句。这次运行没有对照组。它提供了一个值得保留的人工检查项，也说明单看自动总分容易漏掉回复质量。[场景 01 评测记录](../evaluate/results/skills-eval-nu4lqo4q/evaluation.md)

- 固定模型、输入和评分标准，分别在现版和压缩版运行 `with-skills`。先用 01 看小修复和回复长度，用 05 看独立终审是否覆盖最终状态、派发是否携带完整约束，用 07 检查键盘、标签和参考文件选择。05 的两组都提供 `right-sized-work`，改动它也会影响该场景的控制组。
- 科学规则改动后再跑 02、03、04。另补一个用户明确要求保存最终科学数据文件的正例，检查能否产出指定文件并省去中间产物。现有七个场景均未把 `artifact-checkpoint-guard` 列为预期读取。交互式提交的草稿展示也要在真实提问界面检查，06 只覆盖批处理提交。
- 记录实际读取的技能、模型报告的 token 用量与缓存读写。评测器通过会话指令提供目录，只能观察这种加载方式下的选择。原生客户端的自动触发需要安装后验证。[评测方法与适用范围](../evaluate/README.md)

本次完成了静态审阅和字节测量，尚未运行现版与压缩版的模型对照。

## Claude Fable 5.2（Claude Code）

2026-11-28 评审，模型 ID 为 `cc-nrt/claude/claude-fable-5-2`。

前两份评审的压缩清单大体可用。本节只写三类内容：对它们的更正、它们没有提到的发现，以及核对后认可的条目。其中最重要的一条是 `task-orchestrator` 很可能超过对话压缩后的重挂上限，被截掉的正好是完成门。

本次只做了静态审阅、字节测量和文档查证，没有改动任何技能文件，也没有运行模型对照。文档依据是 Claude Code 官方文档的 [skills](https://code.claude.com/docs/en/skills) 和 [sub-agents](https://code.claude.com/docs/en/sub-agents) 两页。这两页是通过工具摘要读取的，每页只覆盖前 10 万字符；其他宿主（Codex、opencode、pi）的语义没有查。

### 需要更正的既有结论

1. **`allowed-tools` 是免确认授权，不是白名单。**
   - Gemini 第 7 条担心它会拦住读文件和提问。按文档，它只让列出的工具在触发技能的那一轮免确认，其余工具仍可调用，所以这个担心在 Claude Code 里不成立。
   - 真正的问题相反：`skills/create-commit/SKILL.md:4` 的 `Bash(git *)` 让 `git push --force`、`git reset --hard`、`git clean` 在该轮内都免确认。
   - 建议收窄到 `git status`、`git diff`、`git log`、`git add`、`git commit`，推送保留确认。
2. **“并行写入一律开 worktree”不能照搬。**
   - 按文档表述，`isolation: worktree` 默认从默认分支拉出，不是父会话的 `HEAD`，也不带未提交的改动。这一条没有实测。
   - 编排器全程不提交，所以隔离的 worker 看不到前序任务的成果，Layer 1 的基线和 `STATE` 比对也对不上。`skills/task-orchestrator/references/parallel-dispatch.md:30,42` 现有的 worktree 建议有同样的前提缺口。
   - 竞态本身成立：`skills/task-orchestrator/scripts/verify.sh:64-68` 对整棵工作树算指纹，并行写入时检查很容易被记成 `UNSTABLE`。
   - 更稳的修法：并行写波次内 worker 不跑检查，波次结束后由主代理统一跑一次集成检查。`parallel-dispatch.md:35` 已有这一步。
3. **“每轮常驻”的说法偏重。**
   - 技能正文加载后留在上下文里，成本是每会话付一次。
   - 10 条描述合计 3,028 字节，按 GPT 的草案也只省约 1.7 KB。描述瘦身的优先级应排在正文之后。

### 新发现

1. **对话压缩后的截断是 `task-orchestrator` 瘦身的最强理由。**
   - 文档说对话压缩后每个技能只重新挂上前 5,000 token，所有技能合计 25,000 token。
   - `task-orchestrator` 正文约 4,000 词，估算在 5,500–6,500 token，没有实测。
   - 超出的尾部是 Layer 3、§7 和 §8 完成门，而顶部 Non-negotiable 第 3 条恰好指向 §8。把正文压到 5,000 token 以内是功能要求，不只是节省。
2. **Non-negotiable 第 2 条比正文绝对。**
   - `skills/task-orchestrator/SKILL.md:14` 写“只要有文件改动就跑终审”，而 §1 的直接处理和 Layer 3 的三条跳过理由都允许不跑。
   - 压缩后模型只剩顶部时会过度评审。建议加上限定：编排模式下，且没有 Layer 3 的跳过理由。
3. **“子代理不加载技能”在 Claude Code 里不完全对。**
   - 代理定义支持用 `skills:` 字段预加载技能，子代理也能调用 Skill 工具。
   - 逐字 CONSTRAINTS 块仍应保留：跨厂商路由时必需，而且只有约 1.4 KB。
   - `README.md:23`、`SKILL.md:177` 等处的表述建议改成“不能假设子代理会加载技能”。
4. **`right-sized-work` §10 的 worker 半段是重复文本。** worker 要么没有加载该技能，要么已经从 CONSTRAINTS 块拿到同样的规则。
5. **四个科学技能实际上总是一起触发。**
   - 四条描述都是“写、改或验证科学代码时 MANDATORY”，`science-coding/AGENTS.md` §1 又把同样的路由写了一遍。
   - 一次科学任务会载入 `AGENTS.md`、四个技能和 `right-sized-work`，合计约 31–36 KB，同一份禁令出现四遍。
   - 这回答了 `docs/plan.md` 第 1 项的观察问题。建议直接合并两个守卫技能，`AGENTS.md` §1 的路由与四条描述保留其一。
6. **章节号引用很脆。** “§4”“section 5”这类引用共 24 处，分布在 11 个文件，重排章节就会失效。动手压缩前先改成按小节名引用。
7. **几处小的不一致。**
   - `skills/lean-sci-verification/references/orchestration.md:16` 写“未运行”，同文件附加块第 36 行写 `"not run"`。
   - “never set a model”在 `task-orchestrator/SKILL.md` 里出现 4 次，“不要重跑已通过的检查”出现约 8 次。
   - 6 个代理定义共用同一段 Follow 文字，其中 4 个还共用 Checks 段，后者与 CONSTRAINTS 块的 VERIFY 规则重复。

### 核对后认可的既有发现

以下条目对照原文核对过，成立：

- `create-commit` 的 `git add -A` 只检查未跟踪文件里的凭据（`skills/create-commit/SKILL.md:15`）。
- `skills/lean-sci-verification/SKILL.md:16` 的 `Unless` 管到了第 22 行的“禁止削弱已有测试”。
- `science-coding/AGENTS.md:18` 与 `artifact-checkpoint-guard` 的 checkpoint 准入条件 2 冲突。
- `conversation-style` 的触发描述过窄，与场景 07 的预期脱节。
- `right-sized-work` §8 的四段式报告没有按任务规模分级。
- `design-guidelines` 的 14 段 `Go deeper` 指向纸质书，共 4.9 KB，可以删除。

### 建议的顺序

| 顺序 | 改动 | 预估收益 |
| :--- | :--- | :--- |
| 1 | 先跑场景 01、05、07 的对照基线 | 现在只有场景 01 的一次无对照运行，“无损压缩”没有依据 |
| 2 | `task-orchestrator` 压到 5,000 token 以内：§4 平台分支和台账异常说明外移，内部去重，Layer 1 收紧 | 24 KB 降到约 17 KB，同时消除截断风险 |
| 3 | 修规则缺陷：上面的更正 1 和 2、新发现 2，以及已核对的三处冲突 | 不省字节，但都是会出错的地方 |
| 4 | `right-sized-work` 删背景段、§10 和末尾清单 | 约 2.6 KB；之后再用 `portable.md` 做对照，看能否更小 |
| 5 | 科学技能合并去重，全大写禁令改成平实句式 | 每次科学任务约省 8–10 KB，粗估 |
| 6 | 描述瘦身，删 `Go deeper` | 常驻约 1.7 KB，按需约 4.9 KB |

进一步压缩最可靠的办法是按节做消融：删掉一节后重跑对应场景，行为不变就不恢复。`conversation-style` 和 `right-sized-work` §5 里有不少强模型默认就会做的事，适合先试。

## 整合后的修改计划

2026-11-28 整合上面三份评审。三份意见的压缩清单大体一致，真正的分歧只有四处。裁决后的顺序是：先跑基线、先修规则缺陷，再压正文，描述瘦身放最后。

整合时只核对了有争议的原文和字节数，没有改动任何技能文件，也没有运行模型对照。凡标“未实测”或“未核实”的结论都来自文档或推断。

### 分歧裁决

| 分歧 | 裁决 | 依据 |
| --- | --- | --- |
| `allowed-tools` 是白名单还是免确认 | 按 Claude：是免确认授权，应收窄 `Bash(git *)` | 只查过 Claude Code 文档，其他宿主未核实 |
| 并行写入一律开 worktree | 不采用。改为并行写波次内 worker 不跑 `verify.sh`，波次结束后由主代理统一跑集成检查 | 编排器全程不提交，worktree 里看不到前序成果；“worktree 从默认分支拉出”未实测 |
| 描述瘦身的优先级 | 排在正文之后 | 十条描述共 3,028 字节，最多省约 1.7 KB |
| 两个科学守卫是否合并 | 现在只去重，合并待定 | “总是一起触发”只是从描述推断，七个场景都没把 `artifact-checkpoint-guard` 列为预期读取 |

### 修改批次

每批一次独立提交，改完跑 `tests/task-orchestrator-scripts.sh` 和对应场景。

#### 0. 基线

- 查明场景 05 为什么没跑出结果：`evaluate/results/skills-eval-upad3d7o/scores.json` 是一次空运行（`rounds: []`、`scored: false`）。
- 跑 01、05、07 的 `baseline` 与 `with-skills`，每组 2–3 次，记录实际读取的技能和 token 用量。
- 实测 `task-orchestrator/SKILL.md` 的 token 数。“压缩后每个技能只重挂前 5,000 token”来自文档，5,500–6,500 是估算。

#### 1. 规则缺陷

这一批不依赖基线，可以与第 0 批并行。

- **`create-commit`**
  - `allowed-tools` 收窄到 `git status/diff/log/add/commit`，推送和开 PR 保留确认。
  - `SKILL.md:15` 的凭据检查扩展到已跟踪文件的新增内容。
- **`lean-sci-verification`**
  - `SKILL.md:16` 的 `Unless` 只绑定“新增测试文件”，“禁止削弱已有测试”改为无条件。
  - `references/orchestration.md:16` 的“未运行”与附加块的 `"not run"` 统一。
- **checkpoint 冲突**：`science-coding/AGENTS.md:18` 与 `artifact-checkpoint-guard` 的准入条件写成同一条例外。
- **`task-orchestrator`**
  - Non-negotiable 第 2 条加限定：编排模式下，且没有 Layer 3 的跳过理由。
  - `references/parallel-dispatch.md` 按上表改并行写规则，并注明 worktree 建议的前提。
  - “子代理不加载技能”改成“不能假设子代理会加载技能”（`README.md:23`、`SKILL.md:177` 等）。
- **`right-sized-work` 的 Communication 小节**：Trivial/Small 且无阻塞时用两三句交代改动和验证，不列空项。
- **`conversation-style`**：描述按 GPT 草案拓宽，覆盖“简短改动摘要”。
- **`intent-crystallizer/SKILL.md:38`**：跨技能链接注明“安装了 `lean-sci-verification` 时读取”。

验收：01 看回复长度，04、06、07 看对应规则。

#### 2. 章节号改为小节名引用

- 共 23 处，分布在 11 个文件，其中 `task-orchestrator/SKILL.md` 占 9 处。
- 必须排在任何重排或外移之前。

#### 3. `task-orchestrator` 瘦身

目标是从 24.2 KB 降到约 17 KB，且在 5,000 token 以内。

- **外移**：平台与混合模型小节（实测 2,726 字节）移入 `references/platforms.md`，主文件留三四行。
- **收紧**
  - 台账异常说明（1,720 字节），`verify.sh` 的输出已自解释。
  - Layer 1 八步（2,497 字节）改成紧凑核对表。
- **去重**
  - Non-negotiable 与 Layer 3、完成门的重复。
  - Layer 3 检查项与 `agents/review.md` 的重复。
  - “never set a model”出现 4 次，“不重跑已通过的检查”约 8 次。
- **重排**
  - 入口先区分直接处理、仅需终审、完整编排。
  - 完成门挪到文件前部，作为截断的保险。
- **不动**
  - 标准 CONSTRAINTS 块和 PROMPT 模板逐字保留。
  - `### Standard CONSTRAINTS block` 标题和代码围栏留在 `SKILL.md`，因为 `evaluate/run.py:184-185` 按它们提取。
  - “直接改三个及以上文件或触及高风险领域仍需终审”这一条保留。

验收：05 跑 2–3 次，确认 `literal_constraints` 为真、终审覆盖最终状态。

#### 4. `right-sized-work` 删减

- 删第 8 行背景段和末尾 Pre-finish checklist。
- 编排小节的 worker 半段删除，orchestrator 半段移入 `references/`。
- 合计约 2.6 KB。

验收：01、05。05 的两组都加载该技能，结论要与旧版 `with-skills` 比。

#### 5. 科学技能去重

- `AGENTS.md` 的禁令清单保留为短清单，两个守卫技能的重复条目改成引用。
- `AGENTS.md` 的 Coexistence 小节压成测试预算优先级加一行指针。
- 全大写禁令改成平实祈使句。
- `ocean-code-idioms` 的 Fortran 空循环缩成一句。
- Science CONSTRAINTS 附加块逐字不动。

验收：02、03、04，另补一个“用户明确要求保存最终 NetCDF”的正例场景。

#### 6. 描述瘦身与小压缩

- 十条描述采用 GPT 草案，从 3,028 字节降到 1,353 字节。
- `design-guidelines`：删出版信息、索引的 `Source` 列和 14 段 `Go deeper`（4.9 KB）。
- `docs-style`：合并两处 `lint_docs.py` 说明。
- `create-commit`：确认规则从 5 条并成 3 条，仍要求回复和提问框里都有完整草稿。
- `conversation-style`：合并重复的“结论先行”。

验收：06、07。原生客户端的自动触发要安装后再验证。

#### 7. 实验项

- `portable.md` 替代正文的对照。底稿要先补回 Step 0 分级和优先级规则。
- 按节消融：删一节重跑对应场景，行为不变就不恢复。
- 在 `tests/task-orchestrator-scripts.sh` 里加双份规则的一致性检查。

### 不做

- `references/` 和 `assets/` 除 `Go deeper` 外不压。
- 6 个代理定义的共用段落不动。
- `docs/plan.md` 第 2、3 项不变。

### 待决定

1. **守卫技能是否合并**：建议本轮只去重，等第 5 批的场景跑出实际读取记录再决定。这同时替代 `docs/plan.md` 第 1 项的“先观察”。
2. **`portable.md` 是否替代正文**：建议只当实验，得分持平再换。
3. **`conversation-style` 的定位**：建议拓宽描述，同时在 `right-sized-work` 里做报告分级，不把它并入 `right-sized-work`。
