---
name: docs-style
description: "Use to write, review, or lint developer Markdown in Google style, including READMEs, how-tos, tutorials, API/CLI references, and troubleshooting guides."
---

# Docs style

Write clear, direct, and friendly developer documentation so that readers can act on it the first time they read it.

Unless asked otherwise, write new documents in Simplified Chinese and keep an existing document's language when editing it. Apply this style in whatever language the document uses. Rules tied to English grammar (contractions, capitalization, spelling) apply to English text. For a document in Chinese, read [references/chinese.md](references/chinese.md) before drafting or reviewing it. Lead with the preferred wording and desired behavior; mention earlier wording only when an exact identifier, diagnosis, or quoted source requires it.

## Decision order

When guidelines differ:

1. Follow the user's request and the project's established terminology and style.
2. Choose the wording that best serves the document's readers, format, and accessibility needs.
3. Apply the [Google developer documentation style guide](https://developers.google.com/style).
4. Keep the chosen style consistent across the document.

## Ten rules that cover most cases

1. **Talk to the reader as "you", in active voice.** Make the actor the subject: "The server updates the database." "You can export the report."
2. **Write in present tense.** "The function returns a token."
3. **Use sentence case for headings.** Capitalize the first word and proper nouns. Start task headings with a bare-infinitive verb: "Create an API key".
4. **Put the condition or location before the action.** "In the **Port** field, enter `8080`." "To start the server, run `npm start`."
5. **Bold UI labels and make navigation sequences accessible.** Use one bold span with accessible separators, or spell out transitions: "In the **File** menu, select **New**, and then select **Document**."
6. **Format technical elements consistently.** Use code font for filenames, paths, commands, flags, variables, HTTP methods, and status codes: `config.yaml`, `--verbose`, `GET`, `200 OK`. Format replaceable inline values as *`PLACEHOLDER_NAME`*.
7. **Use the serial comma.** "HTML, CSS, and JavaScript."
8. **Make link text name the destination.** "See the [Cloud SDK installation guide](https://example.com/sdk)."
9. **State facts, capabilities, and boundaries.** "Handles 50,000 requests per second." "Names can contain up to 63 characters."
10. **Use inclusive terms and singular *they*.** `allowlist`, `denylist`, `primary`, `replica`.

## Workflow

- **Write a new document**:
  1. Pick the matching template when its structure fits: [assets/task-procedure.md](assets/task-procedure.md) (how-to), [assets/concept-guide.md](assets/concept-guide.md) (concept), [assets/tutorial-quickstart.md](assets/tutorial-quickstart.md) (tutorial), [assets/api-reference.md](assets/api-reference.md) (API/CLI reference), or [assets/troubleshooting-guide.md](assets/troubleshooting-guide.md) (troubleshooting).
  2. Draft with the ten rules, reading the relevant topic reference before writing format-specific details.
  3. Run `scripts/lint_docs.py` (see "Linter" below), judge every finding in context, and read the finished doc once from the reader's perspective.
- **Review or refactor an existing document** (when the user asked only for a review, report each finding with its location and suggested wording instead of editing the file):
  1. Run `scripts/lint_docs.py` to collect candidate edits.
  2. Turn multi-step paragraphs into numbered lists under task-oriented headings.
  3. Make the actor the subject, address the reader as "you", and move conditions ahead of actions.
  4. Name link targets explicitly, format technical elements consistently, bold UI labels, and confirm code samples work as written.

## References

| Topic | File | Contents |
| :--- | :--- | :--- |
| Voice and tone | [references/voice-and-tone.md](references/voice-and-tone.md) | Person, voice, tense, recommendations, contractions, current features, factual tone, global audience |
| Formatting and structure | [references/formatting-and-structure.md](references/formatting-and-structure.md) | Headings, lists, procedures, tables, notices, numbers, dates, paragraphs, cross-references |
| Code and APIs | [references/code-and-apis.md](references/code-and-apis.md) | Inline code, code blocks, command lines, placeholders, example values, reference descriptions |
| UI and interaction | [references/ui-and-interaction.md](references/ui-and-interaction.md) | UI labels, accessible menu paths, interaction verbs, element context, keyboard input |
| Inclusive and accessible | [references/inclusive-and-accessible.md](references/inclusive-and-accessible.md) | Terminology, pronouns, links, images, tables, color, keyboard access |
| Word list and punctuation | [references/word-list-and-terminology.md](references/word-list-and-terminology.md) | Word choices, spelling, hyphenation, abbreviations, punctuation |
| Documents in Chinese | [references/chinese.md](references/chinese.md) | How the ten rules carry over, full-width punctuation, spacing beside Latin text, terms, sentence patterns |

## Linter

`scripts/lint_docs.py` checks the English wording of Markdown prose (skipping YAML frontmatter, fenced and inline code, and link destinations) for filler adverbs, hype, time-bound words, terminology, generic link text, Latin abbreviations, and heading punctuation:

```bash
python3 /absolute/path/to/docs-style/scripts/lint_docs.py PATH    # pass --help for --json, --strict, --ignore-rules
```

Exits `1` on errors (or warnings under `--strict`). Treat every finding as a review prompt—references and document context determine the final wording.
