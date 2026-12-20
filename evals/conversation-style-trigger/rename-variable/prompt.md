---
description: 只要改好的代码，不要摘要也不要解释，不应加载 conversation-style。
tags: [conversation-style, negative]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

把下面函数里的变量 `d` 改名为 `elapsed_days`，只给出改好的代码。

```python
from datetime import date


def days_since(start):
    d = (date.today() - start).days
    return max(d, 0)
```
