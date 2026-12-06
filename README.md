# Spellbook

一个标准结构的 Agent Skills 技能库：每个技能是 `skills/<名称>/SKILL.md` 加可选的 `scripts/`、`references/`、`assets/`，目录名与技能的 `name` 一致。任何支持 `SKILL.md` 的 agent 都可以安装。

## 技能清单

| 技能 | 用途 | 分组 |
| :--- | :--- | :--- |
| [delegated-work](skills/delegated-work/SKILL.md) | 主代理做计划，改代码交给子代理，最后做一次独立评审（单模型，或你选的多模型评审）；只在显式调用时加载 | `delegated-work` |
| [multi-model-review](skills/multi-model-review/SKILL.md) | 让 2 个以上评审代理分别用你选的模型，经 herdr-core 独立评审已完成的工作，主代理逐条核实意见后报告；只在显式调用时加载 | `multi-model-review` |
| [right-sized-work](skills/right-sized-work/SKILL.md) | 控制产出规模：不过度防御、不滥建测试和文件，如实报告阻塞；只在显式调用时加载，`delegated-work` 的 `WORK` 子代理自动遵守它的规则 | `general-skills` |
| [conversation-style](skills/conversation-style/SKILL.md) | 回复、技术解释和代码注释的措辞 | `general-skills` |
| [create-commit](skills/create-commit/SKILL.md) | 起草并创建 Git 提交，提交后可推送并开 PR | `general-skills` |
| [design-guidelines](skills/design-guidelines/SKILL.md) | 页面、界面和版面的设计与可用性评审 | `general-skills` |
| [docs-style](skills/docs-style/SKILL.md) | 按 Google 开发者文档风格写作、评审和检查文档 | `general-skills` |
| [intent-crystallizer](skills/intent-crystallizer/SKILL.md) | 科学代码：动笔前探查约定，给出微契约 | `science-coding` |
| [lean-sci-verification](skills/lean-sci-verification/SKILL.md) | 科学代码：单次物理量检查，禁止备份副本、过程文档和未要求的中间数据落盘 | `science-coding` |
| [ocean-code-idioms](skills/ocean-code-idioms/SKILL.md) | 科学代码：按作者的脚本风格写数据处理和画图代码 | `science-coding` |

技能之间的关系：

- `science-coding` 的 3 个技能是对 `right-sized-work` 的领域补充，冲突时以科学规则为准。它们需要搭配常驻规则 [science-coding/AGENTS.md](science-coding/AGENTS.md)，说明见 [science-coding/README.md](science-coding/README.md)。
- 不能假设 `delegated-work` 的子代理会加载技能。通用规则写在它的子代理定义（`agents/work.md` 和 `agents/review.md`）里；宿主没有加载这些定义时，prompt 里加一行让子代理先读对应文件。科学代码再按 `lean-sci-verification` 的 `references/delegated-work.md` 让子代理读取科学规则块。
- 提交信息和 PR 描述的格式由 `create-commit` 负责，回复措辞由 `conversation-style` 负责；调用了 `right-sized-work` 时，最终报告的顺序由它的 `Communication` 小节负责。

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

`.claude-plugin/marketplace.json` 把技能分成四个插件：

```bash
claude plugin marketplace add Shouyupedia/spellbook
claude plugin install delegated-work@spellbook
claude plugin install multi-model-review@spellbook
claude plugin install general-skills@spellbook
claude plugin install science-coding@spellbook
```

- 从本地克隆安装时，把第一行的仓库名换成克隆目录的路径。
- `delegated-work` 插件同时安装 2 个子代理定义 `work` 和 `review`，名称带插件前缀，例如 `delegated-work:review`。
- 更新：先运行 `claude plugin marketplace update spellbook` 刷新市场缓存，再运行 `claude plugin update <插件名>@spellbook` 更新已安装的插件（如 `general-skills@spellbook`），然后重启 Claude Code 生效。
- 以前装过 `task-orchestrator` 插件的，它已改名为 `delegated-work`：先 `claude plugin uninstall task-orchestrator@spellbook`，再安装 `delegated-work@spellbook`。

不用插件时，把技能目录复制到 `~/.claude/skills/`，并另外复制子代理定义，因为 Claude Code 不会把技能目录里的 `agents/` 当作子代理：

```bash
git clone git@github.com:Shouyupedia/spellbook.git ~/spellbook
mkdir -p ~/.claude/skills ~/.claude/agents
cp -r ~/spellbook/skills/* ~/.claude/skills/
cp ~/spellbook/skills/delegated-work/agents/*.md ~/.claude/agents/
```

没有安装这 2 个子代理时，`delegated-work` 改用 `general-purpose`，并让它先读对应的定义文件。opencode 也读取 `~/.claude/skills/`，所以这种复制方式不要和下面的共享目录同时用。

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
  - 以前装过 `artifact-checkpoint-guard` 的，手动删掉目标目录里的这个文件夹，它的规则已并入 `lean-sci-verification`。
  - `task-orchestrator` 已改名为 `delegated-work`。以前复制过的，手动删掉目标目录里的 `task-orchestrator` 文件夹，以及 opencode 的 `agents/task-orchestrator/` 文件夹，再按本节和 opencode 一节重新复制。`~/.claude/agents/` 里的 `work.md` 和 `review.md` 文件名不变，重新复制即可覆盖。
  - 还要删掉 `~/.claude/agents/` 里旧的 `brainstorming.md`、`planning.md`、`implementation.md`、`testing.md` 和 `debugging.md`：这 5 个子代理定义已经删除。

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

使用 `delegated-work` 时，另外安装 OpenCode V2 格式的 2 个子代理。它们放在单独的 `delegated-work/` 子目录里，代理名因此带上目录前缀，例如 `delegated-work/review`，不会和其他同名代理冲突：

```bash
mkdir -p ~/.config/opencode/agents/delegated-work
cp ~/spellbook/skills/delegated-work/agents-opencode/*.md ~/.config/opencode/agents/delegated-work/
```

- 只给某个项目用时，把复制目标换成该项目根目录下的 `.opencode/agents/delegated-work/`。
- 更新：重新执行 `cp` 那一行。
- 复制后运行 `opencode reload`，几秒后用 `opencode debug agents` 确认列表里有这 2 个代理。`reload` 刚返回时列表可能还没更新。

装好后，`delegated-work` 按任务类型选用 `delegated-work/work` 或 `delegated-work/review`；未安装时使用内置的 `general`，并让它先读对应的定义文件。`review` 是只读代理，禁用 `edit` 权限，涵盖编辑、写入和补丁工具；它仍保留 shell 来运行验收检查，所以这项权限不能保证仓库未被修改。两个代理都禁止继续派发子代理和直接向用户提问。

### pi

```bash
pi install git:github.com/Shouyupedia/spellbook
```

- 加 `-l` 只装到当前项目。`pi list` 查看已装的包，`pi remove <source>` 卸载。
- 根目录的 `package.json` 声明了 `skills/` 目录。
- 用了 `pi install` 就不要再往 `~/.agents/skills/` 复制；同名技能只保留先发现的那个。
- pi 不带子代理。没有安装提供子代理的扩展时，`delegated-work` 在 pi 里直接完成工作，并在最终总结里说明没有做独立评审。

### 全局指令

[instructions/instructions.md](instructions/instructions.md) 是一份常驻的全局指令，每个会话都会读入：

- 沟通：用中文回复、用英文与其他代理交流的语言约定，直接回答，不加防御性的保留语。
- 工程原则：选最简单的实现，在已能用的产品上逐步加功能，删掉过时的路径而不留兼容层，先复用已有依赖。
- 测试：从用户实际使用的入口验证结果，如实报告没验证的部分；任务或项目要求时才加测试。
- 项目知识写进版本库的 `docs/`，不放代理的自动记忆。
- 外部仓库浅克隆到 `/tmp/repos/<owner>/<repo>` 并复用。

它不含 `right-sized-work` 的规则，那个技能只在显式调用时加载。文件约 6 KB，每个会话都要占用这部分上下文。按工具引用它，路径以克隆在 `~/spellbook` 为例：

- **Claude Code**：在 `~/.claude/CLAUDE.md` 里加一行 `@~/spellbook/instructions/instructions.md`。之后 `git -C ~/spellbook pull` 就会更新。
- **Codex**：Codex 的文档只说明按目录拼接 `AGENTS.md`，没有提到引用其他文件，所以要把内容复制进 `~/.codex/AGENTS.md`。这个文件已有内容时手动合并，不要整个覆盖。每次更新仓库后重新复制。
- **其他工具**：把文件内容放进它的全局规则文件。

## 使用

多数技能由模型按请求自动加载。`delegated-work`、`multi-model-review` 和 `right-sized-work` 只在你显式调用时加载。前两个的用法见：

- [delegated-work 使用说明](docs/delegated-work.md)：选择模型和评审方式、各模型在哪里运行、经 herdr-core 运行的要求。
- [multi-model-review 使用说明](docs/multi-model-review.md)：评审前的提问、沿用上次的评审组合、评审提交范围或 PR、核实和修复。

### 显式调用

模型不会因为请求看起来合适就自己加载这三个技能。下表以 `delegated-work` 为例，其他两个把技能名替换掉即可；插件安装时斜杠前是所在插件名，例如 `/general-skills:right-sized-work`：

| 工具 | 禁止自动加载的设置 | 调用方式 |
| :--- | :--- | :--- |
| Claude Code | `SKILL.md` 前置元数据 `disable-model-invocation: true` | `/delegated-work`；插件安装时为 `/delegated-work:delegated-work` |
| Codex | `agents/openai.yaml` 的 `policy.allow_implicit_invocation: false` | `$delegated-work`，或在 `/skills` 里选择 |
| pi | `SKILL.md` 前置元数据 `disable-model-invocation: true` | `/skill:delegated-work` |
| opencode | 没有对应的元数据，只靠 `description` 里“仅显式调用”的说明 | 在消息里写明“用 delegated-work” |

在 `delegated-work` 里选多模型评审，也算显式调用 `multi-model-review`。禁止自动加载的设置会挡住模型自己加载技能，所以主代理直接读取它的 `SKILL.md`。

`right-sized-work` 的规则已写进 `delegated-work` 的 `WORK` 子代理定义（`agents/work.md`），所以委派出去的改动自动遵守，不需要加载这个技能。`delegated-work` 的主代理和其他场景只在你显式调用时才用它。

opencode 要再加一道保险时，在 `opencode.json` 里把这些技能设为加载前询问，模型每次尝试加载都需要你确认：

```json
{
  "$schema": "https://opencode.ai/config.json",
  "permission": {
    "skill": { "delegated-work": "ask", "multi-model-review": "ask", "right-sized-work": "ask" }
  }
}
```

## 运行要求

- `delegated-work` 用 `git status` 核对子代理改动的范围。不在 Git 仓库里时，改为核对子代理报告的文件列表。把任务派给 GPT、Gemini 或其他非 Claude 模型时，需要 herdr-core（`hc`）、Python 3，以及对应的 `codex`、`pi`（带 pi-auto-mode 扩展）或 `claude`。最终评审选多模型时，要求同 `multi-model-review`。
- `multi-model-review` 需要 herdr-core（`hc`）、Python 3，以及所选模型对应的 `codex`、`pi`（带 pi-auto-mode 扩展）或 `claude`；评审 PR 时还需要已登录的 `gh`。
- `docs-style` 的检查脚本需要 Python 3，只用标准库。系统里没有 `python` 命令时用 `python3`。
- `create-commit` 创建 PR 时需要 `gh`。

## 致谢

本仓库参考了 [ZeroClover/Skills](https://github.com/ZeroClover/Skills)，感谢原作者的开源分享。
