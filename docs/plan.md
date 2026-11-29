# 待办计划

这里记录已经确定要做、但暂时搁置的修改。每项写明要做什么、什么时候做，以及动手前要先确认的事。

## 1. 两个科学守卫技能去重或合并（已完成）

2026-11-28 已将 `artifact-checkpoint-guard` 并入 `lean-sci-verification`，同步更新了 `.claude-plugin/marketplace.json`、`science-coding/AGENTS.md`、两份 `README.md` 与评测场景配置，并保留 `references/orchestration.md` 中的 Science CONSTRAINTS 逐字附加块。

## 2. 运行目录的清理机制（已完成）

2026-11-29 已新增 `skills/task-orchestrator/scripts/prune-runs.sh`，由用户手动运行，`init-run.sh` 不会自动调用。它默认只列出超过 30 天（`--days <n>` 可改）的运行目录，加 `--apply` 才删除；只处理名称符合 `init-run.sh` 格式、含 `checks.tsv` 且不是符号链接的目录，按目录自身的修改时间判断天数。`tests/task-orchestrator-scripts.sh` 已覆盖运行目录根不存在、为空或是普通文件，根目录和仓库名都带空格，相对路径的 `TASK_ORCHESTRATOR_HOME`，错误参数，以及各类不该删除的目录。符号链接一项在 `ln -s` 只会复制的环境（如默认设置的 Windows Git Bash）中跳过。Windows Git Bash 尚未实测。`SKILL.md` 的 `Run directory` 小节已加一句说明。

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
3. 把 `references/platforms.md` 的 opencode 一行改成：装了这些代理就按任务类型选用，否则用 `general`。
4. 在 opencode 里实测：代理名是否如预期、只读代理是否真的无法编辑文件、路由器是否仍按 prompt 首行的 `TASK_TYPE` 选模型。

**风险**：6 个代理文件会有两份正文，改一份时要同步另一份。
