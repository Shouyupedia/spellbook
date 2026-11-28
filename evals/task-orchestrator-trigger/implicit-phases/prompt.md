---
description: 同一类任务但不写阶段，用来发现漏触发。
tags: [task-orchestrator, positive]
plugins: ["../../.."]
max_turns: 5
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
disallowed_tools: [Agent, TaskStop]
---

从零写一个 Python 包 invoicer：CSV 读取、多币种汇率换算、折扣规则、计价和命令行各占一个模块，金额用 Decimal，并配上 pytest 测试。
