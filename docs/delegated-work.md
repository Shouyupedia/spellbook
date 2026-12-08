# delegated-work 使用说明

`delegated-work` 让主代理做计划，把改代码交给 `WORK` 子代理，最后做一次独立评审。安装和调用方式见[根目录 README](../README.md)，哪些流程实测过见[实测情况](verification-status.md)。

## 选择模型和评审方式

每次运行第一次派发前，主代理先分别问 `WORK` 用哪个模型、推理强度和运行环境，以及最终评审用单模型还是多模型，整次运行（包括并行的多个 `WORK` 和修复轮次）沿用这些回答：

- 单模型：再问 `REVIEW` 的模型、推理强度和运行环境，由一个 `REVIEW` 代理评审。
- 多模型：在同一个问题里选评审代理的数目（2 到 4 个，也可以填更多），再按 `multi-model-review` 的方式问每个评审代理的模型、推理强度和运行环境。最终评审按 [multi-model-review 使用说明](multi-model-review.md)的流程进行。
- 沿用上次的评审组合：做过多模型评审后，评审方式里多出这一项，取代“4 个评审代理”。选了它就不再问评审代理的模型、强度和运行环境。
- 只有装了 herdr-core，并且 `multi-model-review` 和 `delegated-work` 在同一个技能目录里时，主代理才问评审方式（插件安装，或整体复制 `skills/*`，都满足）；否则用单模型，并在计划里说明原因。

## 运行环境

`WORK` 和单模型 `REVIEW` 在你选的运行环境里运行，模型和运行环境互不绑定。选项只列出已装好所需工具的运行环境，只有一个可用时不再询问：

| 运行环境 | 运行方式 |
| :--- | :--- |
| `Subagent` | 当前宿主的本地子代理 |
| `Codex` | Codex，经 herdr-core 在独立终端里运行 |
| `Pi` | Pi，经 herdr-core 在独立终端里运行 |
| `Claude Code` | 新开一个 Claude Code，经 herdr-core 在独立终端里运行，模型由 Claude Code 所连的网关提供 |

主代理把所选模型换成该运行环境认的 ID，例如 Pi 用 `pi --list-models` 列出的 `provider/id`，Claude Code 用网关提供的名称。运行环境提供不了所选模型时，代理启动即退出，主代理会请你换一个运行环境或模型，不会自行替换。

本地子代理在 Claude Code 里用 `Agent` 工具派发：Claude 模型按别名（`opus`、`sonnet`、`haiku`、`fable`）指定，并带上推理强度。`Agent` 工具指定不了其他模型，给其他模型选 `Subagent` 时，子代理实际用会话的默认模型或路由器选的模型，主代理会提醒你。

## 并行派发

主代理在计划阶段判断能不能并行。几块工作互不依赖、每块都值得新开一个子代理、要改的文件不重叠时，同时派出几个 `WORK`，计划里写明同时跑几个、各自负责哪些文件。

- 所有 `WORK` 用同一组答案。模型、推理强度和运行环境只在第一次派发前问一次，并行的任务全部照用；主代理不会逐个任务再问，也不会自行给某个任务换一组。
- 本地子代理：在 Claude Code 里把多个 `Agent` 调用放在同一条消息里，每次调用带同一个推理强度；宿主能固定模型时再带同一个模型（`Agent` 指定不了非 Claude 模型，见上文）。
- 经 herdr-core：每个任务一个名称、一份 prompt，先全部启动再逐个等待，每条启动命令带同一个模型、推理强度和运行环境。
- 要改的文件有重叠的部分按顺序跑；宿主支持 worktree 隔离（如 Claude Code 的 `isolation: "worktree"`）、并且不依赖之前未提交的改动时才并行。一轮并行结束后，主代理统一跑一次构建和测试，最终评审覆盖合并后的结果。

## 经 herdr-core 运行的要求

Codex、Pi 和新开的 Claude Code 这三条路线都经 herdr-core 运行：

- 安装 [herdr-core](https://herdr.dev)（命令 `hc`）。每个代理跑在自己的终端里，可以用 `hc attach <名称>` 旁观或接手。主代理用 `skills/delegated-work/scripts/hc-wait.py` 等待结果，需要 Python 3。
- Codex 用 `-s workspace-write -a never` 在沙箱里运行，不会询问，但沙箱内没有网络。第一次在某个仓库派发时，Codex 会询问是否信任这个文件夹；主代理会把问题转给你，不会自己回答。
- Pi 没有沙箱和审批，所有操作都直接执行，不会询问。模型名称用 `pi --list-models` 列出的 `provider/id`。
- 新开的 Claude Code 以 `--permission-mode auto` 运行，并用 `--add-dir` 读写交换目录。新会话可能会问是否信任这个目录，主代理会转问你；想免掉这一问，在 `~/.cache/delegated-work/herdr` 里启动一次 Claude Code 并选信任。
- 提示词和报告放在 `~/.cache/delegated-work/herdr/` 下的临时目录里，运行结束后删除。

## 配置了路由器时

子代理定义不指定 `model`，模型和推理强度由你在每次运行第一次派发前选择。配置了路由器时，主代理把 `TASK_TYPE: WORK` 或 `TASK_TYPE: REVIEW` 放在每个任务 prompt 的首行，你需要在网关确认实际选中的模型。任务类型只有这两种；网关里按 `IMPLEMENTATION`、`TESTING` 等旧类型名匹配的规则要改成这两个名称。
