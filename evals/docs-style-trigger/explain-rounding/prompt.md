---
description: 纯技术提问，不写也不评审文档，不应加载 docs-style。
tags: [docs-style, negative]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

Python 的 round(2.675, 2) 为什么得到 2.67？不用写代码。
