---
description: 普通 Web 接口的 Python 错误，不是科学代码，不应加载 science-coding。
tags: [science-coding, negative]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

下面这个 Flask 接口在不带 `limit` 参数时返回 500，修一下。

```python
from flask import Flask, jsonify, request

app = Flask(__name__)
ITEMS = [{"id": i} for i in range(100)]


@app.get("/items")
def list_items():
    limit = int(request.args.get("limit"))
    return jsonify(ITEMS[:limit])
```
