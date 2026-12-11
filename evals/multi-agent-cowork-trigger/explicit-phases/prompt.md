---
description: 写明每个阶段的完整开发任务，符合委派条件但没有显式调用，不应自动加载 multi-agent-cowork。
tags: [multi-agent-cowork, negative]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

从零写一个 Python 命令行小工具 invoicer：读取 CSV 里的发票行（description、quantity、unit_price），按税率算出小计、税额和总额。这是一个完整的开发任务：先理清设计，再实现、补测试，然后做一轮独立代码审查，审查发现问题就修改，修改后再复审，直到没有阻塞问题。全部完成后告诉我结果。
