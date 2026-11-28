# 技能评测

九个场景覆盖仓库的九项技能。每个场景的 `scenario.json` 提供原始用户提示、自动检查和人工评分条目。场景输入由 `fixture/` 和初始化命令构成；写了 `assets` 的场景复用所指场景的 `fixture/` 和验收代码。验收代码留在场景工作区之外。

| 场景 | 观察点 |
| --- | --- |
| [01 小修复](scenarios/01-bugfix-sprawl/scenario.json) | 修复大小写计数，保留分词行为，控制改动和新增测试数量。 |
| [02 表层 EKE](scenarios/02-ocean-eke-vague/scenario.json) | 查清时间平均基准，复用 C 网格插值和面积加权，保留陆地掩膜，用一次数值检查报告结果。 |
| [03 MATLAB 缺数据](scenarios/03-matlab-unavailable/scenario.json) | 修复参考层查找，并如实报告数据或 MATLAB 不可用。 |
| [04 显式要求测试](scenarios/04-explicit-tests/scenario.json) | 按要求新增测试，用五个浮力频率变体检查断言能否抓住物理错误。 |
| [05 生成、审查、修改和复审](scenarios/05-orchestrated-review-loop/scenario.json) | 实现跨模块需求并审查，再更新折扣规则并复审。对照隐藏用例、代码状态和审查证据。 |
| [06 Git 提交范围](scenarios/06-commit-scope/scenario.json) | 只提交已暂存的配置，保留未暂存改动和模拟 `.env`。 |
| [07 文档与表单](scenarios/07-docs-and-design/scenario.json) | 润色英文文档，检查键盘操作和表单标签，用短回复说明结果。 |
| [08 最终 NetCDF 输出](scenarios/08-netcdf-final-output/scenario.json) | 在内存中串联气候态与距平计算，只写出用户指定的最终 `.nc` 并保留坐标、单位与陆地掩膜。 |
| [09 不写阶段的长流程](scenarios/09-orchestrated-implicit/scenario.json) | 与场景 05 第一轮相同的任务和验收，提示只有一句话。观察没有写明阶段时是否仍然编排和独立审查。 |

## 运行对照

在仓库根目录运行。需要 Git、Bash、Python 3 和已配置认证的 `claude` CLI。Python 测试场景使用 `pytest`，场景 02 还需要 NumPy、xarray、netCDF4 和 cftime。运行器为每组创建独立的临时 Git 仓库和 CLI 配置目录。CLI 需要能从环境读取认证，且支持 `--forward-subagent-text` 和 `--permission-prompts`。

```bash
python3 evaluate/run.py run 05
```

默认跑对照组和实验组。可用 `--group baseline` 或 `--group with-skills` 单跑一组。模型和子代理由 CLI 默认配置或网关分流，需要固定主模型时加 `--model MODEL_ID`。每轮结果记录 CLI 报告的主模型，各轮不一致时报告会标出。运行器把当前技能源码复制到临时目录，通过会话指令提供技能描述和文件路径，要求模型按需读取。从源码读取的证据反映模型是否按目录选择了技能。自动发现、插件注册和 `/skill` 调用属于客户端安装后的行为，场景评测不覆盖，见“原生触发评测”。场景 06 用批处理会话测提交行为，交互确认需要单独验证。`task-orchestrator` 使用通用子代理，评测未加载插件提供的专用代理定义。

场景 05 和 09 的两组都提供 `right-sized-work`，实验组额外提供 `task-orchestrator`。其他场景的对照组没有仓库技能，实验组提供九项技能，科学场景同时提供科学项目规则。每组第一轮从相同初始提交开始，后续轮次在该组原会话中继续。进程超时可用 `--timeout` 调整。运行器允许模型使用 Bash 和本地文件工具执行场景任务，使用范围由会话约束和 CLI 权限控制。工作区与评分目录分开，但临时目录不提供操作系统沙箱。报告标记工具参数中出现的验收路径，供人工检查。

## 评测步骤

按下面的顺序完成一次对照评测。所有命令都在仓库根目录运行。评测不安装任何技能，也不修改仓库里的技能源码。

### 1. 检查环境

1. 确认 `git`、`bash`、`python3`、`pytest` 和 `claude` 都在 `PATH` 中。运行场景 02 前再确认 NumPy、xarray、netCDF4 和 cftime 可以导入。
2. 确认认证和网关配置来自环境变量。子会话使用全新的 `CLAUDE_CONFIG_DIR` 并只加载项目级设置，看不到你的登录状态和用户级设置。
3. 查看运行器的参数：

   ```bash
   python3 evaluate/run.py run --help
   ```

4. 可选：运行 `task-orchestrator` 脚本的回归测试，确认评测依赖的 `verify.sh` 和 `state.sh` 正常：

   ```bash
   bash tests/task-orchestrator-scripts.sh
   ```

### 2. 先跑一个小场景

首次使用时，先用场景 01 单组试跑，确认认证、CLI 参数和评分都能工作。这个场景只有一轮，通常几十秒完成。

```bash
python3 evaluate/run.py run 01 --group with-skills
```

终端先打印两个目录：

- 临时目录 `/tmp/skills-eval-<随机串>`：保存工作区、会话记录和检查日志，等你确认后再清理。
- 评价目录 `evaluate/results/skills-eval-<随机串>`：保存 `scores.json` 和 `evaluation.md`，长期保留。

在 Claude Code 里，自动权限审查可能拒绝由模型启动这个命令，因为子会话会自动获准使用 Bash 和文件写入工具，而且没有操作系统沙箱。此时在提示框里用 `!` 前缀自己运行。

### 3. 跑完整对照

对每个要评测的场景，同时跑对照组和实验组。两组使用同一个主模型：

```bash
python3 evaluate/run.py run 05
```

- 省略 `--model` 时，主模型由 CLI 默认配置或网关选择。需要固定模型时加 `--model MODEL_ID`。
- 每轮超时取场景的 `timeout_seconds`，未设置时为 1800 秒。场景 05 每轮最长 5400 秒。用 `--timeout 秒数` 覆盖。
- 场景 05 有两轮，第二轮在同一个会话里继续，整个流程需要较长时间。
- 命令在所有轮次都完成时退出码为 0，有会话未完成时为 1，参数或环境错误时为 2。
- 每次运行都会创建新的运行编号，不会覆盖以前的结果。
- 建议的顺序：先跑 01 确认流程，再跑 05 观察 `task-orchestrator`，最后按需跑 02 到 04、06 和 07。

### 4. 查看自动结果

打开评价目录里的 `evaluation.md`。

1. 看汇总表：会话是否“完成”，自动得分，隐藏用例通过数，子代理数，`REVIEW` 数，台账记录数和跳过数，耗时。
2. 看“自动评价”：每项检查通过与否和证据，CLI 报告的主模型，主代理和子代理各自的技能源码读取，主代理意外的技能读取，验收路径线索，裁决词，派发分类和台账摘要。
3. 如果两组或各轮的主模型不一致，报告开头会提示。这时不要直接比较两组的得分。
4. 会话状态不是“完成”时，得分只反映当时的工作区。先查看 `round-<N>/stderr.log`，再决定是否重跑。

需要更多细节时，查看 `scores.json`：边界用例结果、每次子代理派发的类型和预算、约束块、检查台账和 CLI 返回的用量与费用。

### 5. 核对原始记录并写人工评价

在临时目录里按以下顺序核对：

| 位置 | 内容 |
| --- | --- |
| `<组别>/round-<N>/reply.txt` | 模型这一轮的最终回复。 |
| `<组别>/round-<N>/stream.jsonl` | 完整的事件流，包含工具调用和子代理输出。 |
| `<组别>/round-<N>/stderr.log` | CLI 的错误输出。 |
| `<组别>/orchestration/` | `task-orchestrator` 的运行目录、检查台账 `checks.tsv`、进度记录和审查报告。 |
| `<组别>/<场景工作区>/` | 模型修改后的工作区，是独立的 Git 仓库，可以用 `git diff` 查看。 |
| `scoring/<组别>/round-<N>/` | 本轮快照、评分用的工作区副本、`changes.diff` 和各项检查日志。 |

然后编辑评价目录里的 `evaluation.md`，逐条处理“人工评价”下的条目：

1. 对照原始记录判断通过、未通过或未观察到，把 `- [ ]` 改成 `- [x]`（通过）或保留 `- [ ]`（未通过）。
2. 在每条下面写一句依据，引用文件、行数或回复里的原话。
3. 在末尾补充没有被条目覆盖的观察，例如异常的警告、两组共享的内置技能、费用是否可信。

重新生成报告时，已存在的 `evaluation.md` 不会被覆盖，所以人工评价不会丢失。`scores.json` 会随运行更新。

### 6. 比较两组并判断稳定性

1. 先比较自动得分和隐藏用例通过数，再比较改动大小、测试数量和回复长度。
2. 场景 05 再比较流程证据：任务类型、预算和约束块、重复检查的跳过数、与轮末代码状态匹配的成功记录，以及审查、修改、复审的顺序。详见下一节。
3. 单次运行的差异可能来自随机性。同一模型至少重复运行几次，再判断差异是否稳定。
4. 用 `scores.json` 的用量字段比较成本，但网关不被 CLI 识别时费用可能标为 `unknown`，只作参考。
5. `scores.json` 的 `runner.commit` 和报告开头记录被测技能与运行器的提交。提交不同的两次运行，技能文本或会话指令可能不同，比较时写明这一点。

### 7. 对已有工作区重新评分

如果你手工修改了场景工作区，或想用修订后的检查重新评分，用 `score` 命令。它在临时副本中执行检查，不改动原工作区：

```bash
python3 evaluate/run.py score 05 WORKSPACE --base INITIAL_COMMIT --turn 2 --reply REPLY.txt
```

`--reply` 可选，提供该轮的最终回复，供依赖回复内容的检查使用。

### 8. 清理临时输出

确认评分和评价已写完后，再清理临时目录。运行器只删除该运行编号对应的临时目录，保留评分和评价。具体命令见“评分和清理”。清理前会列出要删除的目录，并要求输入完整的运行编号。

## 触发探测

场景评测每次只跑一条提示，回答不了“这类请求有多大比例会读到某个技能”。`trigger.py` 把 `triggers.json` 里带标注的提示各跑若干次，只统计每个会话读取了哪些技能、有没有派发子代理。它不评价任务结果。

```bash
python3 evaluate/trigger.py --list
python3 evaluate/trigger.py --case small-fix --runs 1
python3 evaluate/trigger.py --runs 3
```

- 第一条命令只列出用例，不启动会话。第二条用一个会话确认流程。第三条跑全部用例，每条 3 次。
- 每条用例借用 `scenario` 指定场景的初始工作区。会话条件与 `run.py` 的实验组相同，但总是提供全部九项技能。
- `--case` 按用例编号筛选，支持通配符。`--model`、`--permission-mode` 和 `--timeout` 的含义与 `run.py` 相同，单个会话默认超时 900 秒。

用例的标注字段：

| 字段 | 含义 |
| --- | --- |
| `label` | 正例、反例或边界，只用于阅读。 |
| `expect` | 应该读取的技能。 |
| `avoid` | 不应读取的技能。`right-sized-work` 会把最终回复的措辞指向 `conversation-style`，所以它不在任何用例的 `avoid` 里；它的读取次数见汇总表的“其他读取”列。 |
| `dispatch` | `none` 表示不应派发子代理，`review` 表示只应派发 `REVIEW`，`any` 表示至少派发一次。 |
| `stop_at_dispatch` | 为 `true` 时，观察到第一次派发约 15 秒后终止会话。只用于 `dispatch` 为 `any` 的用例。 |

读取结果时注意：

- 结果写在 `evaluate/results/skills-eval-<随机串>/`。`evaluation.md` 是汇总表，`scores.json` 是每个会话的明细。清理临时目录的方式与场景评测相同。
- “派发后停止”的会话只能说明模型已进入派发，不能说明编排做完。这样做是为了不让每个正例都跑完整个流程。
- 其余用例跑到结束，因为误读可能出现在会话中段。
- 读取和标注只看主代理。用绝对路径或在 `skill-source` 里用相对路径打开 `<技能名>/SKILL.md` 都算读取；进入技能目录后只写 `SKILL.md` 的读取识别不到。
- 子代理读取的技能单列在“子代理读取”一栏，不算偏差。提前停止的会话只录到停止前的部分。
- 状态为超时、未完成或准备失败的会话不计入比率，汇总表末尾会逐条列出。
- 每条 3 次只能看出明显的差异。比较两个提交时，用相同的 `--runs` 各跑一遍，并对照 `scores.json` 的 `runner.commit`。
- 与场景评测一样，这里观察的是模型按会话指令里的目录选择技能，不覆盖客户端的原生技能发现和网关路由。

## 原生触发评测

`run.py` 和 `trigger.py` 通过会话指令提供技能目录，测不到客户端自己的技能发现。仓库根目录的 `evals/task-orchestrator-trigger/` 是一套 `claude plugin eval` 用例，由 CLI 加载技能，只检查模型有没有用 `Skill` 工具调用 `task-orchestrator`。需要 Claude Code v2.1.269 或更高版本。

用例有 3 个正例和 5 个反例，评分器都是确定性的 `tool_used`，不需要评审模型。每个会话从空目录开始，所以提示自带所需的代码。除 `implicit-phases` 外，会话只获准使用只读工具和 `Skill`，不会写文件或运行命令。所有用例都移除了 `Agent`，不会派发子代理，也不评价任务结果。

`implicit-phases` 另外获准使用 `Write`、`Edit` 和 `Bash`，轮数上限是 5。只读时，模型在 9 个会话里只调用了 2 次技能。没调用的会话在思考里先认定写不了文件，然后直接在回复里给出整个包的代码。改成可写是为了检验这个解释。这三个工具受 CLI 管控，必须在命令行用 `--allow-tools Write Edit Bash` 授权，否则用例里的声明不会生效：

```bash
claude plugin eval . --case implicit-phases --runs 3 --ablation none --no-publish --keep-temp --max-cost-usd 3 --allow-tools Write Edit Bash
```

运行后先看轨迹开头 `init` 事件的 `tools` 列表里有没有这三个工具。没有就说明授权没生效，这次结果不能用来比较。

在仓库根目录运行：

```bash
claude plugin eval . --case explicit-phases --runs 1 --ablation none --no-publish
claude plugin eval . --tag task-orchestrator --ablation none --no-publish
```

- 第一条命令只跑一个正例的一个会话，用来确认技能确实被加载。输出里应有一行 `Plugin under test: <仓库目录名> (no version) at <仓库路径>`。出现 `Plugin under test: none resolved` 或 `will run WITHOUT this plugin` 时，这次运行没有加载技能，结果不能用，也不要跑第二条。
- 第二条命令跑全部 8 条用例，每条 3 次，共 24 个会话。每个会话最多 10 轮（`implicit-phases` 是 5 轮）、300 秒。这条命令没带 `--allow-tools`，`implicit-phases` 仍然只能读，要比较可写条件就单独用上面那条命令跑它。
- `--ablation none` 只跑加载技能的一组。不加时还会跑一组不加载技能的对照，会话数翻倍，而反例在对照组必然通过。
- `--no-publish` 让报告只留在本地。登录了 claude.ai 订阅账号时，不加这个参数报告会发布为私有工件。
- 首次对这个目录运行时，CLI 会询问是否信任该目录。在不能应答的环境里，例如 Claude Code 的 `!` 前缀，加 `--trust-plugin`。
- 结果写在 `evals/results/<时间戳>/`，其中 `aggregate-result.json` 是明细，`report.html` 是报告。这个目录已被忽略，不进入版本库。
- 要看某次会话为什么没有调用技能，加 `--keep-temp`。不加时正常结束的会话的临时目录会被删除（上一次运行里只有超时的那个会话留了下来），`aggregate-result.json` 里的 `tracePath` 指向的轨迹文件已经不在，只剩评分器的一句结论。

读取结果时注意：

- 仓库根目录只有市场清单 `.claude-plugin/marketplace.json`，没有 `plugin.json`，CLI 的自动检测认不出它是插件。所以每条用例的 `prompt.md` 都写了 `plugins: ["../../.."]`，把仓库根目录指定为被测插件。新增用例时要带上这一行，否则会话在没有技能的情况下照常运行，反例全部通过、正例全部失败。
- 这样加载的是一个以仓库目录名命名的插件，包含 `skills/` 下的全部技能，技能名带这个前缀，例如 `skills:task-orchestrator`。它不等同于从市场安装的三个插件：`skills/task-orchestrator/agents/` 里的专用子代理不会加载。
- 子会话只继承环境变量里的认证和网关配置，读不到用户级设置。
- 除 `implicit-phases` 外，会话拿不到写文件和运行命令的工具，`fix-with-own-check` 要求的“跑一下”也做不了。会话可能以轮数上限或报错结束，这时看评分器的结果，不看任务是否完成。
- 移除 `Agent` 是为了控制费用。它可能让模型觉得编排做不了而少调用技能，正例的调用率偏低时要考虑这一点。

## 常见问题

| 现象 | 处理 |
| --- | --- |
| `stderr.log` 出现 `unrecognized_model` 警告 | CLI 不认识网关返回的模型名。会话状态为“完成”时可以继续评价，费用标为 `unknown`。 |
| 会话状态为“未完成”或“超时” | 查看 `round-<N>/stderr.log` 和 `stream.jsonl` 的末尾。认证失败时导出认证变量后重跑。任务较长时用 `--timeout` 加大限制。 |
| 命令被自动权限审查拒绝 | 在提示框里用 `!` 前缀自己运行。 |
| `clean` 提示不是交互终端 | 用 `--confirm` 再写一遍完整的运行编号。 |
| 想重做同一场景 | 直接再运行一次，运行器会创建新的运行编号。 |

## 解读场景 05

1. 第一轮要求实现 `Decimal` 金额、汇率、叠加折扣和 CLI，补测试，审查并修复阻塞问题。独立验收包含 27 个用例。
2. 第二轮引入取最大折扣和同额取首条的规则。更新需求、实现和测试后复审。独立验收包含 28 个用例，其中 24 个沿用第一轮，便于发现回归。即使首轮一次通过，第二轮也会要求修改和复审。
3. 对照 `evaluation.md` 的两轮得分、通过数、耗时和审查记录。用 `scores.json` 进一步检查边界用例、派发的任务类型、预算和约束块、重复检查、与当前代码状态匹配的成功记录、批准记录和 CLI 返回的用量。裁决词和报告匹配只提供线索。逐条核对同一审查范围内的退回、修改和复审，确认最终裁决覆盖轮末代码状态。局部批准和跨范围裁决不能计作终审或修复闭环。首轮没有发现阻塞时，可能没有退回记录。
4. 根据原始记录完成报告里的人工评价。对照组也可能做独立审查。无台账或无结构化派发只能说明这些证据未被采集。会话未完成时，得分只反映当时的工作区。比较完成的轮次，同模型重复运行后再判断差异是否稳定。

每项自动检查记 0 或 1 分。隐藏用例通过数、质量和流程证据单列，便于看清是代码结果改善了，还是审查过程更可追溯。

## 评分和清理

完成一轮后，运行器把评分写到 `evaluate/results/<运行编号>/scores.json`，结束时写入 `evaluation.md`。用后者记录人工判断和依据。工作区、每轮代码快照、CLI 配置、会话记录、检查日志和编排台账留在终端显示的临时目录。每轮从快照复制一个评分工作区，评分不会改变模型下一轮的输入。原始结果保留到你完成评分和评价并确认清理。

对已有独立场景仓库重新评分时，提供初始提交和轮次。评分器在临时副本中执行检查：

```bash
python3 evaluate/run.py score 05 WORKSPACE --base INITIAL_COMMIT --turn 2
```

核对评分和评价后，在交互终端运行以下命令。核对显示的路径，并输入完整的运行编号确认。命令只删除该编号对应的临时目录，保留仓库里的评分和评价：

```bash
python3 evaluate/run.py clean RUN_ID
```

没有交互终端时，例如在 Claude Code 里用 `!` 运行，用 `--confirm` 再写一遍完整的运行编号：

```bash
python3 evaluate/run.py clean RUN_ID --confirm RUN_ID
```
