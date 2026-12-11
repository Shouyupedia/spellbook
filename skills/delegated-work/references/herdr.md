# Workers through herdr-core

Read this before the first dispatch: every worker runs through herdr-core. It belongs to "Flow" in `SKILL.md`.

herdr-core (`hc`) runs each worker as an interactive agent in its own terminal: a Gemini model in agy, every other model in Pi. The user can watch or take over any worker with `hc attach <name>`. Workers write their reports to files because their screens are not reliable to parse.

## Dispatch

1. Once per run, create an exchange directory for prompts and reports:
   `mkdir -p "$HOME/.cache/delegated-work/herdr" && mktemp -d "$HOME/.cache/delegated-work/herdr/run.XXXXXX"`.
2. Pick a worker name that no worker in this run has used and no live terminal has (`hc ls`): 1-32 characters of `a-z 0-9 - _`, such as `work-1` or `review-1`. A fresh launch never reuses an earlier worker's name, so it never inherits that worker's reports. Write the skeleton ("Prompt format" in `SKILL.md`) to `<dir>/<name>.prompt.md`, with these two lines first in `CONTEXT`:
   - `Read <skill-dir>/references/<work|review>.md first and follow it.`
   - `Write your report to <dir>/<name>.r1.md, then reply with only that path.`
3. Have the `PROMPT` worker write the code context to `<dir>/<name>.context.md` (see "Prompt worker"). Once its report lists no issue, append the file to the prompt without reading it: `cat <dir>/<name>.context.md >> <dir>/<name>.prompt.md`.
4. Record the gate snapshot ("Flow" in `SKILL.md`), then launch the worker with the task line as its first message. Use the exact model ID (see "Model IDs"), and pass the chosen effort as given. Pass your own `PATH` with `env PATH="$PATH"`: hc terminals get the environment the hc core captured when it started, which can lack tools from your shell setup. For example, Pi fails at once on an older system Node.

   ```sh
   # agy, for a Gemini model. It approves every tool request without asking.
   hc run --bg --no-notify --name <name> --cwd <repo-root> -- env PATH="$PATH" \
     agy --model <model> --effort <effort> --dangerously-skip-permissions \
     --add-dir "$HOME/.cache/delegated-work/herdr" \
     -i "Read <dir>/<name>.prompt.md and do the task in it."

   # Pi, for every other model. It has no sandbox or approvals: every action runs without asking.
   hc run --bg --no-notify --name <name> --cwd <repo-root> -- env PATH="$PATH" \
     pi --model <model> --thinking <effort> \
     "Read <dir>/<name>.prompt.md and do the task in it."
   ```
5. Wait with `python3 <skill-dir>/scripts/hc-wait.py <name> 0`. It waits up to nine minutes, prints one JSON line with the worker's `status`, `msg` and `turn`, and exits with:
   - `0`: the turn finished. Read this round's report, `<dir>/<name>.r<round>.md`; if it is missing, read the screen with `hc read <name> --lines 80` and send one reminder with `hc send`. A reminder keeps the round's report path and does not start a new round. A report from an earlier round never counts for a later one.
   - `2`: blocked. See "Blocked workers".
   - `3`: error, or the program exited. Read the screen, then fix the cause and launch again, or ask the user for another model.
   - `4`: still working. Run the same command again. If it printed `"status": "idle"`, the worker is not working: read the screen first. agy shows a request error, such as a disabled account or a spent quota, this way.
   - `5`: no status and no progress. Read the screen: usually a question (see "Blocked workers").

   Keep the `turn` each wait prints: the next wait on that worker passes it.
6. Gate the result as in "Flow" in `SKILL.md`.

For parallel workers, write every skeleton of the wave, have the `PROMPT` worker write all their code contexts in one request, record one snapshot for the wave, launch each with its own name and the same model and effort as the rest of the wave, then wait on each in turn. A worker that has already finished returns at once.

## Prompt worker

One `PROMPT` worker writes the code context of every fresh `WORK` and `REVIEW` worker in the run, so that the code it reads stays out of your context.

- Launch it with the first skeleton that needs one, under a name of its own such as `prompt-1`, with this first message in place of the task line: `Read <skill-dir>/references/prompt.md and follow it. Write the code context for <dir>/<name>.prompt.md to <dir>/<name>.context.md. Write your report to <dir>/<prompt-name>.r1.md, then reply with only that path.`
- By default it runs in your own harness, on the model and effort `session-model.py` printed ("Choose models" in `SKILL.md`), passed as printed and quoted, since a Claude Code model ID can hold brackets (`'group/code[1m]'`). For `pi`, use the Pi command in "Dispatch". For the other two:

  ```sh
  # claude: Claude Code in auto mode. --add-dir takes several values,
  # so the -- before the first message keeps it from being read as a directory.
  hc run --bg --no-notify --name <prompt-name> --cwd <repo-root> -- env PATH="$PATH" \
    claude --model '<model>' --effort <effort> --permission-mode auto \
    --add-dir "$HOME/.cache/delegated-work/herdr" -- "<first message>"

  # codex: Codex in its sandbox. It needs --no-daemon, or its commands run outside hc.
  hc run --bg --no-notify --name <prompt-name> --cwd <repo-root> -- env PATH="$PATH" \
    codex --no-daemon -m '<model>' -c model_reasoning_effort=<effort> \
    -s workspace-write -a never --add-dir "$HOME/.cache/delegated-work/herdr" "<first message>"
  ```

  When the user picked another model for it, launch it like any worker in "Dispatch".
- Both can stop on folder-trust questions before the first message, which the wait reports as exit `2` or `5`. Codex asks once per repository, with "Trust and continue" first (`hc keys <prompt-name> enter`). Claude Code asks about a repository it has not trusted, then about the exchange directory, each with the cursor on "No, exit" (`hc keys <prompt-name> down enter` trusts it). Relay each question and wait again as "Blocked workers" describes. Confirm the model and effort on its banner or status line with `hc read <prompt-name>`.
- For each later skeleton, continue the same worker: `hc send <prompt-name> "Write the code context for <dir>/<name>.prompt.md to <dir>/<name>.context.md. Write your report to <dir>/<prompt-name>.r<round>.md, then reply with only its path."` Name every skeleton of a parallel wave in one request.
- Record the gate snapshot before each request and gate it after, as in "Flow" in `SKILL.md`: it must leave the repository unchanged.
- Wait and read its report as in "Dispatch", and after a later request as in "Fix rounds", passing the `turn` the previous wait printed. Read only the report, never the context file. On `STATUS: blocked` or an `ISSUES` entry, correct the skeleton, or ask the user when the issue reopens a decision, then ask for the context again in a new round.
- If its terminal is gone, or you lost track of it after compaction, launch a fresh one under a new name.

## Model IDs

For agy, the name from `agy models` without its effort suffix (`gemini-4-neon` for `gemini-4-neon-high`), with the effort passed through `--effort`; for Pi, the `provider/id` from `pi --list-models <name>`.

## Blocked workers

A worker that needs a person shows a question on its screen. `msg` in the wait output gives it in short form, and `hc read <name>` shows it in full with its options.

- **Folder trust**: agy asks once per folder before it starts the task, and the wait reports it as blocked (exit `2`, `msg` `Trust this folder?`). The answer is the user's decision. Ask them; if they agree, check the screen for which option the cursor is on and pick the trusting one. The cursor starts on "Yes, I trust this folder" (`hc keys <name> enter`). The user can stop this question for a repository by starting agy there once and trusting it.

A question can also appear while a worker sits idle between rounds. Then `hc send` refuses with `blocked`: read the screen and relay the question the same way.

Never answer a question yourself, and never use `hc send --force` to get past one. After the answer:

- If a wait reported the question (exit `2` or `5`), the worker still has its task: run `hc-wait.py <name> <turn>` with the `turn` that wait printed. An agent counts a new turn each time it stops working, including when it blocks.
- If your `hc send` was refused instead, the worker was idle and has no task yet: send the request again; do not wait first, because an idle worker starts no new turn on its own.

## Fix rounds

Continue the same worker instead of launching a new one. Record the gate snapshot first. Each round writes a new report file, so a worker that finishes without writing leaves no report that could pass for the new round:
`hc send <name> "<findings or re-check request>. Write your report to <dir>/<name>.r<round>.md, then reply with only its path."`
Then wait with `hc-wait.py <name> <turn>`, passing the `turn` the previous wait printed.

## Cleanup

When no fix round remains, and before the final summary, run `hc kill <name>` and then `hc rm <name>` for every worker you started, and delete `<dir>`. Leave other terminals alone. Never stop or restart the hc core: every terminal of the user runs on it.

## Requirements and limits

- agy runs with `--dangerously-skip-permissions`, so it approves every tool request itself. `--add-dir` adds the exchange directory to its workspace, and `-i` sends the task line as the first message of an interactive session.
- Every harness can write the repository, a `REVIEW` or `PROMPT` worker included. Their rules in `references/review.md` and `references/prompt.md` forbid that, and the snapshot gate under "Flow" in `SKILL.md` catches it, except in files matched by `.gitignore`.
- Pi accepts the efforts `off`, `minimal`, `low`, `medium`, `high`, `xhigh` and `max`. agy accepts the efforts `agy models` lists for the model, such as `low`, `medium` and `high` for `gemini-4-carbon`. If a worker exits at launch (exit `3`) and its screen points at the effort, tell the user and ask for another.
- To confirm which model and effort a worker used, read its banner or status line with `hc read <name>`. Never take a model's own statement about what it is as evidence.
