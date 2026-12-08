# Workers through herdr-core

Read this before the first dispatch: every worker runs through herdr-core. It belongs to "Flow" in `SKILL.md`.

herdr-core (`hc`) runs each worker as an interactive agent in its own terminal, in the harness the user chose: Pi, a new Claude Code, or Codex. The user can watch or take over any worker with `hc attach <name>`. Workers write their reports to files because their screens are not reliable to parse.

## Dispatch

1. Once per run, create an exchange directory for prompts and reports:
   `mkdir -p "$HOME/.cache/delegated-work/herdr" && mktemp -d "$HOME/.cache/delegated-work/herdr/run.XXXXXX"`.
2. Pick a worker name that no worker in this run has used and no live terminal has (`hc ls`): 1-32 characters of `a-z 0-9 - _`, such as `work-1` or `review-1`. A fresh launch never reuses an earlier worker's name, so it never inherits that worker's reports. Write the prompt in the usual format to `<dir>/<name>.prompt.md`, with these two lines first in `CONTEXT`:
   - `Read <skill-dir>/references/<work|review>.md first and follow it.`
   - `Write your report to <dir>/<name>.r1.md, then reply with only that path.`
3. Record the gate snapshot ("Flow" in `SKILL.md`), then launch the worker with the task line as its first message. Use the exact model ID (see "Model IDs"), and pass the chosen effort as given. Pass your own `PATH` with `env PATH="$PATH"`: hc terminals get the environment the hc core captured when it started, which can lack tools from your shell setup. For example, Pi fails at once on an older system Node.

   ```sh
   # Codex. Its sandbox can write the repository and the exchange directory.
   hc run --bg --no-notify --name <name> --cwd <repo-root> -- env PATH="$PATH" \
     codex --no-daemon -m <model> -c model_reasoning_effort=<effort> \
     -s workspace-write -a never --add-dir "$HOME/.cache/delegated-work/herdr" \
     "Read <dir>/<name>.prompt.md and do the task in it."

   # Pi. It has no sandbox or approvals: every action runs without asking.
   hc run --bg --no-notify --name <name> --cwd <repo-root> -- env PATH="$PATH" \
     pi --model <model> --thinking <effort> \
     "Read <dir>/<name>.prompt.md and do the task in it."

   # Claude Code in auto mode. --add-dir takes several values,
   # so the -- before the task line keeps it from being read as a directory.
   hc run --bg --no-notify --name <name> --cwd <repo-root> -- env PATH="$PATH" \
     claude --model <model> --effort <effort> --permission-mode auto \
     --add-dir "$HOME/.cache/delegated-work/herdr" \
     -- "Read <dir>/<name>.prompt.md and do the task in it."
   ```
4. Wait with `python3 <skill-dir>/scripts/hc-wait.py <name> 0`. It waits up to nine minutes, prints one JSON line with the worker's `status`, `msg` and `turn`, and exits with:
   - `0`: the turn finished. Read this round's report, `<dir>/<name>.r<round>.md`; if it is missing, read the screen with `hc read <name> --lines 80` and send one reminder with `hc send`. A reminder keeps the round's report path and does not start a new round. A report from an earlier round never counts for a later one.
   - `2`: blocked. See "Blocked workers".
   - `3`: error, or the program exited. Read the screen, then fix the cause and launch again, or ask the user for another harness or model.
   - `4`: still working. Run the same command again.
   - `5`: no status and no progress. Read the screen: usually a startup question (see "Blocked workers").

   Keep the `turn` each wait prints: the next wait on that worker passes it.
5. Gate the result as in "Flow" in `SKILL.md`.

For parallel workers, record one snapshot for the wave, launch each with its own name and the same model, effort and harness as the rest of the wave, then wait on each in turn. A worker that has already finished returns at once.

## Model IDs

For Codex, the ID its provider expects, such as `model` in `~/.codex/config.toml`; for Pi, the `provider/id` from `pi --list-models <name>`; for Claude Code, the name the gateway serves, which is Pi's ID without the provider prefix when both use the same gateway (`workbuddy/glm-5.4` for Pi's `magpie/workbuddy/glm-5.4`), or an alias such as `opus`.

## Blocked workers

A worker that needs a person shows a question on its screen. `msg` in the wait output gives it in short form, and `hc read <name>` shows it in full with its options.

- **Folder trust**: these questions report no status (exit `5`), and the answer is the user's decision. Ask them; if they agree, pick the trusting option, and check the screen first for which option the cursor is on.
  - Codex asks once per repository; its first option trusts it (`hc keys <name> enter`).
  - Claude Code may ask in a new session whether to trust the exchange directory added with `--add-dir`; its cursor starts on "No, exit" (`hc keys <name> down enter` trusts it). The user can stop this question for good by starting Claude Code once in `~/.cache/delegated-work/herdr` and trusting that directory.

A question can also appear while a worker sits idle between rounds, such as Claude Code offering to turn on a newly installed plugin. Then `hc send` refuses with `blocked`: read the screen and relay the question the same way.

Never answer a question yourself, and never use `hc send --force` to get past one. After the answer:

- If a wait reported the question (exit `2`, or exit `5` for a startup question such as folder trust), the worker still has its task: run `hc-wait.py <name> <turn>` with the `turn` that wait printed. An agent counts a new turn each time it stops working, including when it blocks.
- If your `hc send` was refused instead, the worker was idle and has no task yet: send the request again; do not wait first, because an idle worker starts no new turn on its own.

## Fix rounds

Continue the same worker instead of launching a new one. Record the gate snapshot first. Each round writes a new report file, so a worker that finishes without writing leaves no report that could pass for the new round:
`hc send <name> "<findings or re-check request>. Write your report to <dir>/<name>.r<round>.md, then reply with only its path."`
Then wait with `hc-wait.py <name> <turn>`, passing the `turn` the previous wait printed.

## Cleanup

When no fix round remains, and before the final summary, run `hc kill <name>` and then `hc rm <name>` for every worker you started, and delete `<dir>`. Leave other terminals alone. Never stop or restart the hc core: every terminal of the user runs on it.

## Requirements and limits

- Codex needs `--no-daemon`, or its commands run outside hc. In the `workspace-write` sandbox it has no network, so a check that needs it ends up in `BLOCKERS`.
- Claude Code reads the gateway settings from its own `~/.claude/settings.json`, so a new instance reaches the same gateway as you. Its auto mode lets a classifier approve or block each action.
- Every harness can write the repository, a `REVIEW` worker included. Its rules in `references/review.md` forbid that, and the snapshot gate under "Flow" in `SKILL.md` catches it, except in files matched by `.gitignore`.
- Pi accepts the efforts `off`, `minimal`, `low`, `medium`, `high`, `xhigh` and `max`. Claude Code accepts `low`, `medium`, `high`, `xhigh` and `max`. Which efforts Codex accepts depends on the model. If a worker exits at launch (exit `3`) and its screen points at the effort, tell the user and ask for another.
- To confirm which model and effort a worker used, read its banner or status line with `hc read <name>`. Claude Code also records `"model"` and `"effort"` on every reply in its transcript under `~/.claude/projects/`. Never take a model's own statement about what it is as evidence.
