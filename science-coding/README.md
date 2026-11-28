# Science-Coding-Skills

专为 **物理海洋学与科学计算（Python / MATLAB / Fortran）** 打造的跨端 AI 编程规范与 Skills 套件。重点针对当前编程模型常见的两大痛点进行定向约束：

1. **模糊指令遵循差 / 盲目脑补范围**：不看现有网格与变量约定就开写，或顺手重构无关代码。
2. **无意义的 Checkpoint 与垃圾测试泛滥**：
   - 乱建 `*_v2.m`、`*_bak.f90` 代码副本与 `CHECKPOINT.md` / `PROGRESS.md` 过程汇报文档，每改两步就停顿汇报；
   - 在多步诊断中途乱存几个 GB 的中间 `.nc` / `.mat`（甚至在 MATLAB 中无参数调用 `save` 倾倒整个工作区）；
   - 为科研脚本编写冗长的 `pytest` / Mock 单元测试、忽略陆地 `NaN` 掩膜用纯随机数组假测，或给耦合的海洋模式 Fortran 模块硬写独立 Stub Driver 陷入编译死循环。

---

## 架构概览

采用 **「1 个常驻薄总闸 + 4 个按需正交 Skills」** 的跨端通用设计（遵循开放 `AGENTS.md` 与 `SKILL.md` 标准，无特定客户端私有字段绑定）：

| 组件 | 路径 | 核心职责 |
| :--- | :--- | :--- |
| **全局常驻总闸** | [AGENTS.md](./AGENTS.md) | 常驻上下文：中文沟通、零容忍禁令、技能路由、诚实汇报、与通用技能的冲突裁决 |
| **意图结晶器** | [skills/intent-crystallizer/SKILL.md](../skills/intent-crystallizer/SKILL.md) | 动笔前静默探查维度顺序/垂向符号/交错网格/掩膜约定，输出 ≤8 行微契约对齐边界 |
| **产物与落盘守卫** | [skills/artifact-checkpoint-guard/SKILL.md](../skills/artifact-checkpoint-guard/SKILL.md) | 严禁代码备份与汇报 Markdown；严控中间 `.nc/.mat` 落盘与 MATLAB 裸 `save`；长任务滚动单槽覆盖 |
| **精益物理验证** | [skills/lean-sci-verification/SKILL.md](../skills/lean-sci-verification/SKILL.md) | 零持久化垃圾测试；按 Python/MATLAB/Fortran 设定最小单步验证上限与三项物理常识快检 |
| **海洋学编码护栏** | [skills/ocean-code-idioms/SKILL.md](../skills/ocean-code-idioms/SKILL.md) | 扁平纯函数反 OOP 包装、陆地 `NaN` 掩膜与近岸梯度安全、球面度量加权、C-Grid 对齐、TEOS-10 与 Fortran/MATLAB 列主序铁律 |

---

## 与已有全局技能的分工

本套技能**不修改** `right-sized-work`、`task-orchestrator`，只做领域补充与冲突裁决：

| 场景 | 通用技能的默认做法 | 本套的裁决（科学代码适用） |
| :--- | :--- | :--- |
| 新增测试 | `right-sized-work`：小任务允许 0–2 个测试，修 bug 补 1 个回归测试 | 用户未明确要求时，一个测试文件都不新建；可以运行项目已有的测试 |
| 进度记录 | 允许放仓库外或 git-ignored 路径 | 只能放编排器的运行目录（在项目外）、agent 草稿目录或系统临时目录，项目目录内一律不放 |
| 多代理编排 | 不能假设子代理会加载本套技能 | 主代理把网格约定写进每个子代理 prompt 的 CONTEXT，把 `lean-sci-verification` 的 `references/orchestration.md` 里的 Science CONSTRAINTS 附加块贴在标准 CONSTRAINTS 块之后，BUDGET 写 `new tests: 0`（用户明确要求测试时，改为在 SCOPE 和 BUDGET 里列出允许新建的测试文件）；没有测试可跑时跳过 TESTING 阶段 |
| 通用规范（范围、防御式代码、可读性） | 由 `right-sized-work` 负责 | 本套不再重复，只补科学计算特有的写法（如 `np.nan_to_num`、`warning('off')`、物理定义被悄悄改动） |

---

## 安装

这 4 个技能在仓库根目录的 `skills/` 下，安装方法见[根目录 README](../README.md)。另外把 [AGENTS.md](./AGENTS.md) 放到科研项目根目录或工具的全局规则位置。Codex、opencode 和 pi 直接读取项目根目录的 `AGENTS.md`；Claude Code 需要在 `CLAUDE.md` 中写一行 `@AGENTS.md` 引用。

**为什么必须配 `AGENTS.md`？** Skills 是按需加载的；常驻的 `AGENTS.md` 才能在模型面对简短模糊指令时，第一时间拦住它新建 `test_*`、乱存中间文件的习惯，并引导它加载对应的 Skill。

---

## 日常配合建议

`AGENTS.md` 顶部写明了优先级：**你在对话中的明确要求覆盖所有禁令**。以下是常用的豁免说法：

- **遇到模糊大需求**：直接下发简短目标即可，`intent-crystallizer` 会让模型先自己去读 `ncdump` / 模块头并给出 8 行微契约，不再乱猜网格或乱改外围文件。
- **需要真正的单元测试时**：只需在指令中明确写出 **“请为该函数编写持久化单元测试”**，即可显式豁免 `lean-sci-verification` 的零测试文件禁令。
- **需要断点续算缓存时**：只需明确写出 **“请加断点续跑 checkpoint”**，`artifact-checkpoint-guard` 会按单槽滚动覆盖与隔离目录规范实现，避免塞满磁盘。
