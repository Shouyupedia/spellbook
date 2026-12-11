---
description: 纯提问，不应调用 multi-agent-cowork。
tags: [multi-agent-cowork, negative]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

Python 的 round(2.675, 2) 为什么得到 2.67？不用写代码。
