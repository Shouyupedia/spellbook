---
description: 请求给命令行工具写 README，应加载 docs-style。
tags: [docs-style, positive]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

给下面这个命令行工具写一份 README.md，包含安装、用法和常见问题。当前目录是空的，直接在回复里给出全文。

```text
wordfreq 0.3.0：统计文本文件里的词频

用法: wordfreq [选项] <文件>...
  -n, --top <N>       只输出出现次数最多的 N 个词（默认 20）
  -i, --ignore-case   统计时忽略大小写
      --json          以 JSON 输出
安装: pip install wordfreq-cli（需要 Python 3.9 或更高版本）
```
