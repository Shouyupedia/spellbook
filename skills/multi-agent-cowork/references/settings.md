# Model, effort and harness

Read this before you ask the user for the model, reasoning effort and harness of a worker or a reviewer. `multi-agent-cowork` and `multi-model-review` each keep a copy of this file.

## Ask

Ask separately for the model, reasoning effort and harness. Skip only answers the user already gave. Never infer the harness from the model or copy settings from another role or reviewer.

- Model options: the session's model and candidates from installed tools (`agy models`, Claude Code's `/model` picker or aliases such as `sonnet` and `opus`, `codex debug models`, `pi --list-models`). Allow a custom ID. For Magpie models in agy, list candidates with `magpie agy run models` (see "Model IDs" in [herdr.md](herdr.md)).
- Effort options: `high`, `low`, `medium`, `xhigh`, or another supported level.
- Harness options: offer installed tools only, explaining their permissions. If only one is installed, ask the user to confirm it.

| Harness | Launch policy |
|---|---|
| `agy` | `--dangerously-skip-permissions` approves all tool requests |
| `claude` | Claude Code uses `--permission-mode auto` to review tool requests; relay any prompts to the user |
| `codex` | `--approve-for-me` routes approval requests to automatic review in the workspace-write sandbox |
| `pi` | Use Pi's own settings |

Use the selected harness's model ID (see "Model IDs" in [herdr.md](herdr.md)). If a tool is missing or a combination is unsupported, explain why and ask the user to revise only the affected selection, even for a saved set. Never substitute a model, effort or harness yourself.

## Saved reviewer set

Read `$HOME/.config/multi-model-review/reviewers.json` before offering a saved set. It must be a JSON list of at least two reviewers, each with a nonempty model and effort and a supported harness: `{"model": "<model>", "effort": "<effort>", "harness": "<agy|claude|codex|pi>"}`. Ignore incomplete or invalid sets. Show every model, effort and harness in the option; reuse them only if the user picks it.

## Saved roles

Only `multi-agent-cowork` saves roles. Read `$HOME/.config/multi-agent-cowork/roles.json` before the first question. It must be a JSON object whose `prompt`, `work` and `review` each hold a model, effort and harness in the form of one saved reviewer. `review` is the string `multi-model` instead when that run chose a multi-model review: its reviewers are the saved reviewer set, which must then be valid too. Ignore an incomplete or invalid file. When the file is valid and the request names no settings, ask one question first: reuse the saved roles, shown with every model, effort and harness, or choose again. Once every selection is complete and checked, write the three roles to the file, creating its directory first.
