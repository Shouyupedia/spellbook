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

## 4. 按任务类型固定 harness、模型和推理强度（已由第 6 项取代）

2026-12-06 注：第 5 项把任务类型减为 `WORK` 和 `REVIEW`，并删除了 `state.sh`、`verify.sh` 和运行目录。下文提到的 `IMPLEMENTATION`、`DEBUGGING` 试点、`state.sh` 基线、`verify.sh` 检查记录和 `RUN_DIR` 已不存在。第 6 项改为每次编排前由用户选模型，经 herdr-core 派发给 Codex 或 Pi，不需要自建 MCP 派发器；下文保留作为原始设想。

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

## 6. 按用户选的模型分派到 Codex、Pi 或本地子代理（`herdr` 分支，已做简单实测）

2026-12-06 在 `herdr` 分支实现，取代第 4 项的 MCP 派发器。本机装的是 herdr-core 0.1.23（命令 `hc`），不是旧版 `herdr` 终端复用器，两者命令不同。

- 每次编排第一次派发前，主代理一次性询问 `WORK` 和 `REVIEW` 各用哪个模型和推理强度。GPT 模型交给 Codex，Gemini 模型交给 Pi，两者都经 herdr-core 在独立终端里运行；Claude 和其他模型用本地子代理，Claude Code 里按别名设置 `model`，并设置 `effort`。
- 流程写在 `references/herdr.md`：prompt 写进 `~/.cache/task-orchestrator/herdr/run.*/` 下的文件，`hc run --bg --no-notify` 启动时把任务作为第一条消息传入，再用 `scripts/hc-wait.py` 等结果、读报告文件；修复轮次用 `hc send` 续用同一个代理。
- 新增 `scripts/hc-wait.py`。`hc wait` 在代理启动后、开始任务前报告 `idle` 时会立即返回；代理每次停止工作（包括进入 `blocked`）轮次加一。脚本一直等到轮次超过传入值，按完成、需要人回答、出错、超时、启动无响应五种情况给出退出码。
- 代理定义改为：任务指定了报告文件时写到那里，否则仍以最终回复为报告。
- 起初用 hc 模板固定每种类型的模型，并让 Antigravity 做 `WORK`。模板只能写死模型，而且 `~/.config` 对 Claude Code 是读取禁区，模板只能由用户自己安装，所以改为启动时直接给出命令，Antigravity 也不再使用。

实测（隔离的 hc core，`HC_SESSION` 和 XDG 路径都指向临时目录；测试仓库是 `/tmp` 下一个带错误 `add` 函数和一条 unittest 的小仓库）：

- `WORK` 派给 Pi，模型 `magpie/orbit/agy-cli/gemini-4-neon`，`--thinking high --auto-mode auto`：84 秒完成，复现失败、改一行、重跑测试、写报告，没有被拦或询问。门禁：`git status` 只有 `calc.py`。第一次运行因网关侧模型问题拖了 5 分多钟，按用户要求停掉重测。
- `REVIEW` 派给 Codex，`orbit/stella/gpt-6.1-sol`，`xhigh`：`hc-wait.py` 一次调用等了 42 秒，返回 `APPROVE`。
- 修复轮次：对同一个评审终端 `hc send`，再 `hc-wait.py review-1 1`，23 秒后返回，报告被覆盖。
- Codex 在未信任的仓库里先显示信任问题，期间不报告状态；`hc send --if idle` 会拒绝发送，不会误按回车替用户答应。信任是用户经提问同意后才答的。
- 自动模式拦下了两种做法：替用户回答 Codex 的信任问题，以及不带审批层启动 Pi。因此 Pi 一律带 pi-auto-mode 扩展启动。`~/.pi/agent/settings.json` 里原来登记的 `../../AutomodeForPi` 路径已不存在，经用户同意改为 `../../agent-auto-mode`。

测试结束后删除了测试终端、隔离 core 的目录、测试仓库和交换目录，并从 `~/.codex/config.toml` 里删掉了测试仓库的信任记录。

真实任务试运行（同日，本仓库 `herdr` 分支，给 `scripts/hc-wait.py` 加回归测试）：

- 按 `Choose models` 一次问了四个问题，用户选 `WORK` 用 Claude、medium，`REVIEW` 用 Pi 的 `gemini-4-neon`、high。
- `WORK` 走本地子代理：`general-purpose`，`model: opus`，`effort: medium`，约 1 分钟新增 `tests/task-orchestrator-hc-wait.sh`，10 项检查通过，没有改 `hc-wait.py`。门禁：新增路径只有这个文件，`hc-wait.py` 哈希不变。
- `REVIEW` 走用户自己的 hc core：第一次启动 Pi 立即退出，`hc-wait.py` 返回 3。原因是 hc core 启动时捕获的环境里 `node` 是系统的 v18，Pi 1.8.0 需要更新的 Node；主代理的 shell 用的是 nvm 的 v26。改为启动时用 `env PATH="$PATH"` 把主代理的 `PATH` 传给工人，重启后 143 秒返回 `APPROVE`，两项验收测试都通过，另有 3 条非阻塞意见。`references/herdr.md` 的两条启动命令都加了这一点。
- 一次提问里问不出“按 `WORK` 的回答调整 `REVIEW` 的选项顺序”，`SKILL.md` 改为 `REVIEW` 的选项从另一系列的模型开始。

未验证：Codex 路线在用户自己的 hc core 上运行、主代理自身运行在 hc 终端里的情况、并行派发、多轮修复的完整编排。

第二次真实任务（同日，修 `hc-wait.py` 测试的三条非阻塞意见，测试非 Claude 模型是否被正确使用）：

- 用户选 `WORK` 用 `workbuddy/deepseek-v4.1-flash`、high，`REVIEW` 用 `workbuddy/glm-5.4`、xhigh。按当时的规则这两个“其他模型”应走本地子代理，但 `Agent` 工具只能指定 Claude 的别名，指定不了它们。经用户提议，改为经 herdr-core 新开 Claude Code，以 `--model`、`--effort`、`--permission-mode auto` 启动；Claude Code 从自己的 `~/.claude/settings.json` 读网关设置。规则相应改为：GPT 走 Codex，Gemini 走 Pi，Claude 走本地子代理，其他模型走新开的 Claude Code。
- `WORK`：第一次启动时任务没发出去，原因是 Claude Code 的 `--add-dir` 接受多个值，把任务行当成了第二个目录；之后用 `hc send` 补发，59 秒完成，`hc-wait.py` 和测试各改一处，测试增加到 15 项，全部通过。门禁：只改了这两个文件。启动命令已改为在任务行前加 `--`。
- `REVIEW`：438 秒，`APPROVE`，两项验收测试通过，评审没有改文件（前后哈希一致）。另有 2 条非阻塞意见：测试里的 `2>/dev/null` 会吞掉脚本失败时的 traceback；`bad-after` 用例带了一行永远读不到的场景。评审报告里写同步测试有 17 项，实际是 15 项，属于计数错误。
- 模型核实：`WORK` 工人的对话记录里 40 条回复都是 `"model":"workbuddy/deepseek-v4.1-flash"`、`"effort":"high"`；`REVIEW` 工人的 27 条回复都是 `"model":"workbuddy/glm-5.4"`、`"effort":"xhigh"`；两者启动横幅分别显示 `workbuddy/deepseek-v4.1-flash with high effort` 和 `workbuddy/glm-5.4 with xhigh effort`。上一次的本地子代理（`model: opus`）10 条回复都是 `group/claude-opus`。
- Claude Code 每个新会话都会询问是否信任 `--add-dir` 加入的交换目录，期间不上报状态，`hc-wait.py` 按设计在 90 秒后以 5 退出。两次都经用户同意后才回答。

未验证：Codex 路线在用户自己的 hc core 上运行、主代理自身运行在 hc 终端里、并行派发、多轮修复的完整编排。
