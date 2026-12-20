# 技能触发评测

这里的用例用 `claude plugin eval` 检查模型加载技能的时机：该加载时加载，不该加载时不加载。技能由 Claude Code 自己加载，所以测的是原生的技能发现，也就是各技能 `description` 的措辞。用例只检查技能是否被加载，不评价任务做得怎么样。

需要 Claude Code v2.1.269 或更高版本。

## 用例

每个技能一个目录，目录下每条用例一个子目录，里面有题目 `prompt.md` 和评分器 `graders/`。用例的名称是子目录名，在所有目录里不重复。

| 目录 | 应加载 | 不应加载 |
| --- | --- | --- |
| `conversation-style-trigger/` | `change-summary`：要一段简短的改动摘要<br>`explain-retry`：把一段重试逻辑解释清楚 | `rename-variable`：只要改好的代码 |
| `create-commit-trigger/` | `draft-message`：按暂存区的 diff 起草提交信息<br>`split-scope`：决定提交范围并起草提交信息 | `explain-rebase`：只问 Git 概念 |
| `design-guidelines-trigger/` | `review-signup-form`：评审表单的版面和可用性<br>`slide-layout`：重新安排一页幻灯片 | `fix-click-handler`：修页面脚本的逻辑错误 |
| `docs-style-trigger/` | `write-readme`：给命令行工具写 README<br>`review-howto`：按文档规范评审操作指南 | `explain-rounding`：纯技术提问 |
| `science-coding-trigger/` | `matlab-eke-loop`：优化处理 ROMS 输出的 MATLAB 脚本<br>`python-mld-plot`：写计算并绘制混合层深度的脚本 | `flask-limit-bug`：修普通 Web 接口的错误 |
| `multi-agent-cowork-trigger/` | 无 | `explicit-phases`：写明设计、实现、测试和审查各阶段的完整开发任务 |

- 评分器都是确定性的 `tool_used`，不需要评审模型。“应加载”的用例要求至少用一次 `Skill` 工具加载对应的技能，“不应加载”的用例要求一次都不用。
- `multi-agent-cowork` 和 `multi-model-review` 设了 `disable-model-invocation: true`，Claude Code 不把它们的描述放进上下文，模型本来就无法自行加载，`tests/skills-layout.py` 也静态检查这项设置。`explicit-phases` 是一条冒烟用例：请求本身符合委派条件，用来确认这个开关仍然生效。显式调用（`/multi-agent-cowork`）不在评测范围内。
- 每个会话从空目录开始，所以题目自带所需的代码。用例只允许只读工具和 `Skill`，会话最多 10 轮、300 秒。

## 运行

在仓库根目录运行。先跑一个会话，确认技能确实加载了：

```bash
claude plugin eval . --case write-readme --runs 1 --ablation none --no-publish
```

输出里应有一行 `Plugin under test: "<仓库目录名>" (no version) at <仓库路径>`。出现 `Plugin under test: none resolved` 时，会话在没有技能的情况下运行，结果不能用。

改了哪个技能的 `description`，就跑哪个技能的用例。每条用例跑 3 次，一个技能 3 条用例共 9 个会话：

```bash
claude plugin eval . --tag docs-style --ablation none --no-publish --keep-temp
```

不加 `--tag` 时跑全部 16 条用例，共 48 个会话。每个目录的用例都带技能名这个标签，另有 `positive` 或 `negative` 标签。

- `--ablation none`：只跑加载技能的一组。不加时还会跑一组不加载技能的对照，会话数翻倍，而对照组没有这些技能，不能说明描述写得好不好。
- `--no-publish`：报告只留在本地，不发布到 claude.ai。
- `--keep-temp`：保留每个会话的轨迹，用来查技能为什么被加载或没被加载。不加时正常结束的会话的临时目录会被删除。
- `--trust-plugin`：在不能回答信任提示的环境里加上，例如 Claude Code 的 `!` 前缀。
- `--max-cost-usd`：给这次运行设一个费用上限。

结果写在 `results/<时间戳>/`：`aggregate-result.json` 是明细，`report.html` 是报告。这个目录已被忽略，不进入版本库。

## 读取结果

- 仓库根目录只有市场清单，没有 `plugin.json`，CLI 认不出它是插件。所以每条用例的 `prompt.md` 都写了 `plugins: ["../../.."]`，把仓库根目录指定为被测插件。新增用例时要带上这一行。
- 这样加载的是一个以仓库目录名命名的插件，包含 `skills/` 下的全部技能，技能名带这个前缀，例如克隆在 `~/spellbook` 时为 `spellbook:docs-style`。它不等同于从市场安装的 `shouyu-spellbook` 插件。评分器的正则同时匹配带前缀和不带前缀的技能名。
- 默认的通过线是 3 次全部符合预期。触发有随机性，每条 3 次只能看出明显的差异。被中断的会话（`partial: true` 的批次里报 `interrupted` 的那些）不计入加载率。
- “应加载”的用例 3 次都没加载时，先看轨迹里模型有没有考虑过这个技能，再改 `description`，把最主要的使用场景写在最前面。
