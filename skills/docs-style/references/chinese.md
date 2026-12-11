# Documents in Chinese

Read this before drafting or reviewing a document written in Chinese. The ten rules in `SKILL.md` still apply; this reference covers how they carry over and what Chinese text needs beyond them. A project's own conventions come first: match the documents that sit beside the one you edit.

## How the ten rules carry over

| Rule | In Chinese |
| :--- | :--- |
| Reader as "you", active voice | Address the reader as 你, and make the actor the subject: "服务器更新数据库。" Use 您 only where the project already does. |
| Present tense | State what the software does without 将 or 会: "函数返回一个令牌。" Keep 会 for what follows the reader's action: "提交后，你会收到一封邮件。" |
| Sentence-case headings | Capitalization applies only to Latin words in the heading. Start a task heading with the verb: "创建 API 密钥". |
| Condition before action | "要启动服务器，运行 `npm start`。" "在**端口**字段中输入 `8080`。" |
| UI labels | Bold the label exactly as the interface shows it, in the interface's language: "在 **File** 菜单中选择 **New**。" |
| Technical elements | Code font and placeholders work the same way. |
| Serial comma | Join parallel items with 、 and put 和 or 或 before the last: "HTML、CSS 和 JavaScript". |
| Link text | Name the destination: "见[安装指南](https://example.com/install)。" Avoid link text such as 这里 or 点击此处. |
| Facts and boundaries | "名称最多 63 个字符。" |
| Inclusive terms | Use the neutral term in either language: `allowlist`, 允许列表, 主节点, 副本. |

## Punctuation

- Use full-width punctuation in Chinese sentences: ，。：；？！（）“”. Use half-width punctuation inside code, and inside a phrase or sentence that is entirely in English.
- Quote with “ ”, and with ‘ ’ inside a quotation.
- Put no space before or after full-width punctuation.
- End a list item with 。 when it is a sentence, and with nothing when it is a phrase. Keep one form within a list.
- End a heading without punctuation.

## Chinese beside Latin text

- Put one space between Chinese characters and Latin letters, digits, or a code span: "用 3 个评审代理", "安装 herdr-core", "运行 `make test` 后".
- Put no space between a link and the Chinese around it when the link text begins or ends with a Chinese character: "见[实测情况](https://example.com/status)。"
- Write quantities and measurements in Arabic digits: "3 个文件", "等待 9 分钟". Keep 一 where it means "a" rather than a count that matters: "一个终端", "一次".

## Terms

- Keep product names, commands, identifiers and file names in their original form. Never translate anything in code font.
- Use the settled Chinese term where one exists: 提交, 分支, 仓库, 评审. Keep the English term where a translation would be unfamiliar or ambiguous: API, PR, prompt.
- When a term may be new to the reader, give the original in parentheses at its first use: "快照（snapshot）".
- Use one term for one concept throughout the document, and the same term the project's other documents use.
- Write the prose in Chinese. An English word in a Chinese sentence is a term from the list above, never ordinary vocabulary.

## Sentences

- Use the verb directly: "检查配置" instead of "对配置进行检查", "安装前先备份" instead of "在进行安装之前需要先做备份".
- Prefer an active sentence that names the actor to one built on 被.
- Split a modifier that stacks several 的 into two sentences.
- Start each step of a procedure with its action, after any condition. Leave out 请 at the start of every step.
- Mark emphasis with bold. Italic Chinese characters are slanted by the renderer and hard to read.

## Linter

`scripts/lint_docs.py` checks English wording. On a Chinese document it still reports English phrases, generic English link text and half-width punctuation at the end of a heading, and it reports nothing about the points in this reference. Check them by reading the finished document.
