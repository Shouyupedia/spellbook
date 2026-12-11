# 科研编程技能：按作者的风格写科学代码

本套件包含一个按需加载的技能 [science-coding](../skills/science-coding/SKILL.md) 和一份常驻规则 [AGENTS.md](AGENTS.md)，用于科学数据处理和画图代码。目标是让 agent 写出像作者自己写的脚本，而不是另起一套结构。

## 技能内容

| 任务 | 技能里的小节 | 它帮助你决定什么 |
| :--- | :--- | :--- |
| 指令很短，没说哪次实验、哪个阶段或哪种定义 | `Resolve the target` | 从同一项目里写入和读取该变量的脚本确认目标。有证据就直接做，有会改变结果的歧义才问。 |
| 编写或修改数据处理、诊断、画图脚本 | `Write like the author`，以及 `references/figures.md` 和 `references/ocean-atmosphere.md` | 脚本结构和循环的写法。画图前读图的默认样式，处理海洋和大气数据前读物理约束。 |
| 验证数值、修改文件读写、处理长任务 | `Verify the changed result`、`Preserve stage products, add no dumps` | 选一个能看出错误的真实切片或读回检查，区分下游需要的产物与临时文件。 |

## 风格依据

写法归纳自作者的 MATLAB 脚本（ROMS 前处理、诊断和画图），这些脚本不在本仓库内。技能里出现的 ROMS 脚本名只是例子；Python 部分是同一套习惯的对应写法，Fortran 只保留构建和验证规则。目标项目里做同一件事的脚本始终优先于技能里的默认值。

- **脚本平铺。** 开头集中写路径和参数，用 `%%`（Python 用 `# %%`）分节，可以逐节运行；不套类、配置层或命令行入口。
- **数据处理。** 网格读一次，按文件或时次循环，读取、计算和按名保存分开；下游脚本读取的文件名和变量名不改。
- **画图。** 一节一张图，沿用同组图的投影、色标、字体和导出方式；改标签或色标不重跑上游。
- **物理定义不随手改。** 优化循环不等于更换状态方程、阈值或平均方式。

## 配置和使用

技能在仓库根目录的 `skills/science-coding/` 下，安装方法见[根目录 README](../README.md)。本目录 `science-coding/` 是说明和规则模板，不是技能本身。

技能按需加载，需要搭配常驻的 `AGENTS.md`：面对简短指令时，由它拦住新建测试和乱存中间文件的习惯，并引导加载技能。把本目录的 `AGENTS.md` 放到目标项目根目录；已有规则文件时合并相关段落，不要覆盖。Codex、opencode 和 pi 直接读取项目根目录的 `AGENTS.md`；Claude Code 需要在 `CLAUDE.md` 中写一行 `@AGENTS.md`。

- 对话中的明确要求优先于这些规则。请求若明确要求新增测试、缓存、图件或中间文件，按要求交付。
- 用 `multi-agent-cowork` 处理科学代码时，派发前先读[科研代码的委派约定](../skills/science-coding/references/multi-agent-cowork.md)，并在每个代理的 prompt 里让它读取其中的科学规则块；代理读不到项目外的文件时，把这一块贴进 prompt。
