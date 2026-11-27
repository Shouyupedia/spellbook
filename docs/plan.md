# 待办计划

这里记录已经确定要做、但暂时搁置的三项修改。每项写明要做什么、什么时候做，以及动手前要先确认的事。

## 1. 两个科学守卫技能去重或合并

**现状**：禁止清单在四处各写了一遍：`science-coding/AGENTS.md` §2、`artifact-checkpoint-guard` §1、`lean-sci-verification` §1，以及 `lean-sci-verification/references/orchestration.md` 里的 Science CONSTRAINTS 附加块。

**什么时候做**：两个技能的描述刚收窄过。先用一段时间，观察它们是否总是一起触发。

- 总是一起触发：合并成一个技能。
- 经常只触发其中一个：保留两个，只去重。

**合并时要改的地方**：

1. 把 `artifact-checkpoint-guard` 和 `lean-sci-verification` 合成一个技能目录，`references/orchestration.md` 跟着搬过去。
2. 更新 `.claude-plugin/marketplace.json` 里 `science-coding` 插件的 `skills` 列表。
3. 更新 `science-coding/AGENTS.md` §1 的路由和 §5 的文件路径。
4. 更新根目录 `README.md` 的技能清单、`science-coding/README.md`，以及 `intent-crystallizer` 里指向 `orchestration.md` 的链接。

**只去重时的做法**：`AGENTS.md` §2 保留为常驻的短清单；两个技能各自只写本领域的细则，重复的条目改成一句引用。附加块是给子代理的逐字文本，子代理不加载技能，所以它必须保持完整，不参与去重。

## 2. 运行目录的清理机制

**现状**：`init-run.sh` 每次编排都在 `~/.cache/task-orchestrator/`（或 `TASK_ORCHESTRATOR_HOME`）下新建一个 `<仓库名>-<日期>-<时间>-<进程号>` 目录，没有任何东西会删除它们。

**什么时候做**：不急。目录在仓库外，只是慢慢占磁盘。等实际跑过若干次编排、知道单次运行的日志有多大之后再做。

**建议做法**：

1. 新增 `scripts/prune-runs.sh`，删除超过指定天数的运行目录，默认 30 天。
2. 默认只列出将要删除的目录，加 `--apply` 才真正删除。
3. 只删除名称符合 `init-run.sh` 命名格式、且含有 `checks.tsv` 的目录，避免 `TASK_ORCHESTRATOR_HOME` 指错位置时误删。
4. 由用户手动运行，不由 `init-run.sh` 自动调用：最终总结会引用 `checks.tsv` 和日志路径，自动清理可能删掉用户还想看的证据。
5. 在 `SKILL.md` §5 的运行目录小节加一行说明。

**动手前要确认**：这是删除逻辑，需要单独测试，包括空目录、路径带空格和 Windows Git Bash 三种情况。

## 3. opencode 格式的子代理定义

**现状**：`skills/task-orchestrator/agents/` 下的 6 个文件是 Claude Code 格式，opencode 不加载。`task-orchestrator` 在 opencode 里把所有任务委派给内置的 `general` 子代理，因此只读任务（BRAINSTORMING、PLANNING、REVIEW）没有工具层面的写入限制，只靠 prompt 约束。

**什么时候做**：在 opencode 里真正跑编排的时候。本机没有安装 opencode，现在写了也无法测试。

**已查到的格式**（2026-11-27 查阅 opencode 文档，动手时要重新核对）：

- 位置：全局 `~/.config/opencode/agents/<名称>.md`，项目 `.opencode/agents/<名称>.md`。文件名就是代理名。
- frontmatter：`description`、`mode: subagent`，以及 `permissions` 规则列表，每条规则有 `action`、`resource`、`effect`。
- 只读代理：对 `edit` 写一条 `effect: deny` 的规则。只读代理仍要用 shell 写自己的报告，所以不能禁用 `shell`。
- 不写 `model` 字段，模型由路由器决定。

**要做的事**：

1. 新建 `skills/task-orchestrator/agents-opencode/`，放 6 个文件，正文与现有的 Claude Code 版本一致。
2. 在根目录 `README.md` 的 opencode 小节加上把这 6 个文件复制到 `~/.config/opencode/agents/` 的命令。
3. 把 `SKILL.md` §4 的 opencode 一行改成：装了这些代理就按任务类型选用，否则用 `general`。
4. 在 opencode 里实测：代理名是否如预期、只读代理是否真的无法编辑文件、路由器是否仍按 prompt 首行的 `TASK_TYPE` 选模型。

**风险**：6 个代理文件会有两份正文，改一份时要同步另一份。
