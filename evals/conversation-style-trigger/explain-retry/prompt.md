---
description: 请求把一段代码的逻辑解释清楚，应加载 conversation-style。
tags: [conversation-style, positive]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

用清楚易懂的话解释下面这段代码的重试逻辑：什么情况下会重试，每次等多久，什么时候放弃。读的人是刚入职的同事。

```python
import random
import time


def fetch_with_retry(fetch, attempts=5, base=0.5, cap=8.0):
    for attempt in range(attempts):
        try:
            return fetch()
        except TimeoutError:
            if attempt == attempts - 1:
                raise
            delay = min(cap, base * 2 ** attempt)
            time.sleep(delay * random.uniform(0.5, 1.0))
```
