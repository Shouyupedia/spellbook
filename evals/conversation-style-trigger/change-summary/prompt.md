---
description: 请求给一段简短的改动摘要，应加载 conversation-style。
tags: [conversation-style, positive]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

下面是我这次改动的 diff。给我一段简短的改动摘要，我要发给同事看。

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
