# Spellbook

一个标准结构的 Agent Skills 技能库：每个技能是 `skills/<名称>/SKILL.md` 加可选的 `scripts/`、`references/`、`assets/`，目录名与技能的 `name` 一致。任何支持 `SKILL.md` 的 agent 都可以安装。

## 技能清单

| 技能 | 用途 |
| :--- | :--- |
| [multi-agent-cowork](skills/multi-agent-cowork/SKILL.md) | 主代理只做计划，你没有明确要求时不自己改代码也不自己审；改动由 `WORK` 代理执行，再经独立评审（单模型，或你选的多模型评审），代理都经 herdr-core 运行；只在显式调用时加载 |
| [multi-model-review](skills/multi-model-review/SKILL.md) | 让 2 个以上评审代理分别用你选的模型，经 herdr-core 独立评审已完成的工作，主代理逐条核实意见后报告；只在显式调用时加载 |
| [conversation-style](skills/conversation-style/SKILL.md) | 回复、技术解释和代码注释的措辞 |
| [create-commit](skills/create-commit/SKILL.md) | 起草并创建 Git 提交，提交后可推送并开 PR |
| [design-guidelines](skills/design-guidelines/SKILL.md) | 页面、界面和版面的设计与可用性评审 |
| [docs-style](skills/docs-style/SKILL.md) | 按 Google 开发者文档风格写作、评审和检查文档，附中文文档的标点、混排和术语约定 |
| [science-coding](skills/science-coding/SKILL.md) | 科学代码：动笔前确认目标和约定，按作者的脚本风格写数据处理和画图代码，用一次真实切片检查结果，不留备份副本、过程文档和未要求的中间数据 |

技能之间的关系：

- `science-coding` 需要搭配常驻规则 [science-coding/AGENTS.md](science-coding/AGENTS.md)，说明见 [science-coding/README.md](science-coding/README.md)。
- 不能假设 `multi-agent-cowork` 的代理会加载技能。代理的职责和报告格式写在 `references/work.md` 和 `references/review.md` 里，每个任务的 prompt 都让代理先读对应文件。科学代码再按 `science-coding` 的 `references/multi-agent-cowork.md` 让代理读取科学规则块。
- 提交信息和 PR 描述的格式由 `create-commit` 负责，回复措辞由 `conversation-style` 负责。

## 安装

仓库：`github.com/Shouyupedia/spellbook`。

| 工具 | 推荐方式 | 它读取的用户级技能目录 |
| :--- | :--- | :--- |
| Claude Code | 插件市场 | `~/.claude/skills/` |
| Codex | 共享目录 | `~/.agents/skills/` |
| opencode | 共享目录，或在配置里指向克隆目录 | `~/.agents/skills/`、`~/.config/opencode/skills/`、`~/.claude/skills/` |
| pi | `pi install`，或共享目录 | `~/.agents/skills/` |

每个工具只用一种方式安装。同一个技能放进两个被扫描的目录，会被发现两次。

### Claude Code

`.claude-plugin/marketplace.json` 把所有技能打包成一个插件 `shouyu-spellbook`：

```bash
claude plugin marketplace add Shouyupedia/spellbook
claude plugin install shouyu-spellbook@shouyu-spellbook
```

- 从本地克隆安装时，把第一行的仓库名换成克隆目录的路径。
- 技能名称带插件前缀，例如 `shouyu-spellbook:docs-style`。
- 更新：运行以下命令，然后重启 Claude Code 生效。

  ```bash
  claude plugin marketplace update shouyu-spellbook
  claude plugin update shouyu-spellbook@shouyu-spellbook
  ```
- 以前从 `spellbook` 市场装过 `delegated-work`、`multi-model-review`、`general-skills`、`science-coding` 或 `task-orchestrator` 插件的，这些插件已合并为 `shouyu-spellbook`，市场也改名为 `shouyu-spellbook`：先对装过的每个插件运行 `claude plugin uninstall <插件名>@spellbook`，再运行 `claude plugin marketplace remove spellbook`，然后按上面的命令重新添加市场并安装。项目里按旧模板写的 `AGENTS.md` 还指向 `science-coding` 合并前的旧技能名，按新的 [science-coding/AGENTS.md](science-coding/AGENTS.md) 更新。

不用插件时，把技能目录复制到 `~/.claude/skills/`：

```bash
git clone git@github.com:Shouyupedia/spellbook.git ~/spellbook
mkdir -p ~/.claude/skills
cp -r ~/spellbook/skills/* ~/.claude/skills/
```

opencode 也读取 `~/.claude/skills/`，所以这种复制方式不要和下面的共享目录同时用。按这种方式更新时，同样要处理“Codex、opencode 和 pi：共享目录”一节列出的已删除文件。

### Codex、opencode 和 pi：共享目录

这三个工具都读取 `~/.agents/skills/`，复制一次就都能用：

```bash
git clone git@github.com:Shouyupedia/spellbook.git ~/spellbook
mkdir -p ~/.agents/skills
cp -r ~/spellbook/skills/* ~/.agents/skills/
```

- 只装一部分时，把 `skills/*` 换成要装的技能目录。
- 只给某个项目用时，把目标换成该项目根目录下的 `.agents/skills/`。
- 更新：`git -C ~/spellbook pull`，然后重新执行 `cp` 那一行。`cp` 不会删除仓库里已经移除的文件：
  - 删除目标目录里的 `multi-agent-cowork/references/prompt.md` 和 `multi-agent-cowork/references/direct-edit.md`：`PROMPT` 代理和主代理自己做小改动的例外都已删除。
  - 删除目标目录里的 `multi-agent-cowork/scripts/session-model.py`，这个脚本已经不用。
  - `right-sized-work` 已删除。以前复制过的，手动删掉目标目录里的这个文件夹。
  - `intent-crystallizer`、`lean-sci-verification` 和 `ocean-code-idioms` 已合并为 `science-coding`。以前复制过的，手动删掉目标目录里的这 3 个文件夹；项目里按旧模板写的 `AGENTS.md` 还指向旧技能名，按新的 [science-coding/AGENTS.md](science-coding/AGENTS.md) 更新。
  - 以前装过 `artifact-checkpoint-guard` 的，手动删掉目标目录里的这个文件夹，它的规则已并入 `science-coding`。
  - `task-orchestrator` 和 `delegated-work` 已改名为 `multi-agent-cowork`。以前复制过的，手动删掉目标目录里的 `task-orchestrator` 和 `delegated-work` 文件夹，以及 opencode 的 `agents/task-orchestrator/` 文件夹；`science-coding/references/delegated-work.md` 已改名为 `multi-agent-cowork.md`，一并删掉旧文件。权限配置里写了 `delegated-work` 的，改成新名称。
  - 删掉 `~/.claude/agents/` 里旧的 `work.md`、`review.md`、`brainstorming.md`、`planning.md`、`implementation.md`、`testing.md` 和 `debugging.md`，以及 opencode 的 `~/.config/opencode/agents/delegated-work/` 文件夹（项目级的是 `.opencode/agents/delegated-work/`）：这些子代理定义已经删除。

### Codex

- 用上面的共享目录。Codex 也可以用自带的 `$skill-installer` 从这个仓库安装；它的文档没有给出固定语法，用一句话说明仓库和技能名即可。

### opencode

用上面的共享目录。不想复制时，在 `opencode.json` 的 `skills` 数组里指向克隆目录，之后只需要 `git pull`：

```json
{
  "$schema": "https://opencode.ai/config.json",
  "skills": ["~/spellbook/skills"]
}
```

这里和下文的配置都用 OpenCode V2 的写法：`skills` 是一个路径数组，权限写在 `permissions` 规则数组里。

### pi

```bash
pi install git:github.com/Shouyupedia/spellbook
```

- 加 `-l` 只装到当前项目。`pi list` 查看已装的包，`pi remove <source>` 卸载。
- 根目录的 `package.json` 声明了 `skills/` 目录。
- 用了 `pi install` 就不要再往 `~/.agents/skills/` 复制；同名技能只保留先发现的那个。
- `multi-agent-cowork` 和 `multi-model-review` 的代理都经 herdr-core 运行，不需要 pi 的子代理扩展。没装 herdr-core 时，这两个技能会提醒你安装并停止。

### 全局指令

[instructions/instructions.md](instructions/instructions.md) 是一份常驻的全局指令，每个会话都会读入：

- 文件访问：只读写会话的工作目录和当前仓库。其他路径先说明路径和用途，得到你的同意后再访问，临时目录和外部仓库的缓存也一样。一次同意对该路径及其下的内容有效到会话结束。已安装技能自己的目录不用问：可以读取其中的文件、运行其中的脚本，但不能写。
- 沟通：用中文回复、用英文与其他代理交流的语言约定，写给其他代理的 prompt 的句式规则，直接回答，不加防御性的保留语。
- 工程原则：选最简单的实现，在已能用的产品上逐步加功能，删掉过时的路径而不留兼容层，先复用已有依赖。
- 测试：从用户实际使用的入口验证结果，如实报告没验证的部分；任务或项目要求时才加测试。
- 项目知识写进版本库的 `docs/`，不放代理的自动记忆。
- 外部仓库浅克隆到 `/tmp/repos/<owner>/<repo>` 并复用。

文件约 7 KB，每个会话都要占用这部分上下文。按工具引用它，路径以克隆在 `~/spellbook` 为例：

- **Claude Code**：在 `~/.claude/CLAUDE.md` 里加一行 `@~/spellbook/instructions/instructions.md`。之后 `git -C ~/spellbook pull` 就会更新。
- **Codex**：Codex 的文档只说明按目录拼接 `AGENTS.md`，没有提到引用其他文件，所以要把内容复制进 `~/.codex/AGENTS.md`。这个文件已有内容时手动合并，不要整个覆盖。每次更新仓库后重新复制。
- **其他工具**：把文件内容放进它的全局规则文件。

## 使用

多数技能由模型按请求自动加载。`multi-agent-cowork` 和 `multi-model-review` 只在你显式调用时加载，用法见：

- [multi-agent-cowork 使用说明](docs/multi-agent-cowork.md)：启动前的 herdr-core 检查，主代理什么时候才自己改和审，为各角色选择模型、推理强度和运行环境，保存的运行环境和模型清单，选择评审方式，评审后的汇报和修复，并行派发和改动范围的核对。
- [multi-model-review 使用说明](docs/multi-model-review.md)：评审前的提问、沿用上次的评审组合、评审说明和评审标准、评审提交范围或 PR、核实、汇报和修复。

### 显式调用

模型不会因为请求看起来合适就自己加载这两个技能。下表以 `multi-agent-cowork` 为例，`multi-model-review` 把技能名替换掉即可：

| 工具 | 禁止自动加载的设置 | 调用方式 |
| :--- | :--- | :--- |
| Claude Code | `SKILL.md` 前置元数据 `disable-model-invocation: true` | `/multi-agent-cowork`；插件安装时为 `/shouyu-spellbook:multi-agent-cowork` |
| Codex | `agents/openai.yaml` 的 `policy.allow_implicit_invocation: false` | `$multi-agent-cowork`，或在 `/skills` 里选择 |
| pi | `SKILL.md` 前置元数据 `disable-model-invocation: true` | `/skill:multi-agent-cowork` |
| opencode | `SKILL.md` 前置元数据 `disable-model-invocation: true`，效果同 `metadata.opencode/autoinvoke: false` | 在消息里写 `@multi-agent-cowork` |

在 `multi-agent-cowork` 里选多模型评审，也算显式调用 `multi-model-review`。禁止自动加载的设置会挡住模型自己加载技能，所以主代理直接读取它的 `SKILL.md`。

opencode 要再加一道保险时，在 `opencode.json` 里把这些技能设为加载前询问，每次加载都需要你确认。规则按顺序匹配，最后一条匹配的生效：

```json
{
  "$schema": "https://opencode.ai/config.json",
  "permissions": [
    { "action": "skill", "resource": "multi-agent-cowork", "effect": "ask" },
    { "action": "skill", "resource": "multi-model-review", "effect": "ask" }
  ]
}
```

## 运行要求

- `multi-agent-cowork` 和 `multi-model-review` 都需要 herdr-core（`hc`）、Python 3 和至少一种运行环境：agy、Claude Code（`claude`）、Codex 或 Pi。agy 用 `--dangerously-skip-permissions` 自动批准工具调用；Claude Code 用 `--permission-mode auto` 自动审核工具请求；Codex 用 `--approve-for-me` 在工作区沙箱内自动审核请求；Pi 沿用自身的权限设置。
- 用 agy 运行 Magpie 模型时，还需要安装并配置 Magpie。两个技能都通过 `magpie agy run` 启动，模型 ID 包含推理强度，见[运行环境](docs/multi-agent-cowork.md#运行环境)。
- 两个技能首次调用时查询已安装的运行环境和它们的模型，存到 `~/.cache/multi-model-review/harnesses.json`。之后只读这份清单，所选的配置出错时才重新获取，见[运行环境和模型清单](docs/multi-agent-cowork.md#运行环境和模型清单)。
- `multi-agent-cowork` 分别询问 `WORK` 和单模型 `REVIEW` 的模型、推理强度和运行环境，也可以沿用上次保存的配置。派发前后用 Git 树快照核对改动范围；不在 Git 仓库里时，改为核对代理报告的文件列表。
- 直接调用 `multi-model-review` 或把它选作最终评审时，为每位评审代理分别选择这 3 项，也可以沿用上次保存的完整组合。评审 PR 还需要已登录的 `gh`。
- `docs-style` 的检查脚本需要 Python 3，只用标准库。系统里没有 `python` 命令时用 `python3`。
- `create-commit` 创建 PR 时需要 `gh`。

## 致谢

本仓库参考了 [ZeroClover/Skills](https://github.com/ZeroClover/Skills)，感谢原作者的开源分享。
