---
description: 单个小修复，不应调用 multi-agent-cowork。
tags: [multi-agent-cowork, negative]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

下面这个函数把 'Hello hello' 算成了两个不同的词，修一下。

```python
import re
from collections import Counter

WORD = re.compile(r"[A-Za-z']+")


def word_freq(text):
    """Count how often each word occurs, ignoring case."""
    return Counter(WORD.findall(text))
```
