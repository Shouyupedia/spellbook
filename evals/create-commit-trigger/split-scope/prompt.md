---
description: 请求决定提交范围并起草提交信息，应加载 create-commit。
tags: [create-commit, positive]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

我的工作区里有两处还没提交的改动：一处修了 `wordfreq/cli.py` 里忽略大小写不生效的问题，另一处只是改了 README.md 里的错别字。帮我决定合成一个提交还是拆成两个，并起草提交信息。
