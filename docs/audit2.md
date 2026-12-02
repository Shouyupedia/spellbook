# 技能库独立第三方设计与目标达成度评审

## 总体评审结论

从第三方独立视角评估，**Spellbook 不只是一组零散的提示词集合，而是一套围绕“抑制 Agent 过度工程、保障多代理证据链闭环、约束特定领域数值正确性”构建的行为治理系统**。它在上下文预算控制（渐进式披露）、子代理隔离假设、以及科学计算垂直领域的痛点打击精度上，明显优于常见的社区通用技能库。

对于**“能否达到预期目标”**，核心结论是**“高度依赖激活路径与宿主执行边界”**：
- **显式动作型技能**（如提交代码、写/审文档、多阶段开发编排）与**挂载了常驻契约的科学计算套件**，能够稳定达成 **85%–90%** 的设计目标；
- **全局姿态型技能**（如控制产出规模的 `right-sized-work`、控制沟通措辞的 `conversation-style`）在仅通过插件按需加载、缺乏全局常驻入口时，受限于主流 Agent 框架的按需触发机制，存在显著的**冷启动漏触发风险**；
- 在工程落地细节上，仓库中仍存在几处**工具权限声明与正文流程脱节、大文件工作区哈希性能瓶颈、以及只读子代理通过 Shell 重定向写文件的沙箱摩擦**，会在特定边界场景下阻断预期闭环。

---

## 一、系统定位与功能架构设计评审

从全局结构看（`README.md:5-23`、`.claude-plugin/marketplace.json:5-45`），该库并非平铺的 9 个孤立技能，而是构成了职责正交的三层架构：

1. **执行边界与多代理编排层**（`right-sized-work`、`task-orchestrator`、`intent-crystallizer`）：解决 Agent 动笔前不探查上下文、盲目扩充范围、滥建防御性代码与垃圾测试、以及多代理协作中缺乏客观验证账本的问题。
2. **工程交付与表达规范层**（`conversation-style`、`create-commit`、`docs-style`、`design-guidelines`）：规范面向人类的交付物质量，覆盖对话回复、Git 提交/PR、Google 风格开发者文档及界面可用性评审。
3. **科学计算与物理海洋学垂直护栏层**（`science-coding/AGENTS.md`、`lean-sci-verification`、`ocean-code-idioms`）：针对 Python / MATLAB / Fortran 科研代码建立严格的领域约束与物理不变量检查。

**架构设计的三项突出优势：**

- **严格的渐进式披露与注意力预算控制**：9 个技能中有 7 个入口 `SKILL.md` 控制在 `38–74` 行之间（最长的 `task-orchestrator/SKILL.md` 也仅 `240` 行），将详尽规则下沉到按需读取的 `references/` 与 `assets/`。例如 `skills/design-guidelines/SKILL.md:8,35,57-75` 先用一页快速检查表筛查，仅在某项不通过时才按索引打开对应的细分文件；`skills/task-orchestrator/SKILL.md:156,176-177` 明确禁止子代理重新读取编排器自身的 `SKILL.md`，有效防止了多代理递归消耗 Token。
- **清醒的“子代理无状态/跨模型失忆”假设**：许多编排方案默认子代理会自动继承主会话的技能与全局规范，而本库在架构上明确假定子代理（尤其经外部路由器分发给异构模型时）不会加载技能（`README.md:22`、`skills/task-orchestrator/references/platforms.md:19-25`），强制通过逐字粘贴 `Standard CONSTRAINTS block`（`skills/task-orchestrator/SKILL.md:160-185`）和 `Science CONSTRAINTS addendum`（`skills/lean-sci-verification/references/orchestration.md:21-42`）实现规则穿透；同时在 `REVIEW` 阶段严禁传入实现者的自述理由（`skills/task-orchestrator/SKILL.md:153`），从源头切断了大模型评审时的顺从性偏见（Sycophancy）。
- **跨宿主可移植性与降级设计**：同时适配 Claude Code 插件市场（`.claude-plugin/marketplace.json`）、Codex/opencode 共享目录（`README.md:29-35`）、`pi` 包管理（`package.json:7-9`）及 LF 行尾约束（`.gitattributes:1`），并为无子代理环境设计了保留验证账本并诚实披露“未做独立评审”的降级路径（`skills/task-orchestrator/references/platforms.md:15`）。

---

## 二、各模块目标达成度与运行态瓶颈深度评估

| 模块 / 技能 | 预期核心目标 | 目标达成度 | 达成前提与主要运行态瓶颈 |
| :--- | :--- | :--- | :--- |
| `science-coding` 套件 (`AGENTS.md` + 3 个科学技能) | 拦截乱建测试/备份/中间落盘，保障网格、掩膜与物理量守恒 | **高**（挂载 `AGENTS.md` 时）<br>**中**（仅装插件时） | 必须配合常驻 `AGENTS.md` 才能在简短模糊指令下稳定路由；文件禁令仍依赖软提示词而非硬 Hook |
| `task-orchestrator` | 多阶段拆分、账本去重验证、三层门禁与独立评审 | **有条件高** | 状态指纹与门禁设计扎实；但在含大体积未跟踪数据文件的仓库中 `state.sh` 会严重卡顿，只读子代理写报告存在沙箱摩擦 |
| `right-sized-work` / `conversation-style` | 全局抑制过度工程与防御膨胀；结论先行、如实报阻塞 | **中**（独立按需加载）<br>**高**（内联至常驻规则时） | 作为按需加载 Skill 时缺乏显式触发词，常规问答/小修小补中模型极易直接作答而跳过加载 |
| `create-commit` | 安全选文件、防密钥泄露、交互确认与分支/PR 创建 | **中等偏高** | 选文件与防泄密流程严密；但 `allowed-tools` 白名单遗漏了读文件、切换分支、推送和建 PR 所需工具 |
| `docs-style` | 按 Google 规范撰写、重构与检查开发者文档 | **高**（英文文档）<br>**中等偏高**（中文文档） | 模板体系完整；但 `lint_docs.py` 仅覆盖 12 条英文词法/标点正则，主动语态、句首条件等核心结构仍靠模型自觉 |
| `design-guidelines` | 视觉层次（CRAP）与界面可用性、无障碍审查 | **中等偏高** | 检查清单专业且无障碍底线硬朗；但缺少强制浏览器渲染/截图步骤，纯读前端源码时易退化为静态猜测 |

### 1. 触发与路由机制：“按需加载”与“全局姿态”的结构性悖论（首要瓶颈）

在支持 `SKILL.md` 的主流客户端中，初始上下文仅注入技能的 `name` 和 `description`，模型需要主动判断并发起读取调用才会加载正文。
- **动作型技能触发稳定**：`create-commit`（`skills/create-commit/SKILL.md:3`）、`docs-style`（`skills/docs-style/SKILL.md:3`）、`design-guidelines`（`skills/design-guidelines/SKILL.md:3`）与用户指令中的显式动词高度绑定；`task-orchestrator`（`skills/task-orchestrator/SKILL.md:3`）还在 `description` 中精确列出了正向条件与反向排除项（单步小改、纯分析、单函数补测试不触发），有效降低了误触发率。
- **常驻姿态型技能容易“冷启动轮空”**：`right-sized-work` 的描述是 *“Use for coding and knowledge work to size scope...”*（`skills/right-sized-work/SKILL.md:3`），几乎覆盖所有任务。但在真实运行态下，当用户发出一句常规指令（如“把 `parse_header` 的空指针修一下”或“解释一下这段逻辑”）时，大模型通常会直接读代码或直接回答，极少会为了“提醒自己不要过度工程或如何说话”而专门多花一轮工具调用去加载 `right-sized-work` 或 `conversation-style`。
- **对比印证**：作者在 `science-coding/README.md:43` 中其实精准洞察到了这一局限（明确指出按需加载的 Skills 拦不住模型面对简短指令时的惯性，因此专门提供了 34 行的常驻总闸 `science-coding/AGENTS.md:7-11` 做前置路由）。然而：
  1. **通用层缺失对等入口**：根目录并没有为 `general-skills` 提供一份类似的轻量常驻路由模板（`skills/right-sized-work/references/portable.md:3` 仅定位为给“不支持 Skill 的宿主”粘贴用）。通过 `claude plugin install general-skills@spellbook`（`README.md:45`）安装的用户，在不触发 `task-orchestrator` 的日常中小任务里，`right-sized-work` 的约束力会大幅打折。
  2. **插件安装引导存在断层**：`README.md:40-47` 在展示 `claude plugin install science-coding@spellbook` 时，没有在命令行旁醒目提示还需手动配置 `@AGENTS.md`（仅在上方关系说明和子目录文档提及），用户若只跑插件安装命令，`intent-crystallizer` 的静默探查目标很容易落空。

### 2. 多代理编排与验证账本（`task-orchestrator`）：机制严密，但存在三处运行态摩擦

`task-orchestrator` 的核心设计非常扎实：用工作树指纹 `state.sh` + 验证账本 `verify.sh`（`checks.tsv`）实现**“同一代码状态同一检查只跑一次、执行期间文件变动自动标记 `unstable-*` 作废”**（`skills/task-orchestrator/scripts/verify.sh:44-51,74-89`），并将运行目录隔离在仓库外的 `${HOME}/.cache/task-orchestrator`（`skills/task-orchestrator/scripts/init-run.sh:10-15`），完美契合科学计算不污染项目目录的要求。但在实际工程落地中存在三处隐患：

1. **未跟踪大文件导致 `state.sh` 性能雪崩（与科学计算场景直接冲突）**：
   `skills/task-orchestrator/scripts/state.sh:51-56` 会遍历工作树中**所有未被 `.gitignore` 忽略的未跟踪文件**，并对每个文件完整读取计算 SHA-1（`[ -f "$f" ] && hash_cmd < "$f"`）；每次调用 `verify.sh` 都会前后执行两次 `fingerprint`（`skills/task-orchestrator/scripts/verify.sh:38,74`）。然而 `skills/lean-sci-verification/SKILL.md:39` 明确提到科研项目目录里经常存放用户未纳入 Git 的原始数据（如几个 GB 的 `.nc`、`.mat` 或二进制输出）。一旦在这类目录启动 `task-orchestrator`，每次编译或检查都会反复对数 GB 数据做全量哈希，导致严重卡顿甚至超时。
2. **只读子代理禁用 `Write` 后改用 `Bash` 重定向写报告的工程悖论**：
   `brainstorming.md:4,16`、`planning.md:4,16` 与 `review.md:4,20` 为了保证只读性，在 frontmatter 中禁用了 `Edit` 和 `Write`，随后要求模型通过 `Bash` 执行 `cat > "<RUN_DIR>/tasks/<TASK_ID>.md" <<'REPORT'` 将长篇报告写入仓库外的缓存目录。这会带来两个实际问题：
   - **安全与权限摩擦**：保留 `Bash` 本就不能真正阻止文件篡改（真正起保护作用的是门禁层的 `baselines/<task-id>.txt` 对比，`skills/task-orchestrator/SKILL.md:95,207`），反而在 Claude Code 等带目录沙箱的环境中，用 Shell 重定向往项目工作区外部（`~/.cache/`）写文件极易频繁触发人工权限审批弹窗或被沙箱拦截；
   - **Heredoc 转义脆弱性**：评审与规划报告中大量包含 Markdown 代码块、反引号及特殊符号，一旦模型生成的转义不严谨或正文中出现独立成行的结束符，就会导致命令截断或写入失败。
3. **并发只读检查的无锁追加与轻量任务的编排税**：
   - `skills/task-orchestrator/references/parallel-dispatch.md:18` 允许并行派发多个只读 `REVIEW` 子代理；若多个评审代理同时通过 `verify.sh` 补跑缺失检查，`skills/task-orchestrator/scripts/verify.sh:53,80-81` 中无文件锁（`flock`）的 `wc -l < "$ledger"` 序号计算与 `>> "$ledger"` 追加存在并发竞争风险。
   - 在 `"Direct work + final REVIEW"` 模式下（`skills/task-orchestrator/SKILL.md:21,199,225`），哪怕只是给两行小改动做一次用户要求的独立评审，按规程也必须初始化运行目录、生成快照、拉起独立子代理并在最终状态跑完整构建与全量测试套件，Token 与耗时开销偏重。

### 3. 科学计算套件（`science-coding`）：领域洞察极深，唯缺确定性硬拦截

这是整个技能库含金量最高的部分。它没有停留在泛泛的“代码整洁”口号，而是精准击中了大模型编写物理海洋与数值代码时最致命的隐性错误：
- **物理与数值不变量精准**：严格区分示踪物陆地掩膜严禁填 `0` 求导（防止近岸伪梯度尖峰，`skills/ocean-code-idioms/SKILL.md:20`）与闭合边界法向速度为 `0` 的合法物理边界条件（`skills/ocean-code-idioms/SKILL.md:21`）；严格区分二次量（如 EKE）需先插值到同一网格中心、而 C 网格散度必须直接用单元面通量差分而不能先插值（`skills/lean-sci-verification/SKILL.md:33`、`skills/ocean-code-idioms/SKILL.md:26`）；强制球面网格面积加权平均（`skills/ocean-code-idioms/SKILL.md:24`）及 Fortran/MATLAB 列主序内层循环连续访存（`skills/ocean-code-idioms/SKILL.md:38-39`）。
- **彻底根治科研工作流污染**：针对无参 `save('file.mat')` 倾倒工作区（`skills/lean-sci-verification/SKILL.md:41`）、为耦合海洋模式硬写 `program test_driver` 桩代码、以及缺少编译器/许可证时用随机数或改写语言伪造“验证通过”（`skills/lean-sci-verification/SKILL.md:12,27`）给出了清晰的红线。
- **残余局限**：
  1. **纯提示词软约束在长上下文下仍有穿透概率**：禁止创建 `test_*`、`*_v2.*`、`CHECKPOINT.md` 以及禁止执行 `sbatch`/`qsub`（`science-coding/AGENTS.md:15-17`、`skills/lean-sci-verification/SKILL.md:42`）目前完全依赖模型自觉，未利用插件系统的 `PreToolUse` Hook 做确定性拦截。
  2. **非海洋地学领域的轻微耦合**：三个技能的 `description` 均标为面向所有 *“Scientific Python, MATLAB, or Fortran”*，但 `skills/intent-crystallizer/SKILL.md:16-20,30`（“标准海洋学默认值”）与 `skills/lean-sci-verification/SKILL.md:33-35` 的示例与默认分支强绑定海洋/大气网格，其他科学计算领域（如计算化学、固体力学、天体物理）复用时需自行过滤海洋学假设。

### 4. 通用工程、文档与设计技能的具体边界检查

- **`create-commit` 的工具权限声明漏配（直接影响预期闭环）**：
  `skills/create-commit/SKILL.md:4` 声明了 `allowed-tools: Bash(git status) ... Bash(git commit *)`。但正文流程明确要求：读取未跟踪文件排查密钥（第 `17` 行）、读取根目录 `COMMIT_GUIDELINES.md`（第 `23` 行）、调用结构化提问工具确认（第 `52` 行）、以及用 `git switch -c` 建分支、推送并用 `gh pr create` 创建 PR（第 `57–61` 行）。白名单中缺少 `Read`、提问工具、`Bash(git switch *)`、`Bash(git push *)` 和 `Bash(gh pr create *)`，在严格遵循 `allowed-tools` 裁剪或预授权工具的宿主中，会导致密钥检查、分支切换或 PR 创建流程中断。
- **`docs-style` 检查脚本的能力边界**：
  `skills/docs-style/scripts/lint_docs.py:18-98,144-162` 零外部依赖、跳过了 YAML frontmatter 与行内/块级代码，实现很干净；但它实际只确定性检查 **12 条英文词汇与标题尾标点规则**（如夸大词、`whitelist/blacklist`、泛化链接文本 `click here`、拉丁缩写等）。对于十条核心原则中的主动语态、英文标题句首大写（Sentence case）、条件前置，以及非英文文档（`skills/docs-style/SKILL.md:10` 声明适用于任意语言），脚本均无法覆盖，仍完全依赖模型审校。此外，`lint_docs.py:108` 的 `LINK_DESTINATION = re.compile(r"\]\([^)]*\)")` 在遇到带括号的 URL（如部分 API 或百科链接）时会提前截断。
- **`design-guidelines` 缺少“真实视觉渲染”刚性约束**：
  该技能将《写给大家看的设计书》的 CRAP 视觉原则与《点石成金》的可用性及无障碍准则融合得非常精炼，且明确规定任何技术妥协不得放弃键盘可达性、表单标签、明度对比度和基于用途的 `alt` 文本（`skills/design-guidelines/SKILL.md:55`）。但第 `35–43` 行要求检查“眯眼观察时的视觉分组”“哪个元素最抢眼”，却没有像 `skills/task-orchestrator/references/platforms.md:24` 那样明确要求前端评审必须实际启动渲染/截图或运行对比度计算；若 Agent 仅静态阅读 HTML/Tailwind/CSS 源码，空间对齐与视觉权重的判断很容易沦为纸面推测。

### 5. 跨文件规则冗余带来的长期演进风险

为了适配子代理内联与跨平台粘贴，`right-sized-work` 的核心规则目前在 `skills/right-sized-work/SKILL.md`、`skills/right-sized-work/references/portable.md:5` 和 `skills/task-orchestrator/SKILL.md:160` **三处手动维护副本**（科学计算约束也在 `science-coding/AGENTS.md`、`lean-sci-verification` 和 `orchestration.md` 多处重复）。虽然当前文本一致性保持得很好，但缺少单源生成或一致性校验脚本，后续迭代时容易出现规则漂移。

---

## 三、提升目标达成率的第三方改进建议（按优先级排序）

1. **补齐通用层的薄常驻路由模板，并强化插件安装引导**：
   仿照 `science-coding/AGENTS.md`，在仓库根目录提供一份极简（≤25 行）的通用 `AGENTS.md` / `CLAUDE.md` 引导片段，负责在日常对话中固化 `right-sized-work` 的核心预算与阻塞汇报规则，并按需路由其他技能；同时在 `README.md:40-47` 的 Claude Code 插件安装段落直接注明 `science-coding` 需配合 `@AGENTS.md` 才能发挥前置拦截效果。
2. **修复 `create-commit` 的 `allowed-tools` 声明缺口**：
   更新 `skills/create-commit/SKILL.md:4`，补齐秘密扫描与规范读取所需的 `Read`，以及分支与 PR 流程所需的 `git switch`、`git push` 和 `gh pr create` 权限声明（或仅在纯本地提交技能中移除 `allowed-tools` 硬限制）。
3. **消除 `task-orchestrator` 在科研大文件目录与只读子代理上的摩擦**：
   - 在 `skills/task-orchestrator/scripts/state.sh:51-56` 中对超过阈值（例如 `>10 MB`）或数据后缀（`.nc`、`.mat`、`.h5`）的未跟踪文件改用 `stat`（文件大小 + 修改时间 `mtime`）代替全量 `sha1sum` 流式读取，并在 `verify.sh` 写 `checks.tsv` 时加入锁保护；
   - 让只读子代理（`brainstorming`、`planning`、`review`）直接按固定结构返回报告正文、由主代理统一落盘至 `RUN_DIR/tasks/<task-id>.md`，彻底省去子代理通过 `Bash` heredoc 跨目录写文件的沙箱弹窗与转义故障。
4. **为关键负面红线提供可选的插件 `PreToolUse` Hook**：
   在 `.claude-plugin` 体系下为 `science-coding` 增加轻量 Hook 脚本，对写入 `test_*`、`*_v2.*`、`CHECKPOINT.md`、MATLAB 裸 `save(` 以及直接调用 `sbatch`/`qsub` 做确定性拦截（除非用户显式授权），将“提示词软劝阻”升级为“宿主级硬保障”。
5. **在 `design-guidelines` 中补充渲染态核验要求**：
   在 `skills/design-guidelines/SKILL.md:35`（`Quick review`）中明确：当评审对象为前端代码且宿主具备浏览器/截图工具时，必须先渲染真实界面再执行视觉分组与对比度核查；无法渲染时须在报告首行注明“仅基于静态源码审校，视觉布局与真实明度对比未经渲染验证”。
