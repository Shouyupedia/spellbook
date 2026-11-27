# Myskills

一个标准结构的 Agent Skills 技能库：每个技能是 `skills/<名称>/SKILL.md` 加可选的 `scripts/`、`references/`、`assets/`，目录名与技能的 `name` 一致。任何支持 `SKILL.md` 的 agent 都可以安装。

## 技能清单

| 技能 | 用途 | 分组 |
| :--- | :--- | :--- |
| [task-orchestrator](skills/task-orchestrator/SKILL.md) | 多步开发任务按类型拆分，分派给子代理，带检查台账和独立评审 | `task-orchestrator` |
| [right-sized-work](skills/right-sized-work/SKILL.md) | 控制产出规模：不过度防御、不滥建测试和文件，如实报告阻塞 | `general-skills` |
| [conversation-style](skills/conversation-style/SKILL.md) | 回复、技术解释和代码注释的措辞 | `general-skills` |
| [create-commit](skills/create-commit/SKILL.md) | 起草并创建 Git 提交和 PR | `general-skills` |
| [design-guidelines](skills/design-guidelines/SKILL.md) | 页面、界面和版面的设计与可用性评审 | `general-skills` |
| [docs-style](skills/docs-style/SKILL.md) | 按 Google 开发者文档风格写作、评审和检查文档 | `general-skills` |
| [intent-crystallizer](skills/intent-crystallizer/SKILL.md) | 科学代码：动笔前探查约定，给出微契约 | `science-coding` |
| [artifact-checkpoint-guard](skills/artifact-checkpoint-guard/SKILL.md) | 科学代码：禁止备份副本、过程文档和中间数据落盘 | `science-coding` |
| [lean-sci-verification](skills/lean-sci-verification/SKILL.md) | 科学代码：用单次物理量检查代替测试套件 | `science-coding` |
| [ocean-code-idioms](skills/ocean-code-idioms/SKILL.md) | 物理海洋学代码的写法和不变量 | `science-coding` |

技能之间的关系：

- `science-coding` 的 4 个技能是对 `right-sized-work` 的领域补充，冲突时以科学规则为准。它们需要搭配常驻规则 [science-coding/AGENTS.md](science-coding/AGENTS.md)，说明见 [science-coding/README.md](science-coding/README.md)。
- `task-orchestrator` 的子代理不会加载技能。通用规则由它自带的标准 CONSTRAINTS 块逐字带进每个子代理的 prompt；科学代码再按 `lean-sci-verification` §4 追加一块。
- 提交信息和 PR 描述的格式由 `create-commit` 负责，回复措辞由 `conversation-style` 负责，最终报告的顺序由 `right-sized-work` §8 负责。

## 安装

### Claude Code（插件）

仓库根目录的 `.claude-plugin/marketplace.json` 把技能分成三个插件。在终端运行：

```bash
claude plugin marketplace add /path/to/Myskills
claude plugin install task-orchestrator@myskills
claude plugin install general-skills@myskills
claude plugin install science-coding@myskills
```

`task-orchestrator` 插件同时安装 6 个子代理定义，名称带插件前缀，例如 `task-orchestrator:review`。

### 其他 agent，或不用插件的 Claude Code（复制）

把需要的技能目录整个复制到该工具的技能目录，保留 `scripts/`、`references/` 等子目录：

| 工具 | 技能目录 |
| :--- | :--- |
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.codex/skills/` |
| Gemini 系 | `~/.gemini/config/skills/` |

```bash
cp -r skills/right-sized-work skills/task-orchestrator ~/.codex/skills/
```

Claude Code 不会把技能目录里的 `agents/` 当作子代理。不用插件时，另外复制一次：

```bash
mkdir -p ~/.claude/agents
cp skills/task-orchestrator/agents/*.md ~/.claude/agents/
```

没有安装这 6 个子代理时，`task-orchestrator` 会改用 `general-purpose`。

修改本仓库后，插件安装用 `claude plugin marketplace update myskills` 更新，复制安装需要重新复制。

## 运行要求

- `task-orchestrator` 的脚本需要 `bash` 和 `git`。Windows 上用 Git Bash。
- `docs-style` 的检查脚本需要 Python 3，只用标准库。
- `create-commit` 创建 PR 时需要 `gh`。
