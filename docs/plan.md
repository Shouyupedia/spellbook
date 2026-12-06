# 待办计划

这里记录已经确定要做、但暂时搁置的修改。每项写明要做什么、什么时候做，以及动手前要先确认的事。

## 1. 两个科学守卫技能去重或合并（已完成）

2026-11-28 已将 `artifact-checkpoint-guard` 并入 `lean-sci-verification`，同步更新了 `.claude-plugin/marketplace.json`、`science-coding/AGENTS.md`、两份 `README.md` 与评测场景配置，并保留 `references/orchestration.md` 中的 Science CONSTRAINTS 逐字附加块。

## 2. 运行目录的清理机制（已完成）

2026-11-29 已新增 `skills/task-orchestrator/scripts/prune-runs.sh`，由用户手动运行，`init-run.sh` 不会自动调用。它默认只列出超过 30 天（`--days <n>` 可改）的运行目录，加 `--apply` 才删除；只处理名称符合 `init-run.sh` 格式、含 `checks.tsv` 且不是符号链接的目录，按目录自身的修改时间判断天数。`tests/task-orchestrator-scripts.sh` 已覆盖运行目录根不存在、为空或是普通文件，根目录和仓库名都带空格，相对路径的 `TASK_ORCHESTRATOR_HOME`，错误参数，以及各类不该删除的目录。符号链接一项在 `ln -s` 只会复制的环境（如默认设置的 Windows Git Bash）中跳过。Windows Git Bash 尚未实测。`SKILL.md` 的 `Run directory` 小节已加一句说明。

## 3. opencode 格式的子代理定义（已完成）

2026-11-29 已新增 `skills/task-orchestrator/agents-opencode/`，6 个文件按 OpenCode V2 格式写成（`description`、`mode: subagent`、`permissions`，不写 `model`），`description` 和正文与 `agents/` 一致。

- 安装到 agents 目录下的 `task-orchestrator/` 子目录，代理名带前缀，例如 `task-orchestrator/review`，避免和用户已有的同名代理冲突，也不会被 `cp` 覆盖掉别的文件。
- `brainstorming`、`planning`、`review` 禁用 `edit`，保留 `shell` 写报告；6 个代理都禁用 `question` 和 `subagent`。
- 三个只读代理（两个目录都改了）写报告的示例同时给出 bash heredoc 和 PowerShell here-string，因为 opencode 在 Windows 上的 shell 是 PowerShell。
- 根目录 `README.md` 的 opencode 小节加了复制命令。`references/platforms.md` 改为装了就按任务类型选用，否则用 `general`，并禁止使用内置的 `explore`：它的指令禁止写任何文件，包括任务报告。
- `tests/task-orchestrator-scripts.sh` 新增检查：两个目录的文件名相同，`description` 行和 frontmatter 之后的正文逐字一致，正文里的 `---` 行也参与比较。

实测环境：Windows，opencode 命令行 v2.2.5，后台服务 v2.4.2。

- 放进项目的 `.opencode/agents/task-orchestrator/` 后，`opencode debug agents` 列出 `task-orchestrator/brainstorming` 等 6 个代理，权限规则按预期加载。`opencode reload` 刚返回时列表还是空的，5 秒后才出现。
- 派发 `task-orchestrator/review` 能正常启动，它的工具列表里没有 `edit` 和 `write`，`shell` 仍在。
- PowerShell 7.7 里用单引号 here-string 加 `Set-Content` 写报告可行；正文里以 `'@` 开头的行会提前结束 here-string，和 heredoc 遇到单独一行 `REPORT` 一样。

未验证：

- 只读代理能否通过 `shell` 写仓库文件。权限上允许，测试时代理按 prompt 拒绝执行，没有实际写入；仓库未被修改仍要靠编排器的基线对比确认。
- 路由器是否按 prompt 首行的 `TASK_TYPE` 为这些代理选模型，需要在网关日志里确认。
- 全局目录 `~/.config/opencode/agents/task-orchestrator/` 未实测。测试用的项目目录已删除。

同日还处理了一个原有问题：这台机器的 PowerShell 里，`bash` 指向 WSL 的 `C:\WINDOWS\system32\bash.exe`。实测用它调用脚本时，Windows 绝对路径里的反斜杠被吃掉，`state.sh` 退出码为 1；用相对路径能跑，但运行目录建在 WSL 的 home 下，同一工作区的指纹也和 Git Bash 算出的不同，门禁的 `STATE` 比对和 `SKIPPED` 复用都会失效。`references/platforms.md` 新增 Windows PowerShell 一条：用 Git Bash 的完整路径调用三个脚本，运行目录写成 `C:/Users/...`，基线在 Git Bash 里重定向。实测这样做时，`verify.sh` 第二次运行返回 `SKIPPED`，`checks.tsv` 里的日志路径是 `C:/Users/...`，`C:\`、`C:/`、`/c/` 三种写法得到同一指纹；基线在 PowerShell 7.7 里用 `>` 重定向时字节不变，在 Windows PowerShell 5.1 里会变成带 BOM 的 UTF-16，所以统一在 Git Bash 里重定向。另外派发了一个 `task-orchestrator/review` 子代理，prompt 里的 `VERIFY` 和 `STATE` 按这种写法给出：它通过 `VERIFY` 跑了一项检查，`checks.tsv` 记下 exit 0；报告按正文的说明用 PowerShell here-string 加 `Set-Content` 写成，没有 BOM；它报告的 `STATE` 与之后主代理算出的一致，和基线相比仓库里没有它改动的文件。没有跑过完整的多阶段编排。

## 4. 按任务类型固定 harness、模型和推理强度（待实施）

2026-12-06 注：第 5 项把任务类型减为 `WORK` 和 `REVIEW`，并删除了 `state.sh`、`verify.sh` 和运行目录。下文提到的 `IMPLEMENTATION`、`DEBUGGING` 试点、`state.sh` 基线、`verify.sh` 检查记录和 `RUN_DIR` 已不存在，实施前按新流程重定。

现有网关只能选模型。计划由 `task-orchestrator` 决定每类任务使用哪个官方 harness（运行模型和工具的程序）、哪个模型，以及哪档推理强度（`effort`）。目标是让同类任务每次都用指定组合，例如让 `REVIEW` 使用不同于 `IMPLEMENTATION` 的模型做独立审查。是否更快或更省，需要实测。

在技能内维护一张 `TASK_TYPE → harness / model / effort` 映射表，作为派发器选取组合的唯一依据；具体取值待定。主代理只判断任务类型，通过一个 MCP 工具 `dispatch(task_type, task_prompt)` 派发任务。派发器查表后，用目标 harness 支持的参数显式指定模型和 `effort`。指定组合不可用时，报告失败原因，不静默改用其他组合。

实施时，更新 [编排规则](../skills/task-orchestrator/SKILL.md) 和 [平台派发说明](../skills/task-orchestrator/references/platforms.md)：保留提示词首行的 `TASK_TYPE`，把“不指定模型”改为“主代理不选模型，派发器按表指定”。保留现有的任务范围、独立审查、`state.sh` 基线和 `verify.sh` 检查记录，不为不同 harness 各建一套验收流程。

先选 `DEBUGGING` 试点。开始前确认目标 harness 接受所选模型和强度，实际调用不会被旧网关改写；同时确认它能在指定工作区运行检查，并向仓库外的 `RUN_DIR` 写报告和日志。扩展到其他任务类型前，再验证并行派发、超时处理，以及只读任务不能修改仓库的权限约束。

用同一批可复现的历史缺陷做对照：固定起始代码、模型、推理强度和验收条件，分别通过现有子代理和 MCP 调用的官方 harness 完成任务。比较首次通过验收的比例、从派发到验收通过的总耗时，以及每个通过任务的成本，再决定哪些任务类型值得切换。

## 5. 按奥卡姆剃刀缩减 `task-orchestrator`（已完成，未实测）

2026-12-06 完成。依据是 `~/.cache/task-orchestrator` 里 13 次运行的记录：80 份任务报告中 40 份是评审，`BRAINSTORMING` 没用过，200 条检查记录里报告提到 `SKIPPED` 的只有 6 处，一次运行的 3 轮“修复 → 测试 → 复审”用了 9 个冷启动子代理。

- 任务类型从 6 种减为 `WORK` 和 `REVIEW`。设计和计划由主代理自己做；`WORK` 负责实现、配套测试和修复。
- 验证从三层减为一次最终 `REVIEW`。主代理的门禁只用 `git status --short` 核对改动范围，不再逐块读 diff。
- 删除 `scripts/` 下的 4 个脚本、`checks.tsv` 台账、基线、运行目录、`progress.md` 和任务报告文件。验收检查由最终评审在最终代码上跑一次；检查很慢时由主代理跑一次，把日志路径交给评审。
- 子代理的最终回复就是报告。规则和回复格式写在 `agents/work.md` 和 `agents/review.md` 里，不再每次派发都贴一遍 CONSTRAINTS 块；宿主没加载这些定义时，prompt 里加一行让子代理先读对应文件。
- 修复轮次续用原来的实现者和评审者，不再冷启动新的子代理。
- prompt 模板从 9 段减为 4 段（`TASK_TYPE`、`GOAL`、`CONTEXT`、`SCOPE`）。
- `tests/task-orchestrator-scripts.sh` 改为 `tests/task-orchestrator-sync.sh`，只保留规则同步、两份代理定义一致和插件清单的检查。

这次修改取代第 2 项的 `prune-runs.sh` 和第 3 项的 6 个代理文件。

代价：

- 长运行在上下文压缩后没有磁盘记录可查。
- 测试不再由另一个子代理独立编写，测试质量只靠最终评审把关。
- 按旧类型名匹配的网关规则要改成 `WORK` 和 `REVIEW`。

未验证：没有用新流程跑过一次完整编排，耗时和 token 的实际降幅未测。科学代码的规则块从逐字粘贴改为让子代理读文件，子代理是否照读也未测。

