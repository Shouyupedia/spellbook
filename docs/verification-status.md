# 实测情况

本文记录 `multi-agent-cowork` 和 `multi-model-review` 的哪些流程在真实环境里跑过，哪些只做了静态检查。改动这些流程后，更新对应的条目。2026-12-06 及以前各次实测的过程和数据见[归档的计划记录](archive/plan.md)，之后的只记在本表。

## 按运行环境一览

每个格子写最近一次实测的日期和工具版本，过程和数据见“已实测”里对应日期的条目。“未实测”指当前的启动命令没有在真实运行里试过。各次实测用的都是 herdr-core 0.1.23。升级某个工具后，先运行 `python3 tests/local/harness-contract.py` 核对启动命令用到的选项还在，再重跑对应的格子。

| 流程 | agy | Claude Code | Codex | Pi |
| :--- | :--- | :--- | :--- | :--- |
| `multi-agent-cowork` 的代理：启动、首轮等待、`hc send` 续轮、写报告 | 2026-12-25，agy 1.6.4，内置模型，没试 `hc send` 续轮；2026-12-16，agy 1.5.31，Magpie 模型，用的是改成脚本之前的启动命令 | 未实测。2026-12-15 用 2.1.347 运行到仓库信任提示为止 | 未实测。2026-12-06 的 `REVIEW` 用的是按角色选择运行环境之前的启动命令 | 2026-12-15，Pi 1.10.0，`WORK` 和 `REVIEW` 各一个，`hc send` 续轮只在已删除的 `PROMPT` 代理上试过；不带自动审批扩展时未实测 |
| `multi-model-review` 的评审代理：启动、首轮等待、`hc send` 续轮、写报告 | 2026-12-16，agy 1.5.31，Magpie 模型，用的是改成脚本之前的启动命令 | 未实测。2026-12-15 用 2.1.347 运行到交换目录信任提示为止 | 2026-12-25，Codex 0.180.0，没试 `hc send` 续轮 | 2026-12-08，4 个评审代理，当时带 pi-automode 扩展启动；不带自动审批扩展时未实测 |
| 从调用技能到最终总结的完整流程 | 未实测 | 未实测。2026-12-06 的运行用的是之前的启动命令 | 未实测 | `multi-agent-cowork` 未实测，2026-12-15 的单模型评审运行还带着 `PROMPT` 代理；2026-12-08，`multi-model-review` |
| 信任和审批提示的上报 | 2026-12-16：`blocked`，退出码 `2`；批准后继续等待并完成 | 2026-12-15：仓库信任为 `blocked`，退出码 `2`；交换目录信任不上报状态，退出码 `5` | 未实测 | 未实测 |
| `MMR_ROLE=reviewer` 传到代理执行命令的 shell | 未实测 | 未实测 | 2026-12-25 | 未实测 |

## 已实测

2026-12-25，启动命令改由 `scripts/launch.py` 生成，用 herdr-core 0.1.23 在本仓库里各启动一个代理，任务只是运行一条 `echo` 并写报告：

- 评审代理用 Codex 0.180.0（`gpt-6.3-astra`、`low`），工作代理用 agy 1.6.4 的内置模型（`gemini-4-neon`、`low`）。两次 `hc-wait.py` 都返回退出码 `0`，报告写进了交换目录。交换目录放在仓库里，所以没有试到 Codex 往工作区外写报告。
- Codex 的报告里是 `role=reviewer`，agy 工作代理的是 `role=none`。
- 用假的 `hc` 核对过：两种角色、5 种启动方式（agy 内置模型、Magpie、Claude Code、Codex、Pi）的 10 条命令，与原来写在 `references/herdr.md` 里的逐个参数相同。
- 上面的 agy 实测之后，脚本改为启动 agy 时必须写明 `--dangerously-skip-permissions`，并核对 Magpie 模型的推理强度。改动后用真实的 `hc`、假的运行环境清单和只打印参数的 agy、Magpie 替身重新运行脚本：缺少或缩写这个选项、给 Pi 传这个选项时，退出码为 `2`；清单里没有所选的模型或强度、终端名称不合法或重名时，退出码为 `1`；agy 内置模型和 Magpie 模型各启动一次，退出码为 `0`，替身收到的参数正确。
- 没试过的：曾经拒绝写出带权限选项的命令的模型作为主代理时，是否会运行这个脚本；经脚本真实启动 Magpie 模型、Claude Code 和 Pi。

2026-12-16，在临时 Git 仓库里用 herdr-core 0.1.23 和 agy 1.5.31 验证两个技能的 Magpie 启动命令和各自的 `hc-wait.py`。终端显示的完整模型 ID 是 `magpie/gateway/agy-tui/gemini-4-hydrogen:xhigh`（`gateway` 代指网关名）。

- 带 `--dangerously-skip-permissions` 时，`hc run` 把两个终端都标为 `env`。首轮和 `hc send` 续轮都返回 `done`，退出码为 `0`，`turn` 依次为 `1` 和 `2`。工作代理的两份报告分别是 `ALPHA` 和 `BETA`，评审代理的两份报告分别是 `APPROVE` 和 `REJECT`。
- 保留默认审批时，文件夹信任和文件读写请求都返回 `blocked`，退出码为 `2`。批准后用上次返回的 `turn` 继续等待，两个代理都完成了两轮。工作代理的续轮返回 `idle`，`turn` 从 `5` 增至 `6`，退出码为 `0`，新报告已写入。

2026-12-15，用 herdr-core 0.1.23 分别运行两个技能的 Claude Code 2.1.347 启动命令（`sonnet`、`low`、`--permission-mode auto`）：

- `multi-agent-cowork` 的 `WORK` 在临时 Git 仓库询问是否信任仓库，`hc-wait.py` 返回退出码 `2`，状态为 `blocked`，消息为 `trust this folder`。
- `multi-model-review` 的评审代理询问是否信任 `--add-dir` 指定的本次交换目录。终端没有上报状态，`hc-wait.py` 等待 90 秒后返回退出码 `5`，用 `hc read` 能看到目录路径和选项。
- 两次提示的光标都停在“No, exit”。两次验证都在信任提示处停止。

2026-12-15，herdr-core 0.1.23，主代理和 3 个工作代理都在 `hc` 终端里运行 Pi 1.10.0。当时的流程还有 `PROMPT` 代理，2026-12-21 已删除：

- 在临时 Git 仓库里调用 `/skill:multi-agent-cowork`，直接指定各角色配置。终端状态栏显示，`PROMPT` 和 `WORK` 都用 `group/code`，推理强度分别为 `low` 和 `medium`；`REVIEW` 用 `gateway/stella/gpt-6.3-astra`，强度为 `low`。
- 同一个 `PROMPT` 代理分两轮为 `WORK` 和 `REVIEW` 补全上下文。`WORK` 复现并修复了 `add.py` 把整数当字符串拼接的问题。`REVIEW` 独立运行两条命令，确认 `2 3` 输出 `5`、`-4 1` 输出 `-3`，结论为 `APPROVE`。
- 派发前后的快照显示，只有 `WORK` 修改了 `add.py`，提交和暂存区都没变。主代理在总结前清理了 3 个工作终端和交换目录。

按角色选择配置（主代理在 Pi 里）：

| 流程 | 实测内容 |
| :--- | :--- |
| `multi-agent-cowork` 单模型评审 | 在临时目录通过 `/skill:multi-agent-cowork` 指定单模型评审，当时 `PROMPT`、`WORK` 和 `REVIEW` 各问模型、推理强度和运行环境，共 9 问 |
| `multi-model-review` 单独调用 | 通过 `/skill:multi-model-review` 指定 2 位新评审代理，按人分组，各问 3 项，共 6 问 |
| 命令行选项 | 核对了 3 个工具的模型列表和帮助。agy 1.5.31 列出 `--dangerously-skip-permissions`，Codex 0.177.4 列出 `--approve-for-me`、`--no-daemon` 和 `--add-dir`。两次技能调用都停在配置阶段 |

2026-12-08，herdr-core 0.1.23，主代理在 Pi 里：

| 流程 | 实测内容 |
| :--- | :--- |
| `multi-model-review` 全部经 Pi 评审 | 4 个评审代理（GPT、Gemini、Claude、DeepSeek 模型）分别评审未提交的改动和整个仓库，包括 `hc send` 的复查轮次；当时带 pi-automode 扩展启动 |
| `multi-model-review` 沿用上次的评审组合 | 带 `harness` 字段的 `reviewers.json` 写入后，下一次运行读出并作为选项，选中后不再询问模型、强度和运行环境 |

2026-12-06，herdr-core 0.1.23：

| 流程 | 实测内容 |
| :--- | :--- |
| `multi-agent-cowork` 经 Pi 派发 | `WORK` 用 Gemini 模型，改代码、跑测试、写报告；当时带 pi-auto-mode 扩展启动 |
| `multi-agent-cowork` 经 Codex 派发 | `REVIEW` 用 GPT 模型，在隔离的 hc core 上返回结论；同一个终端里用 `hc send` 做了一轮复查 |
| `multi-agent-cowork` 经新开的 Claude Code 派发 | `WORK` 和 `REVIEW` 用 DeepSeek 和 GLM 模型；对话记录里每条回复的模型和强度都与所选一致 |
| `multi-model-review` 评审未提交的改动 | 3 个评审代理（Codex、Pi、Claude Code）的首轮评审、`hc send` 的后续轮次、清理后用同样的模型重新开一次评审 |
| `multi-model-review` 的克隆和指纹 | 只在临时仓库里验证：源仓库 `.git` 只读时克隆、非默认分支、按哈希检出和生成 PR 的 diff。当时的指纹命令已由 `scripts/tree-state.py` 取代，见下面 2026-12-20 的条目 |

## 尚未实测

2026-12-21 新增的[运行环境和模型清单](multi-agent-cowork.md#运行环境和模型清单)（`scripts/harnesses.py`）只试过脚本本身，没有在真实运行里试过：

- 用真实工具试过的（macOS，Python 3.9.6，agy 1.6.1、Magpie 0.1.6963、Codex 0.178.0、Pi 1.10.0 和 Claude Code 2.1.353）：首次运行约 5 秒，查询 agy、Magpie、Codex 和 Pi，写出 `~/.cache/multi-model-review/harnesses.json`；再次运行不到 0.1 秒，文件的修改时间不变；`refresh` 重新查询并改写文件。清单列出 agy 的 8 个内置模型、43 个 Magpie 模型、43 个 Codex 模型和 59 个 Pi 模型，Claude Code 只有路径。
- 用假的工具和临时主目录试过的：
  - 再次运行不启动任何工具。工具的输出变了以后，不带参数时仍打印保存的清单，`refresh` 之后才更新。
  - 某个工具以非零退出码结束、输出里没有模型，或者超时（把上限改成 2 秒试的）时，清单记下原因，其他工具照常列出。
  - 保存的文件被截断，或者不是这个脚本写的格式时，重新获取。
  - 4 种运行环境都没装时退出码为 `1`，不保存文件；只装了 Claude Code 时不启动任何工具；保存目录不可写时退出码为 `1`。
  - Magpie 模型的 ID 本身带冒号时，仍能分出模型和推理强度。
- 没试过的：主代理是否在提问前运行脚本、是否只从清单里取选项、是否只在所选的配置出错时运行 `refresh`；Linux 和 WSL；工具没有登录或没有配置网关时实际打印什么。

2026-12-21 的这些修改只跑了 `tests/` 下的检查，没有在真实运行里试过：

- 删除 `PROMPT` 代理：主代理只按计划写 `GOAL`、`CONTEXT` 和 `SCOPE`，不读代码也不摘录代码，`WORK` 和 `REVIEW` 自己找要读的代码。没试过代理少了代码摘录后是否漏读或读错文件，以及整次运行的 token 用量。
- 你没有明确要求时，主代理不自己改文件、不自己审改动；原来几行以内的小改动由主代理自己改的例外和 `tree-state.py direct` 已删除。没试过你明确要求时，主代理是否自己改、改完是否仍交给最终评审。
- `hc-wait.py` 一次最长等 4 分钟。`tests/multi-agent-cowork-hc-wait.sh` 覆盖了到时以退出码 `4` 返回；没试过主代理是否给那次工具调用设 5 分钟以上的超时，以及主代理的提示缓存是否因此在等待之间保持有效。

2026-12-20 的这些修改只做了文中写明的局部验证，没有在真实运行里试过：

- 主代理在计划里列出仓库外的路径，全局规则要求时一次征得同意，并把同意写进代理的 prompt 和评审说明。带着 `instructions/instructions.md` 的文件访问规则运行时，代理是否不再各自请求许可。
- 修复、复查和争议的请求写成 `<名称>.r<轮次>.request.md`，`hc send` 只发指向它的一句话。
- 评审别人的代码时先告知，运行验收检查和准备依赖前先询问，评审说明标明作者并只允许只读检查。
- 两个技能的 `state.json`：主代理是否在各步骤更新它，对话压缩后是否重新读取。
- `run=<交换目录名>` 标签：在 herdr-core 0.1.23 上只用运行 `sleep` 和 `true` 的终端试过 `hc run --label`、`hc ls --all --label`、`hc kill` 和 `hc rm`，已结束的终端也能列出和删除。主代理是否在启动命令里带标签、清理时按标签列出终端、在总结里列出遗留的 `run.*` 目录，没有试过。
- 保存各角色的配置（`~/.config/multi-agent-cowork/roles.json`）并在下次运行时先问是否沿用；评审组合改存到 `~/.config/multi-model-review/reviewers.json`；主代理是否在提问前读 `references/settings.md`。
- `hc-wait.py` 的新行为只试过命令本身，用的是假的 `hc` 和真实 `hc` 上不存在的终端：没装 `hc`、输出不是 JSON 或终端不存在时退出码为 `3`，`msg` 给出原因；`HC_WAIT_LIMIT_S=3` 时 3 秒后退出码为 `4`；取值无效时退出码为 `64`。主代理是否在命令工具超时较短的宿主里设这个变量，没有试过。
- 快照和指纹改由 `scripts/tree-state.py` 计算。只试过脚本本身，用的是临时仓库（macOS，Git 2.54.0）：
  - `tests/multi-agent-cowork-tree-state.sh` 覆盖的：没有提交时记 `unborn`；干净的工作区不复制任何对象；发现改内容、改权限位、新增未跟踪文件、删除、只改暂存区和新提交，不报被忽略的文件；仓库的 `.git` 在记录前后逐文件相同，`.git` 只读时也能记录；路径带冒号和空格时正常；未跟踪文件超过 1 GB 时退出码为 `3` 且不复制，加 `--large` 后继续；标了 `assume-unchanged` 的 1.1 GB 文件同样触发退出码 `3`；仓库配置的过滤器不运行，它处理的文件有改动时仍能列出；分支引用损坏时退出码为 `1`；仓库路径以换行结尾时正常。
  - 另外手动试过的：从子目录调用、`git worktree` 建的工作区、两个工作区同时往一个交换目录记录，以及索引里有未解决的合并冲突时退出码为 `1`。
  - 没试过的：主代理在真实运行里调用它、遇到退出码 `3` 时按提示询问你；子模块和符号链接；真正装了 Git LFS 的仓库。过滤器不运行这一点只用一个自写的过滤器验证过，本机没有装 git-lfs。
- `evals/` 新增的 15 条触发用例还没有运行过。

2026-12-11 的这些修改只跑了 `tests/` 下的检查，没有在真实运行里试过：

- 主代理在 Claude Code 等命令工具默认超时较短的宿主里，是否按 `references/herdr.md` 给等待脚本的那次调用设 5 分钟以上的超时。
- 评审代理报 `INCOMPLETE` 或列出 `UNVERIFIED` 项之后，主代理补做检查、列为待定项，以及在 `multi-agent-cowork` 里不把它当阻塞问题。
- `multi-agent-cowork` 把修复轮次的细则和多模型评审的衔接移到 `references/fix-rounds.md` 和 `references/multi-model-review.md` 之后，主代理是否在该读的时候读它们。
- `science-coding` 把图的默认样式和海洋大气数据的物理约束移到 `references/figures.md` 和 `references/ocean-atmosphere.md` 之后，代理是否在画图和算诊断量前读它们。
- `docs-style` 写中文文档时是否读 `references/chinese.md` 并照做。

按角色选择运行环境之后：

- 经 Claude Code 完整运行两个技能，包括读取含 `"harness": "claude"` 的评审组合、确认目录信任后执行任务、传递 `MMR_ROLE`、写报告和用 `hc send` 复查。
- 交互回答配置问题后直接派发，以及混用不同运行环境的流程。Codex 往工作区外的交换目录写报告尚未实测。
- 读取含 `model`、`effort` 和 `harness` 的完整组合，忽略缺少 `harness` 的旧组合，以及遇到不可用配置时只重问受影响的项。

- 从调用技能到最终汇报的完整 agy 流程。上面的 Magpie 实测只覆盖启动、等待、续轮和报告。2026-12-10 在 WSL 里用 `--dangerously-skip-permissions` 启动 agy 1.5.28：hc 把文件夹信任问题报告为 `blocked`，`msg` 是 `Trust this folder?`；确认信任后，每次模型请求都被服务端以 HTTP 403 拒绝（账号被停用）。这时终端保持 `idle`，`hc-wait.py` 等满 9 分钟后返回退出码 `4`，报告文件没有生成。

`multi-agent-cowork`：

- 没装 `hc` 时提醒并停止；多轮修复时每轮写新的报告文件，重新启动的代理换新名称。
- 评审要求修改后先向你汇报问题和修改计划、等你回答，以及自主修复最多连续 3 轮。
- 主代理不在自己的会话里改文件，改动再小也派给 `WORK` 代理；评审后的修复一律交给 `WORK` 代理，包括原代理终端丢失后新开 `WORK` 代理修复，以及最终评审选多模型时不在主会话里修。
- 同时派发多个 `WORK`，统一用一组模型、强度和运行环境，以及并行之后按文件归属分配修复轮次。
- 最终评审选多模型。
- 经 Pi 派发时不带任何自动审批扩展启动。
- 科学代码的规则块改为让代理读文件后，代理是否照读。

`multi-model-review`：

- 以克隆为评审对象的真实评审，包括从远端拉取 PR。
- 有确认的阻塞问题时先向你汇报问题和修改计划、等你回答，以及自主修复最多连续 3 轮。
- 经 Pi 评审时不带任何自动审批扩展启动。
- 角色守卫：`MMR_ROLE=reviewer` 是否传到 agy 和 Pi 里执行命令的 shell。
- 按 `assets/brief-template.md` 写评审说明、评审代理按 `assets/report-template.md` 写报告，以及按评审对象选用 `references/criteria-plan.md` 或 `references/criteria-implementation.md`。

## 用来重跑的示例仓库

实测尽量在同一个示例仓库上做，前后的结果才能比较。它有两个互不相关的错误，可以用来试单个任务、并行派发和修复轮次：

```bash
mkdir cowork-fixture && cd cowork-fixture && git init -q
printf 'import sys\n\nprint(sys.argv[1] + sys.argv[2])\n' > add.py
printf 'import sys\n\nprint(int(sys.argv[1]) + int(sys.argv[2]))\n' > sub.py
git add . && git commit -qm init
```

`python3 add.py 2 3` 应输出 `5`，现在输出 `23`；`python3 sub.py 5 3` 应输出 `2`，现在输出 `8`。按下面的顺序补上还没实测的流程，每条跑完后更新上面的表和清单：

1. 带着全局指令用 `multi-agent-cowork` 修 `add.py`，不提别的要求，选单模型评审：看主代理是否把这一行的改动也派给 `WORK` 代理、自己不读代码也不审，以及完整流程，仓库外的路径是否只问一次，代理是否不再各自请求许可。
2. 还原后再修一次，明确要求主代理自己改：看它是否自己改，改完是否仍派 `REVIEW` 评审。
3. 同一个任务，评审要求修改之后：看先汇报再修复、请求文件，以及自主修复最多连续 3 轮。
4. 同时修 `add.py` 和 `sub.py`：看并行派发两个 `WORK`，以及按文件归属分配修复。
5. 最终评审选 2 个评审代理的多模型评审。
6. 把修复推成一个 PR，用 `multi-model-review` 评审它：看克隆、指纹和从远端拉取。
