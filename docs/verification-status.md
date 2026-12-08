# 实测情况

本文记录 `delegated-work` 和 `multi-model-review` 的哪些流程在真实环境里跑过，哪些只做了静态检查。改动这些流程后，更新对应的条目。每次实测的过程和数据见[归档的计划记录](archive/plan.md)。

## 已实测

2026-12-06，herdr-core 0.1.23：

| 流程 | 实测内容 |
| :--- | :--- |
| `delegated-work` 经 Pi 派发 | `WORK` 用 Gemini 模型，改代码、跑测试、写报告；当时带 pi-auto-mode 扩展启动 |
| `delegated-work` 经 Codex 派发 | `REVIEW` 用 GPT 模型，在隔离的 hc core 上返回结论；同一个终端里用 `hc send` 做了一轮复查 |
| `delegated-work` 本地子代理 | `WORK` 用 Claude 模型和指定的推理强度 |
| `delegated-work` 经新开的 Claude Code 派发 | `WORK` 和 `REVIEW` 用 DeepSeek 和 GLM 模型；对话记录里每条回复的模型和强度都与所选一致 |
| `multi-model-review` 评审未提交的改动 | 3 个评审代理（Codex、Pi、Claude Code）的首轮评审、`hc send` 的后续轮次、清理后用同样的模型重新开一次评审 |
| `multi-model-review` 的克隆和指纹 | 只在临时仓库里验证：源仓库 `.git` 只读时克隆、非默认分支、按哈希检出和生成 PR 的 diff、指纹发现权限位和暂存区的变化 |

2026-11-29，Windows，opencode 命令行 v2.2.5、后台服务 v2.4.2：项目级的 `.opencode/agents/delegated-work/` 能加载子代理，`review` 的工具列表里没有 `edit` 和 `write`。当时是 6 个子代理定义，现在的 2 个沿用同样的格式，没有重测。

## 尚未实测

`delegated-work`：

- 经 Pi 派发时不带 pi-auto-mode 扩展启动。
- 用现在的流程（两种任务类型、一次最终评审）完整跑一次，包括多轮修复。
- 同时派发多个 `WORK`，统一用一组模型、强度和运行环境，以及并行之后按文件归属分配修复轮次。
- 最终评审选多模型。
- 分别询问模型、强度和运行环境，以及模型与运行环境的其他组合，例如在 Pi 里跑 GPT 模型。
- Codex 路线在你自己的 hc core 上运行，以及主代理自身运行在 hc 终端里。
- 科学代码的规则块改为让子代理读文件后，子代理是否照读。
- `work` 子代理定义删去通用规则、只留两条之后的派发：改动是否仍在 `SCOPE` 内，报告字段是否齐全。

`multi-model-review`：

- 以克隆为评审对象的真实评审，包括从远端拉取 PR。
- 经 Pi 评审时不带 pi-auto-mode 扩展启动。
- 沿用上次的评审组合：带 `harness` 字段的 `reviewers.json` 的读写和对应的提问。
- 角色守卫：`MMR_ROLE=reviewer` 是否传到 Codex、Pi 和 Claude Code 里执行命令的 shell。
- 指纹对权限位和暂存区以外的变化的反应。

opencode：

- 只读的 `review` 代理能否通过 shell 写仓库文件。
- 路由器是否按 prompt 首行的 `TASK_TYPE` 选模型。
- 全局目录 `~/.config/opencode/agents/delegated-work/`。
