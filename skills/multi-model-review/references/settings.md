# Model, effort and harness

Read this before you ask the user for the model, reasoning effort and harness of a worker or a reviewer. `multi-agent-cowork` and `multi-model-review` each keep a copy of this file.

## Harness list

Run `python3 <skill-dir>/scripts/harnesses.py` before the first question. It prints the harness list: each installed tool with its executable, then one line per model with its ID and the efforts the tool lists for it. `magpie` holds the Magpie models that agy runs. If it exits with `1`, it printed why there is no list: tell the user and stop.

The first run asks the tools and saves the list to `$HOME/.cache/multi-model-review/harnesses.json`, which both skills share. Every later run prints the saved list and starts no tool, so the list can be out of date. Take the options from this list, and never run a tool's own listing command.

Fetch the list again with `python3 <skill-dir>/scripts/harnesses.py refresh` immediately when either condition holds:

- The list lacks the harness, the model or the effort of a selection, checked as "Model IDs" in [herdr.md](herdr.md) describes. Refresh before asking the user to revise the selection.
- A launch fails and the screen points at the harness, the model or the effort. Refresh before asking the user to revise the selection.

If the refreshed list still lacks the configuration, explain why and ask the user to revise only the affected selection, even for a saved set.

## Ask

Ask separately for the model, reasoning effort and harness. Skip only answers the user already gave. Never infer the harness from the model or copy settings from another role or reviewer.

- Model options: the session's model and candidates from the harness list. Claude Code has none there: offer an alias such as `sonnet` or `opus`. Allow a custom ID.
- Effort options: `high`, `low`, `medium`, `xhigh`, or another supported level.
- Harness options: offer only the harnesses in the list, explaining their permissions. If it holds only one, ask the user to confirm it. `scripts/launch.py` starts each harness with the policy below.

| Harness | Launch policy |
|---|---|
| `agy` | `--dangerously-skip-permissions` approves all tool requests |
| `claude` | Claude Code uses `--permission-mode auto` to review tool requests; relay any prompts to the user |
| `codex` | `--approve-for-me` routes approval requests to automatic review in the workspace-write sandbox |
| `pi` | Use Pi's own settings |

Use the selected harness's model ID (see "Model IDs" in [herdr.md](herdr.md)), and check every selection against the harness list. Never substitute a model, effort or harness yourself.

## Saved reviewer set

Read `$HOME/.config/multi-model-review/reviewers.json` before offering a saved set. It must be a JSON list of at least two reviewers, each with a nonempty model and effort and a supported harness: `{"model": "<model>", "effort": "<effort>", "harness": "<agy|claude|codex|pi>"}`. Ignore incomplete or invalid sets. Show every model, effort and harness in the option; reuse them only if the user picks it.

## Saved roles

Only `multi-agent-cowork` saves roles. Read `$HOME/.config/multi-agent-cowork/roles.json` before the first question. It must be a JSON object whose `work` and `review` each hold a model, effort and harness in the form of one saved reviewer. `review` is the string `multi-model` instead when that run chose a multi-model review: its reviewers are the saved reviewer set, which must then be valid too. Ignore an incomplete or invalid file. When the file is valid and the request names no settings, ask one question first: reuse the saved roles, shown with every model, effort and harness, or choose again. Once every selection is complete and checked, write both roles to the file, creating its directory first.
