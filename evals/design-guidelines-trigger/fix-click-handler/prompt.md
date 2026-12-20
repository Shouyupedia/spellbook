---
description: 页面脚本的逻辑错误，不涉及版面和可用性，不应加载 design-guidelines。
tags: [design-guidelines, negative]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

点“提交”按钮没有反应，找出原因并给出修改后的代码。

```html
<button id="submit">提交</button>
<script>
  document.getElementById('sumbit').addEventListener('click', () => {
    alert('已提交');
  });
</script>
```
