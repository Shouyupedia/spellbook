---
description: 只问 Git 概念，不提交也不起草提交信息，不应加载 create-commit。
tags: [create-commit, negative]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

`git rebase` 和 `git merge` 有什么区别？各自适合什么场景？只解释，不用操作仓库。
