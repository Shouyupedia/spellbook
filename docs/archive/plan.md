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

- `WORK` 派给 Pi，模型 `magpie/gateway/agy-cli/gemini-4-neon`，`--thinking high --auto-mode auto`：84 秒完成，复现失败、改一行、重跑测试、写报告，没有被拦或询问。门禁：`git status` 只有 `calc.py`。第一次运行因网关侧模型问题拖了 5 分多钟，按用户要求停掉重测。
- `REVIEW` 派给 Codex，`gateway/stella/gpt-6.1-sol`，`xhigh`：`hc-wait.py` 一次调用等了 42 秒，返回 `APPROVE`。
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

## 7. 新增 `multi-model-review` 技能（已完成，已做实测）

2026-12-06 参考 [ZeroClover/Skills 的 multi-model-review](https://github.com/ZeroClover/Skills/tree/master/skills/multi-model-review) 新增 `skills/multi-model-review/`，单独作为一个插件。

- 只能显式调用：`SKILL.md` 设 `disable-model-invocation: true`，`agents/openai.yaml` 设 `allow_implicit_invocation: false`。
- 调用后先问评审代理数目（至少 2 个），再先问完所有评审代理的模型、后问完所有强度，每个问题标明“评审代理 i/N”，每次提问不超过提问工具的上限。
- 所有评审代理都经 herdr-core 派发，包括 Claude 模型（新开 Claude Code），与 `task-orchestrator` 的 Claude 走本地子代理不同。
- 参考实现用 `herdr agent start` 和一个约 50 KB 的 `review_run.py` 管理运行、版本戳和报告头校验；这里改用本仓库已有的 `hc` 启动命令和 `hc-wait.py`，报告格式在 `task-orchestrator` 的 `REVIEW` 字段基础上加了 `REVIEWER` 字段、`to-confirm` 一类和 `INCOMPLETE` 结论，`BLOCKERS` 改名为 `UNVERIFIED`。没有照搬 OpenSpec 的提案和实现两个阶段。
- `hc-wait.py` 复制了一份，`tests/multi-model-review-sync.sh` 检查与 `task-orchestrator` 的一致。

同日实测：评审本次改动，3 个评审代理分别为 Codex `gateway/stella/gpt-6.2-astra`、Pi `magpie/gateway/agy-cli/gemini-4-neon`、Claude Code `workbuddy/deepseek-v4.1-flash`，强度都是 high，分别用时约 103、282、约 280 秒，都写出了有效报告。

- 用户发现第一版每次只问两个评审代理的模型和强度，选 3 个时看不出后面还有，改为先问完所有模型再问完所有强度，并标明“评审代理 i/N”。
- Codex 第一次在本仓库运行时询问是否信任文件夹，经用户同意后确认；Claude Code 这次没有询问交换目录的信任。
- Pi 读评审材料里的 `SKILL.md` 时，屏幕显示成 `[skill] ...`，但它没有主持评审或启动终端。
- 评审意见核实后修改：`git status --short` 发现不了已改文件被再次改写，改为工作区指纹；每轮报告用新路径 `<name>.r<round>.md`；修复后重跑验收并重算指纹；缺 `hc` 时直接请用户安装，不再换模型；清理改在没有后续轮次之后；提问遵守工具的题数和选项数上限；Pi 的 `--help` 失败不算没装扩展；测试脚本加执行权限；`evals/README.md` 改为四个插件；小节引用改用名称。
- 不改：`references/herdr.md` 和 `task-orchestrator` 的同名文件大部分相同，为了能单独安装有意复制，只有 `hc-wait.py` 有一致性检查。

复查（同日，用同样的 3 个模型新开一次评审，因为第一次的评审代理已清理）：指纹前后一致，3 份报告有效，1 个要求修改、2 个通过。核实后再改：复查轮次只要求被问到的评审代理交报告，"至少 2 份"只用于第一轮；PR 和提交范围在临时 worktree 里评审；指纹改为 `HEAD`、暂存区树和工作区树（临时索引 `git add -A` 后 `write-tree`）三个哈希，能发现权限位和暂存区改动，命令失败时整体失败，还能用两棵树的 diff 列出变化的文件；报告要五个字段齐全才算有效；`hc` 在一开始检查；Codex 配置的模型走 Codex；候选模型不足两个时补一个。

第 2 轮完整复查（`hc send` 给原评审代理，报告写到 `.r2.md`）：指纹前后一致，1 个要求修改、2 个通过。核实后再改：临时 worktree 在删交换目录之前删除，有改动时先问用户；提交范围、分支和 PR 总是用干净的临时 worktree，这类目标只评审不修复；指纹说明不覆盖子模块内部和换行符规范化，`.git` 不可写时问用户是否继续；提交变化时用 `git log --stat` 列出文件；有临时 worktree 时也记录用户工作区的指纹；`herdr.md` 和 README 的路线说明加上 Codex 配置的模型。

第 3 轮定向复查：指纹前后一致，1 个要求修改、2 个通过。阻塞问题是 `.git` 只读的沙箱里建不了临时 worktree，改为这时用克隆。另外修了：指纹失败时已打印的哈希不算数；变化的文件在指纹不同的那个工作区里查，提交变化时直接比较两个提交（也覆盖提交回退）；用户不同意强制删除脏 worktree 时保留它和交换目录；非 Git 目标也可以修复；`herdr.md` 引用 `SKILL.md` 的指纹限制；README 两条列表项被连在一行。

第 4 轮定向复查：指纹前后一致，2 个要求修改、1 个通过。临时 worktree 加克隆兜底这套设计每修一处就冒出新的边界问题（克隆按分支名检出会失败、克隆里的改动清理时不询问、克隆目标仍可修复、克隆时没记录用户工作区指纹），所以改为提交范围、分支和 PR 一律用克隆：不写源仓库的 `.git`，也没有 `git worktree remove` 的清理顺序问题；按提交哈希检出；克隆有改动时清理前询问用户；克隆目标只评审不修复。已在临时仓库验证：源仓库 `.git` 只读时照样能克隆、非默认分支、源仓库的未提交改动不会带进克隆。驳回一条：评审代理说 `SKILL.md` 里检出命令的子命令是乱码，但文件里的字节是正确的单词，是显示时的替换。

第 5 轮复查：指纹前后一致，1 个要求修改、2 个通过。再改：克隆里解析不了分支名，也用不了 `gh pr diff`，改为主代理在用户仓库里生成 `<dir>/target.diff` 给评审代理；清理前用指纹判断克隆有没有变化（`git status` 看不出提交移动）；如实说明算用户工作区指纹会往 `.git` 加无引用的对象、可能刷新索引，但暂存内容不变。

第 6 轮复查：指纹前后一致，1 个要求修改、2 个通过（评审代理 2 无意见）。再改：基准和头部只解析一次成哈希，克隆、diff 和 brief 都用这两个哈希，避免中途分支被推进导致 diff 和克隆不一致；只给分支时基准取它和默认分支的合并基点；PR 的两端只拉进克隆，diff 在克隆里按哈希生成，用户仓库不拉取；克隆指纹算不出来时清理前也要问用户；README 运行要求补上评审 PR 需要 `gh`。已在临时仓库验证 PR 流程：克隆里按哈希检出和生成 diff，diff 只含 PR 自己的改动，用户仓库没有 `FETCH_HEAD`。

用户要求完成后自己再审一遍。自审发现并修改：评审代理空闲时弹出的问题（本次 Claude Code 在轮间询问是否启用新装的插件）会让 `hc send` 被拒，原规则只写了答完后等待，而空闲的评审代理不会开始新的一轮，照做会白等，主代理这次就白等了几分钟才停掉；改为这种情况答完后直接重发。另外：Claude Code 的信任询问改为“可能会问”（两次实测都没问）；`gh pr view` 加取 `baseRefName`；克隆里没有被忽略的依赖，验收前可能要先安装；清理时只在有克隆时才算克隆指纹；README 里 diff 的生成位置和 plan 里的提问流程描述跟上当前做法。

第 7 轮复查（覆盖第 6 轮修复和自审改动，3 个评审代理都参加）：指纹前后一致，3 个都通过。核实后修了 4 条非阻塞意见：`herdr.md` 的清理条件只看“克隆有改动”，会推翻用户在指纹算不出来时选择保留的决定，改为按用户的选择；PR 拉取后若缺少已解析的哈希（中途被强制推送），重新解析再拉；默认分支取远端的 HEAD，合并基点等于头部（diff 为空）时问用户基准；README 里交换目录“一律删除”和 Claude Code“每次都问”的措辞。

第 8 轮定向复查（评审代理 1 和 3）：指纹前后一致，都通过。修了 3 条非阻塞的措辞问题：第 1 步“只解析一次”和后面的重新解析矛盾，改为“此后用哈希、不用分支名”；默认分支不再写死远端名 `origin`，改用 `git remote show <remote>` 取当前值，因为本地记录的远端 HEAD 可能过时。

第 9 轮定向复查（评审代理 1 和 3）：指纹前后一致，都通过，复查到此结束。留下 4 条非阻塞意见，都在“只给分支时用默认分支的合并基点作基准”这一句：远端不可达或没有 HEAD 时怎么办、有多个远端时用哪个、`git remote show` 不更新远端分支的提交所以可能把已合并的分支当成未合并、“此后不用分支名”和拉取时仍用分支名的措辞冲突。这些情况的结果都会体现在 brief 写明的基准上，用户可以纠正。根治的办法是只给分支时直接问用户基准。

按用户同意的建议，只给分支名时不再自动取默认分支的合并基点，改为在问评审代理数目的同一次提问里问用户基准，第 9 轮留下的 4 条意见随之消失；第 1 步说明分支名和 PR 名只用于拉取，克隆、检出和 diff 都用哈希。之后用同样的模型新开一次评审复查（DeepSeek 的强度按用户要求改为 xhigh）。

第 3 次评审（新开，Codex `gpt-6.2-astra` high、Pi `gemini-4-neon` high、Claude Code `deepseek-v4.1-flash` xhigh）第 1 轮：指纹前后一致，1 个要求修改、2 个通过。核实后修改：用户写两个点的提交范围时保留两个点（三个点会漏掉基准一侧的删除）；未提交改动分别给出暂存和未暂存的 diff（`git diff HEAD` 看不到“暂存后又把文件改回原样”的改动）；只有一个模型系列时不要求相邻评审代理换系列；PR 从基准仓库拉取，地址取 PR 的 `url` 去掉 `/pull/<n>`（fork 的工作副本里不是 `origin`）；启动时的信任询问答完后继续等待（上一轮拆分规则时漏掉了这种情况）；本条目对报告格式的描述补全。前两条在临时仓库复现过。

第 2 轮定向复查（评审代理 1 和 3）：指纹前后一致，1 个要求修改、1 个通过。再改：`gh pr view` 按用户给的原样（链接或编号）传入，一次调用取齐包括 `url` 在内的字段（第 3 步重新解析时再调用），避免完整链接被截成编号后在 `gh` 的默认仓库里找到另一个同号 PR；拉取 PR 优先用用户仓库里指向基准仓库的远端，沿用它的 SSH 或 HTTPS 访问方式；验收日志只测磁盘上的文件，暂存后又改回原样的改动不在其中时要在 brief 里说明；README 的换系列规则加上“有多个系列可选时”。

第 3 轮定向复查（评审代理 1 和 3）：指纹前后一致，都通过。评审代理 3 指出 `gh pr view` 写成“调用一次”又和第 3 步的重新解析矛盾，改为“一次调用取齐字段，第 3 步重新解析时再调用”，由评审代理 3 第 4 轮确认。

未验证：以克隆为评审对象的真实评审（包括从远端拉取 PR）；修改后的提问流程在真实调用里的表现；指纹命令只在临时仓库里验证过权限位和暂存区两种情况。

## 8. `task-orchestrator` 的最终评审可选多模型（已完成，未实测）

2026-12-06 完成。`Choose models` 改为先在一次提问里问 `WORK` 的模型、强度和评审方式，评审方式的选项是“单模型”和“多模型 2、3、4 个评审代理”（可填更多），把评审代理数目并进同一个问题，省掉一次提问。之后单模型再问 `REVIEW` 的模型和强度，选项从和 `WORK` 所选模型不同的系列开始（分成两次提问后才做得到）；多模型则按 `multi-model-review` 的 `Ask for the reviewers` 问每个评审代理，所有问题都在第一次派发前问完。

- 只有装了 `hc`，并且 `<skill-dir>/../multi-model-review/SKILL.md` 存在时才问评审方式。插件的 `source` 是 `./`，插件缓存里有整个仓库，所以只装 `task-orchestrator` 插件也满足。
- `multi-model-review` 设了 `disable-model-invocation: true`，Claude Code 的 `Skill` 工具加载不了它，所以主代理直接读它的 `SKILL.md`；它的 `description` 加上“在 task-orchestrator 里选多模型评审”也算显式调用。
- 新增 `Multi-model review` 小节，写明沿用本次编排已定下的内容：评审对象是本次改动，验收由 `multi-model-review` 自己跑，评审代理不再重问，它的 `Cleanup` 放在 `Final REVIEW` 之前，确认的阻塞问题照 `Fix rounds` 交给做改动的代理修、不问用户修哪些，最后只写一份编排总结。
- `tests/multi-model-review-sync.sh` 新增检查：`task-orchestrator` 以 `multi-model-review's "<小节>"` 形式引用的小节名，都是 `multi-model-review` 的 `##` 标题。

未验证：没有用多模型评审跑过一次完整编排。
