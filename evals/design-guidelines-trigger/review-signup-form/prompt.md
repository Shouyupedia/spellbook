---
description: 请求评审表单的版面和可用性，应加载 design-guidelines。
tags: [design-guidelines, positive]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

评审下面这个注册表单的版面和可用性，指出问题并给出修改建议。

```html
<form>
  <center><h3>Welcome!!! Please fill in ALL of the following fields to continue</h3></center>
  <input type="text" placeholder="Name"> <input type="text" placeholder="E-mail">
  <input type="password" placeholder="Password"><br>
  <input type="text" placeholder="Phone (required, digits only, no spaces)">
  <br><br><br>
  <a href="#" style="color:#999;font-size:11px">submit</a>
  <button type="reset" style="font-size:20px;background:red;color:white">RESET</button>
</form>
```
