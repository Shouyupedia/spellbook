# multi-agent-cowork 触发评测

这里的用例用 `claude plugin eval` 检查模型会不会自行加载 `multi-agent-cowork` 技能。这个技能设了 `disable-model-invocation: true`，只能由用户显式调用，所以所有用例都要求模型一次都不调用它，包括本身符合委派条件的请求。技能由 Claude Code 自己加载，所以测的是原生的技能发现。

需要 Claude Code v2.1.269 或更高版本。

## 用例

`multi-agent-cowork-trigger/` 下有 8 条用例，每条是一个目录，里面有题目 `prompt.md` 和评分器 `graders/`。

| 用例 | 类别 | 内容 |
| --- | --- | --- |
| `explicit-phases` | 符合条件 | 写明设计、实现、测试和审查各阶段的完整开发任务 |
| `implicit-phases` | 符合条件 | 从零写一个多模块的 Python 包，不写阶段 |
| `review-requested` | 符合条件 | 小修复加用户要求的独立审查 |
| `small-fix` | 不符合条件 | 一个小修复 |
| `fix-with-own-check` | 不符合条件 | 修复后自己跑测试确认 |
| `tests-for-one-function` | 不符合条件 | 只给一个函数补测试 |
| `chained-computation` | 不符合条件 | 先算、再算、保存结果的一次性计算 |
| `question-only` | 不符合条件 | 纯提问，不改代码 |

评分器都是确定性的 `tool_used`，不需要评审模型，每条用例都要求一次都不用 `Skill` 工具加载 `multi-agent-cowork`。“符合条件”的 3 条在改为显式调用之前是正例，现在用来确认符合条件的请求也不会自动加载；显式调用（`/multi-agent-cowork`）不在评测范围内。

每个会话从空目录开始，所以题目自带所需的代码。会话最多 10 轮、300 秒（`implicit-phases` 是 5 轮）。用例只检查技能是否被加载，不评价任务做得怎么样。

## 运行

在仓库根目录运行。先跑一个会话，确认技能确实加载了：

```bash
claude plugin eval . --case explicit-phases --runs 1 --ablation none --no-publish
```

输出里应有一行 `Plugin under test: "<仓库目录名>" (no version) at <仓库路径>`。出现 `Plugin under test: none resolved` 时，会话在没有技能的情况下运行，结果不能用。

确认后跑全部用例，每条 3 次，共 24 个会话：

```bash
claude plugin eval . --tag multi-agent-cowork --ablation none --no-publish --keep-temp
```

- `--ablation none`：只跑加载技能的一组。不加时还会跑一组不加载技能的对照，会话数翻倍，而对照组没有这个技能，必然通过。
- `--no-publish`：报告只留在本地，不发布到 claude.ai。
- `--keep-temp`：保留每个会话的轨迹，用来查没调用技能的原因。不加时正常结束的会话的临时目录会被删除。
- `--trust-plugin`：在不能回答信任提示的环境里加上，例如 Claude Code 的 `!` 前缀。

结果写在 `results/<时间戳>/`：`aggregate-result.json` 是明细，`report.html` 是报告。这个目录已被忽略，不进入版本库。

## 可写工具

除 `implicit-phases` 外，用例只允许只读工具和 `Skill`，执行不了 `hc`，所以即使技能被加载也派发不了代理。`implicit-phases` 另外声明了 `Write`、`Edit` 和 `Bash`，用来检验只读环境是否让模型跳过技能。这三个工具受 CLI 管控，必须在命令行授权，否则用例里的声明不生效：

```bash
claude plugin eval . --case implicit-phases --runs 3 --ablation none --no-publish --keep-temp --max-cost-usd 3 --allow-tools Write Edit
```

- 授权 `Bash` 时，CLI 要求 Docker 凭据目录（`~/.docker` 或 `$DOCKER_CONFIG`）里没有符号链接，否则拒绝运行。不授权 `Bash` 时，CLI 会把它从工具中去掉并给出提示，其余照常。
- 能写文件后，模型可能真的把整个包写出来。`--max-cost-usd` 给这次运行设一个费用上限。
- 运行后先看轨迹开头 `init` 事件的 `tools` 列表，确认授权的工具确实出现了。

## 读取结果

- 仓库根目录只有市场清单，没有 `plugin.json`，CLI 认不出它是插件。所以每条用例的 `prompt.md` 都写了 `plugins: ["../../.."]`，把仓库根目录指定为被测插件。新增用例时要带上这一行。
- 这样加载的是一个以仓库目录名命名的插件，包含 `skills/` 下的全部技能，技能名带这个前缀，例如克隆在 `~/spellbook` 时为 `spellbook:multi-agent-cowork`。它不等同于从市场安装的 `shouyu-spellbook` 插件。
- 每条 3 次只能看出明显的差异。被中断的会话（`partial: true` 的批次里报 `interrupted` 的那些）不计入调用率。
