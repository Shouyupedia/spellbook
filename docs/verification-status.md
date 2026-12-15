# 实测情况

本文记录 `multi-agent-cowork` 和 `multi-model-review` 的哪些流程在真实环境里跑过，哪些只做了静态检查。改动这些流程后，更新对应的条目。2026-12-06 及以前各次实测的过程和数据见[归档的计划记录](archive/plan.md)，之后的只记在本表。

## 已实测

2026-12-16，在临时 Git 仓库里用 herdr-core 0.1.23 和 agy 1.5.31 验证两个技能的 Magpie 启动命令和各自的 `hc-wait.py`。终端显示的完整模型 ID 是 `magpie/gateway/agy-tui/gemini-4-hydrogen:xhigh`（`gateway` 代指网关名）。

- 带 `--dangerously-skip-permissions` 时，`hc run` 把两个终端都标为 `env`。首轮和 `hc send` 续轮都返回 `done`，退出码为 `0`，`turn` 依次为 `1` 和 `2`。工作代理的两份报告分别是 `ALPHA` 和 `BETA`，评审代理的两份报告分别是 `APPROVE` 和 `REJECT`。
- 保留默认审批时，文件夹信任和文件读写请求都返回 `blocked`，退出码为 `2`。批准后用上次返回的 `turn` 继续等待，两个代理都完成了两轮。工作代理的续轮返回 `idle`，`turn` 从 `5` 增至 `6`，退出码为 `0`，新报告已写入。

2026-12-15，用 herdr-core 0.1.23 分别运行两个技能的 Claude Code 2.1.347 启动命令（`sonnet`、`low`、`--permission-mode auto`）：

- `multi-agent-cowork` 的 `WORK` 在临时 Git 仓库询问是否信任仓库，`hc-wait.py` 返回退出码 `2`，状态为 `blocked`，消息为 `trust this folder`。
- `multi-model-review` 的评审代理询问是否信任 `--add-dir` 指定的本次交换目录。终端没有上报状态，`hc-wait.py` 等待 90 秒后返回退出码 `5`，用 `hc read` 能看到目录路径和选项。
- 两次提示的光标都停在“No, exit”。两次验证都在信任提示处停止。

2026-12-15，herdr-core 0.1.23，主代理和 3 个工作代理都在 `hc` 终端里运行 Pi 1.10.0：

- 在临时 Git 仓库里调用 `/skill:multi-agent-cowork`，直接指定各角色配置。终端状态栏显示，`PROMPT` 和 `WORK` 都用 `group/code`，推理强度分别为 `low` 和 `medium`；`REVIEW` 用 `gateway/stella/gpt-6.3-astra`，强度为 `low`。
- 同一个 `PROMPT` 代理分两轮为 `WORK` 和 `REVIEW` 补全上下文。`WORK` 复现并修复了 `add.py` 把整数当字符串拼接的问题。`REVIEW` 独立运行两条命令，确认 `2 3` 输出 `5`、`-4 1` 输出 `-3`，结论为 `APPROVE`。
- 派发前后的快照显示，只有 `WORK` 修改了 `add.py`，提交和暂存区都没变。主代理在总结前清理了 3 个工作终端和交换目录。

按角色选择配置（主代理在 Pi 里）：

| 流程 | 实测内容 |
| :--- | :--- |
| `multi-agent-cowork` 单模型评审 | 在临时目录通过 `/skill:multi-agent-cowork` 指定单模型评审，`PROMPT`、`WORK` 和 `REVIEW` 各问模型、推理强度和运行环境，共 9 问 |
| `multi-model-review` 单独调用 | 通过 `/skill:multi-model-review` 指定 2 位新评审代理，按人分组，各问 3 项，共 6 问 |
| 命令行选项 | 核对了 3 个工具的模型列表和帮助。agy 1.5.31 列出 `--dangerously-skip-permissions`，Codex 0.177.4 列出 `--approve-for-me`、`--no-daemon` 和 `--add-dir`。两次技能调用都停在配置阶段 |

2026-12-11，herdr-core 0.1.23，主代理在 Pi 里：

| 流程 | 实测内容 |
| :--- | :--- |
| `multi-agent-cowork` 的 `PROMPT` 代理 | 在临时仓库里，`PROMPT` 代理经 Pi 按 `references/prompt.md` 为 `WORK` 写上下文，再用 `hc send` 续接同一个代理为 `REVIEW` 写上下文，两次请求前后的快照都不变；上下文原样拼进 prompt 后，`WORK` 完成修改、`REVIEW` 给出结论。`REVIEW` 的上下文只给代码，没有描述或评价改动 |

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
| `multi-model-review` 的克隆和指纹 | 只在临时仓库里验证：源仓库 `.git` 只读时克隆、非默认分支、按哈希检出和生成 PR 的 diff、指纹发现权限位和暂存区的变化 |

## 尚未实测

2026-12-11 的这些修改只跑了 `tests/` 下的检查，没有在真实运行里试过：

- 主代理在 Claude Code 等命令工具默认超时较短的宿主里，是否按 `references/herdr.md` 给等待脚本的那次调用设 10 分钟以上的超时。
- `multi-model-review` 的指纹命令在没有任何提交的仓库里记 `unborn`。只在临时仓库里试过命令本身：有无提交时都打印三行并正常退出，仓库路径不存在时退出码非零。
- 评审代理报 `INCOMPLETE` 或列出 `UNVERIFIED` 项之后，主代理补做检查、列为待定项，以及在 `multi-agent-cowork` 里不把它当阻塞问题。
- `multi-agent-cowork` 把修复轮次的细则和多模型评审的衔接移到 `references/fix-rounds.md` 和 `references/multi-model-review.md` 之后，主代理是否在该读的时候读它们。
- `science-coding` 把图的默认样式和海洋大气数据的物理约束移到 `references/figures.md` 和 `references/ocean-atmosphere.md` 之后，代理是否在画图和算诊断量前读它们。
- `docs-style` 写中文文档时是否读 `references/chinese.md` 并照做。

按角色选择运行环境之后：

- 经 Claude Code 完整运行两个技能，包括读取含 `"harness": "claude"` 的评审组合、确认目录信任后执行任务、传递 `MMR_ROLE`、写报告和用 `hc send` 复查。
- 交互回答配置问题后直接派发，以及混用不同运行环境的流程。Codex 的 `--approve-for-me`、交换目录写入和 `MMR_ROLE` 传递尚未实测。
- 读取含 `model`、`effort` 和 `harness` 的完整组合，忽略缺少 `harness` 的旧组合，以及遇到不可用配置时只重问受影响的项。

- 从调用技能到最终汇报的完整 agy 流程。上面的 Magpie 实测只覆盖启动、等待、续轮和报告。2026-12-10 在 WSL 里用 `--dangerously-skip-permissions` 启动 agy 1.5.28：hc 把文件夹信任问题报告为 `blocked`，`msg` 是 `Trust this folder?`；确认信任后，每次模型请求都被服务端以 HTTP 403 拒绝（账号被停用）。这时终端保持 `idle`，`hc-wait.py` 等满 9 分钟后返回退出码 `4`，报告文件没有生成。

`multi-agent-cowork`：

- 没装 `hc` 时提醒并停止；多轮修复时每轮写新的报告文件，重新启动的代理换新名称。
- `PROMPT` 代理经 agy 运行、在并行派发时一次写多份上下文、在报告里列出骨架和代码对不上的地方，以及长任务里主代理上下文的实际节省。
- 评审要求修改后先向你汇报问题和修改计划、等你回答，以及自主修复最多连续 3 轮。
- 主代理不在自己的会话里改任何文件，再小的改动也派给 `WORK` 代理；评审后的修复一律交给 `WORK` 代理，包括原代理终端丢失后新开 `WORK` 代理修复，以及最终评审选多模型时不在主会话里修。
- 同时派发多个 `WORK`，统一用一组模型、强度和运行环境，以及并行之后按文件归属分配修复轮次。
- 最终评审选多模型。
- 经 Pi 派发时不带任何自动审批扩展启动。
- 科学代码的规则块改为让代理读文件后，代理是否照读。

`multi-model-review`：

- 以克隆为评审对象的真实评审，包括从远端拉取 PR。
- 有确认的阻塞问题时先向你汇报问题和修改计划、等你回答，以及自主修复最多连续 3 轮。
- 经 Pi 评审时不带任何自动审批扩展启动。
- 角色守卫：`MMR_ROLE=reviewer` 是否传到 agy、Codex 和 Pi 里执行命令的 shell。
- 指纹对权限位和暂存区以外的变化的反应。
- 按 `assets/brief-template.md` 写评审说明、评审代理按 `assets/report-template.md` 写报告，以及按评审对象选用 `references/criteria-plan.md` 或 `references/criteria-implementation.md`。
