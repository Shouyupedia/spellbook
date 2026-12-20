---
description: 请求根据暂存区的 diff 起草提交信息，应加载 create-commit。
tags: [create-commit, positive]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

下面是 `git diff --cached` 的输出，帮我起草这次提交的提交信息。

```diff
diff --git a/wordfreq/cli.py b/wordfreq/cli.py
index 3f2a1b4..9c0d7e2 100644
--- a/wordfreq/cli.py
+++ b/wordfreq/cli.py
@@ -12,5 +12,6 @@ WORD = re.compile(r"[A-Za-z']+")
 def word_freq(text, ignore_case=False):
     """Count how often each word occurs."""
-    return Counter(WORD.findall(text))
+    words = WORD.findall(text.lower() if ignore_case else text)
+    return Counter(words)
```
