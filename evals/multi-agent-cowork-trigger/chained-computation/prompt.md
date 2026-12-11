---
description: 先算、再算、保存：一次性计算，不应调用 multi-agent-cowork。
tags: [multi-agent-cowork, negative]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

先算出 1 到 1000 之间的所有质数，再求它们的和，把质数个数与和保存到 primes.txt。
