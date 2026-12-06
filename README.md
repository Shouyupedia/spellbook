# Spellbook

一个标准结构的 Agent Skills 技能库：每个技能是 `skills/<名称>/SKILL.md` 加可选的 `scripts/`、`references/`、`assets/`，目录名与技能的 `name` 一致。任何支持 `SKILL.md` 的 agent 都可以安装。

## 技能清单

| 技能 | 用途 | 分组 |
| :--- | :--- | :--- |
| [task-orchestrator](skills/task-orchestrator/SKILL.md) | 主代理做计划，改代码交给子代理，最后做一次独立评审（单模型，或你选的多模型评审）；只在显式调用时加载 | `task-orchestrator` |
| [multi-model-review](skills/multi-model-review/SKILL.md) | 让 2 个以上评审代理分别用你选的模型，经 herdr-core 独立评审已完成的工作，主代理逐条核实意见后报告；只在显式调用时加载 | `multi-model-review` |
| [right-sized-work](skills/right-sized-work/SKILL.md) | 控制产出规模：不过度防御、不滥建测试和文件，如实报告阻塞 | `general-skills` |
| [conversation-style](skills/conversation-style/SKILL.md) | 回复、技术解释和代码注释的措辞 | `general-skills` |
| [create-commit](skills/create-commit/SKILL.md) | 起草并创建 Git 提交，提交后可推送并开 PR | `general-skills` |
| [design-guidelines](skills/design-guidelines/SKILL.md) | 页面、界面和版面的设计与可用性评审 | `general-skills` |
| [docs-style](skills/docs-style/SKILL.md) | 按 Google 开发者文档风格写作、评审和检查文档 | `general-skills` |
| [intent-crystallizer](skills/intent-crystallizer/SKILL.md) | 科学代码：动笔前探查约定，给出微契约 | `science-coding` |
| [lean-sci-verification](skills/lean-sci-verification/SKILL.md) | 科学代码：单次物理量检查，禁止备份副本、过程文档和未要求的中间数据落盘 | `science-coding` |
| [ocean-code-idioms](skills/ocean-code-idioms/SKILL.md) | 科学代码：按作者的脚本风格写数据处理和画图代码；海洋和大气模式数据另加物理海洋学不变量 | `science-coding` |

技能之间的关系：

- `science-coding` 的 3 个技能是对 `right-sized-work` 的领域补充，冲突时以科学规则为准。它们需要搭配常驻规则 [science-coding/AGENTS.md](science-coding/AGENTS.md)，说明见 [science-coding/README.md](science-coding/README.md)。
- 不能假设 `task-orchestrator` 的子代理会加载技能。通用规则写在它的子代理定义（`agents/work.md` 和 `agents/review.md`）里；宿主没有加载这些定义时，prompt 里加一行让子代理先读对应文件。科学代码再按 `lean-sci-verification` 的 `references/orchestration.md` 让子代理读取科学规则块。
- 提交信息和 PR 描述的格式由 `create-commit` 负责，回复措辞由 `conversation-style` 负责，最终报告的顺序由 `right-sized-work` 的 `Communication` 小节负责。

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
claude plugin install task-orchestrator@spellbook
claude plugin install multi-model-review@spellbook
claude plugin install general-skills@spellbook
claude plugin install science-coding@spellbook
```

- 从本地克隆安装时，把第一行的仓库名换成克隆目录的路径。
- `task-orchestrator` 插件同时安装 2 个子代理定义 `work` 和 `review`，名称带插件前缀，例如 `task-orchestrator:review`。
- 更新：`claude plugin marketplace update spellbook`。

不用插件时，把技能目录复制到 `~/.claude/skills/`，并另外复制子代理定义，因为 Claude Code 不会把技能目录里的 `agents/` 当作子代理：

```bash
git clone git@github.com:Shouyupedia/spellbook.git ~/spellbook
mkdir -p ~/.claude/skills ~/.claude/agents
cp -r ~/spellbook/skills/* ~/.claude/skills/
cp ~/spellbook/skills/task-orchestrator/agents/*.md ~/.claude/agents/
```

没有安装这 2 个子代理时，`task-orchestrator` 改用 `general-purpose`，并让它先读对应的定义文件。opencode 也读取 `~/.claude/skills/`，所以这种复制方式不要和下面的共享目录同时用。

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
  - `task-orchestrator` 已删除 `scripts/` 目录和 `brainstorming`、`planning`、`implementation`、`testing`、`debugging` 这 5 个子代理定义。以前复制过的，手动删掉目标目录里的这些文件，包括 `~/.claude/agents/` 和 opencode 的 `agents/task-orchestrator/` 下的旧定义。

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

使用 `task-orchestrator` 时，另外安装 OpenCode V2 格式的 2 个子代理。它们放在单独的 `task-orchestrator/` 子目录里，代理名因此带上目录前缀，例如 `task-orchestrator/review`，不会和其他同名代理冲突：

```bash
mkdir -p ~/.config/opencode/agents/task-orchestrator
cp ~/spellbook/skills/task-orchestrator/agents-opencode/*.md ~/.config/opencode/agents/task-orchestrator/
```

- 只给某个项目用时，把复制目标换成该项目根目录下的 `.opencode/agents/task-orchestrator/`。
- 更新：重新执行 `cp` 那一行。
- 复制后运行 `opencode reload`，几秒后用 `opencode debug agents` 确认列表里有这 2 个代理。`reload` 刚返回时列表可能还没更新。

装好后，`task-orchestrator` 按任务类型选用 `task-orchestrator/work` 或 `task-orchestrator/review`；未安装时使用内置的 `general`，并让它先读对应的定义文件。`review` 是只读代理，禁用 `edit` 权限，涵盖编辑、写入和补丁工具；它仍保留 shell 来运行验收检查，所以这项权限不能保证仓库未被修改。两个代理都禁止继续派发子代理和直接向用户提问。

代理定义不指定 `model`，模型和推理强度由你在每次编排派发前选择，见下一节。配置了路由器时，将 `TASK_TYPE: WORK` 或 `TASK_TYPE: REVIEW` 放在每个任务 prompt 的首行，并在网关确认实际选中的模型。任务类型从 6 种减到了 2 种，按旧类型名匹配的网关规则需要改成这两个名称。维护代理正文时，同步修改 `agents/` 和 `agents-opencode/`；`bash tests/task-orchestrator-sync.sh` 会检查两份的 `description` 和正文一致。

### 按模型分派到 Codex、Pi 或本地子代理

每次编排第一次派发前，主代理先问 `WORK` 用哪个模型和推理强度，以及最终评审用单模型还是多模型，整次编排（包括修复轮次）沿用这些回答：

- 单模型：再问 `REVIEW` 的模型和推理强度，由一个 `REVIEW` 代理评审。
- 多模型：在同一个问题里选评审代理的数目（2 到 4 个，也可以填更多），再按 `multi-model-review` 的方式问每个评审代理的模型和推理强度。最终评审按下文 `multi-model-review` 一节的流程进行。
- 只有装了 herdr-core，并且 `multi-model-review` 和 `task-orchestrator` 在同一个技能目录里时，主代理才问评审方式（插件安装，或整体复制 `skills/*`，都满足）；否则用单模型，并在计划里说明原因。

`WORK` 和单模型 `REVIEW` 的运行位置按模型名决定：

| 模型 | 运行位置 |
| :--- | :--- |
| GPT 系列（名称含 `gpt`） | Codex，经 herdr-core 在独立终端里运行 |
| Gemini 系列（名称含 `gemini`） | Pi，经 herdr-core 在独立终端里运行 |
| Claude 系列 | 本地子代理 |
| 其他模型（如 DeepSeek、GLM） | 新开一个 Claude Code，经 herdr-core 在独立终端里运行，模型由 Claude Code 所连的网关提供 |

本地子代理在 Claude Code 里用 `Agent` 工具派发：Claude 模型按别名（`opus`、`sonnet`、`haiku`、`fable`）指定，并带上推理强度。`Agent` 工具指定不了其他模型，所以其他模型改由新开的 Claude Code 以 `--model` 运行。

经 herdr-core 的三条路线（Codex、Pi、新开的 Claude Code）的要求：

- 安装 [herdr-core](https://herdr.dev)（命令 `hc`）。每个代理跑在自己的终端里，可以用 `hc attach <名称>` 旁观或接手。主代理用 `skills/task-orchestrator/scripts/hc-wait.py` 等待结果，需要 Python 3。
- Codex 用 `-s workspace-write -a never` 在沙箱里运行，不会询问，但沙箱内没有网络。第一次在某个仓库派发时，Codex 会询问是否信任这个文件夹；主代理会把问题转给你，不会自己回答。
- Pi 自己没有沙箱和审批，必须装 pi-auto-mode 扩展（`pi install git:github.com/Shouyupedia/pi-auto-mode`），以 `--auto-mode auto` 运行：常规开发操作自动放行，高风险操作拦截。没装时主代理会请你换一个模型。Gemini 模型的名称用 `pi --list-models gemini` 列出的 `provider/id`。
- 新开的 Claude Code 以 `--permission-mode auto` 运行，并用 `--add-dir` 读写交换目录。它每次新会话都会问是否信任这个目录，主代理会转问你；想免掉这一问，在 `~/.cache/task-orchestrator/herdr` 里启动一次 Claude Code 并选信任。
- 提示词和报告放在 `~/.cache/task-orchestrator/herdr/` 下的临时目录里，编排结束后删除。

### multi-model-review：多模型评审

调用后，主代理先确定评审对象（默认是未提交的改动，也可以是提交范围、PR、指定文件或方案文档）和验收标准，然后依次询问：

1. 评审代理的数目，至少 2 个；回答 1 或不是整数时会重新询问。
2. 每个评审代理的模型和推理强度：先问完所有模型，再问完所有强度，每次提问不超过提问工具的上限（Claude Code 是 4 个问题），每个问题标明“评审代理 i/N”。有多个模型系列可选时，相邻评审代理的推荐选项来自不同的系列，也可以给两个评审代理选同一个模型。

所有评审代理都经 herdr-core 在独立终端里运行，按模型名分派：GPT 系列和 Codex 配置的模型用 Codex，Gemini 系列用 Pi，其他模型（包括 Claude）用新开的 Claude Code。没装 herdr-core 时无法评审，主代理一开始就会请你先安装。各路线的要求和上一节相同，区别如下：

- 交换目录在 `~/.cache/multi-model-review/` 下，评审结束后删除；你选择保留克隆时（见下文）除外。Claude Code 可能会问是否信任这个目录，想免掉这一问，在这个目录里启动一次 Claude Code 并选信任。
- 有验收命令时，主代理派发前自己跑一次并保存日志，评审代理只读日志，避免多个代理同时跑构建和测试而互相争用。
- 评审代理只读，只写自己的报告。主代理派发前后各算一次工作区指纹（当前提交、暂存区和工作区的 git 树哈希，含未跟踪文件和文件权限；计算时会往 `.git` 加无引用的对象，`git gc` 会清掉，暂存的内容不变）来核对，已改动的文件再被改写也能发现，并能列出变了哪些文件。
- 评审提交范围、分支或 PR 时，主代理先把基准和头部解析成提交哈希（只给分支名时，会在问评审代理数目时一并问你基准），再在交换目录里克隆一份干净的仓库，检出这个版本，验收和评审都在克隆里进行，你仓库里未提交的改动不会带进评审。评审 PR 时，PR 的头部和基准分支只拉进克隆，不拉进你的仓库。主代理在克隆里按这两个哈希生成 diff 文件给评审代理，因为评审代理在克隆里解析不了分支名，也用不了 `gh`。这类目标只评审不修复：在克隆里改的会在清理时丢掉，要修复请先检出分支，再对它评审。克隆的指纹有变化（改了文件或移动了提交）或算不出来时，主代理清理前会先问你。
- 指纹不覆盖被忽略的文件、子模块内部的改动和 Git 会规范化的换行符变化；指纹算不出来时（例如 `.git` 不可写），主代理会告诉你哪个工作区没有核对，并问你是否继续。
- 每轮评审写到新的报告文件，旧报告不会被当成新一轮的结论。
- 主代理逐条核实所有意见，不按提出意见的代理数量决定取舍，报告中列出确认、驳回和待定的意见及证据。
- 只要求评审时不改代码。请求里包含修复时，主代理修复确认的问题，重跑验收检查，再请原评审代理复查，每条意见最多两轮。评审代理已经清理掉时，用同样的模型重新开一次评审。

在 `task-orchestrator` 里选多模型评审时，最终评审也按本节进行，区别是：评审对象是这次编排的改动；评审代理的数目、模型和强度在编排开始时就已问好；确认的阻塞问题交给做改动的代理修复，不再问你修哪些；最后只出一份编排总结。

`scripts/hc-wait.py` 和 `task-orchestrator` 的同名脚本是同一份，以便单独安装其中一个技能；`bash tests/multi-model-review-sync.sh` 检查两份一致，并检查 `task-orchestrator` 引用的 `multi-model-review` 小节名都存在。

### pi

```bash
pi install git:github.com/Shouyupedia/spellbook
```

- 加 `-l` 只装到当前项目。`pi list` 查看已装的包，`pi remove <source>` 卸载。
- 根目录的 `package.json` 声明了 `skills/` 目录。
- 用了 `pi install` 就不要再往 `~/.agents/skills/` 复制；同名技能只保留先发现的那个。
- pi 不带子代理。没有安装提供子代理的扩展时，`task-orchestrator` 在 pi 里直接完成工作，并在最终总结里说明没有做独立评审。

### 显式触发 task-orchestrator 和 multi-model-review

`task-orchestrator` 和 `multi-model-review` 只在用户显式调用时加载，模型不会因为请求看起来合适就自己加载它们。下表以 `task-orchestrator` 为例，`multi-model-review` 把名称替换掉即可：

| 工具 | 禁止自动加载的设置 | 调用方式 |
| :--- | :--- | :--- |
| Claude Code | `SKILL.md` 前置元数据 `disable-model-invocation: true` | `/task-orchestrator`；插件安装时为 `/task-orchestrator:task-orchestrator` |
| Codex | `agents/openai.yaml` 的 `policy.allow_implicit_invocation: false` | `$task-orchestrator`，或在 `/skills` 里选择 |
| pi | `SKILL.md` 前置元数据 `disable-model-invocation: true` | `/skill:task-orchestrator` |
| opencode | 没有对应的元数据，只靠 `description` 里“仅显式调用”的说明 | 在消息里写明“用 task-orchestrator” |

在 `task-orchestrator` 里选多模型评审，也算显式调用 `multi-model-review`。禁止自动加载的设置会挡住模型自己加载技能，所以主代理直接读取它的 `SKILL.md`。

opencode 要再加一道保险时，在 `opencode.json` 里把这个技能设为加载前询问，模型每次尝试加载都需要你确认：

```json
{
  "$schema": "https://opencode.ai/config.json",
  "permission": {
    "skill": { "task-orchestrator": "ask", "multi-model-review": "ask" }
  }
}
```

## 运行要求

- `task-orchestrator` 用 `git status` 核对子代理改动的范围，不带脚本。不在 Git 仓库里时，改为核对子代理报告的文件列表。最终评审选多模型时，要求同 `multi-model-review`。
- `multi-model-review` 需要 herdr-core（`hc`）、Python 3，以及所选模型对应的 `codex`、`pi`（带 pi-auto-mode 扩展）或 `claude`；评审 PR 时还需要已登录的 `gh`。
- `docs-style` 的检查脚本需要 Python 3，只用标准库。系统里没有 `python` 命令时用 `python3`。
- `create-commit` 创建 PR 时需要 `gh`。

## 声明与致谢

`docs-style`、`design-guidelines`、`create-commit`、`conversation-style` 和 `multi-model-review` 参考了 [ZeroClover/Skills](https://github.com/ZeroClover/Skills)。
感谢作者分享这些技能。
