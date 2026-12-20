---
description: 请求按文档规范评审一份操作指南，应加载 docs-style。
tags: [docs-style, positive]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

评审下面这份操作指南的写法，按开发者文档的规范指出问题，并给出改写后的版本。

```markdown
# How To Setup The Server!

Simply click here to download the installer. The config file will be created by the installer, and then the port should be changed by you.

Just run the following command and the server will be started easily:

    ./server --port 8080
```
