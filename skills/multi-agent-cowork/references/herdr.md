# Workers through herdr-core

Read this before the first dispatch: every worker runs through herdr-core. It belongs to "Flow" in `SKILL.md`.

herdr-core (`hc`) runs each worker as an interactive agent in its own terminal, using the harness the user chose for that worker. The user can watch or take over any worker with `hc attach <name>`. Workers write their reports to files because their screens are not reliable to parse.

## Dispatch

1. Once per run, create an exchange directory for prompts and reports:
   `mkdir -p "$HOME/.cache/multi-agent-cowork/herdr" && mktemp -d "$HOME/.cache/multi-agent-cowork/herdr/run.XXXXXX"`. It is `<dir>` below, and its last path component is `<run>`: every worker carries the label `run=<run>`. Start the state file (see "Run state").
2. Pick a worker name that no worker in this run has used and no live terminal has (`hc ls`): 1-32 characters of `a-z 0-9 - _`, such as `work-1` or `review-1`. A fresh launch never reuses an earlier worker's name, so it never inherits that worker's reports. Write the skeleton ("Prompt format" in `SKILL.md`) to `<dir>/<name>.prompt.md`, with these two lines first in `CONTEXT`:
   - `Read <skill-dir>/references/<work|review>.md first and follow it.`
   - `Write your report to <dir>/<name>.r1.md, then reply with only that path.`

   Where the user approved the run's outside paths ("Check tools and paths first" in `SKILL.md`), add a third line: `The user approved reading <skill-dir> and reading and writing <dir> for this task.`
3. Have the `PROMPT` worker write the code context to `<dir>/<name>.context.md` (see "Prompt worker"). Once its report leaves no issue open, append the file to the prompt once, without reading it: `printf '\n' >> <dir>/<name>.prompt.md && cat <dir>/<name>.context.md >> <dir>/<name>.prompt.md`. `grep -c '^CODE CONTEXT:' <dir>/<name>.prompt.md` prints `0` until the context is appended.
4. Record the gate snapshot ("Flow" in `SKILL.md`), then launch the worker with the task line as its first message. Run only the command for the selected harness. Use the exact model ID (see "Model IDs"), and pass the chosen effort as given. Pass your own `PATH` with `env PATH="$PATH"`: hc terminals get the environment the hc core captured when it started, which can lack tools from your shell setup. For example, Pi fails at once on an older system Node.

   ```sh
   # agy with a built-in model. It approves every tool request without asking.
   hc run --bg --no-notify --name <name> --label run=<run> --cwd <repo-root> -- env PATH="$PATH" \
     agy --model <model> --effort <effort> --dangerously-skip-permissions \
     --add-dir "$HOME/.cache/multi-agent-cowork/herdr" \
     -i "Read <dir>/<name>.prompt.md and do the task in it."

   # agy with a Magpie model. Use the full ID from "Model IDs".
   hc run --bg --no-notify --name <name> --label run=<run> --cwd <repo-root> -- env PATH="$PATH" \
     "$magpie" agy run --model <magpie-id> --dangerously-skip-permissions \
     --add-dir "$HOME/.cache/multi-agent-cowork/herdr" \
     -i "Read <dir>/<name>.prompt.md and do the task in it."

   # Claude Code. End the --add-dir list before the first message.
   hc run --bg --no-notify --name <name> --label run=<run> --cwd <repo-root> -- env PATH="$PATH" \
     claude --model <model> --effort <effort> --permission-mode auto \
     --add-dir "<dir>" -- \
     "Read <dir>/<name>.prompt.md and do the task in it."

   # Codex. Keep the interactive session in hc and allow it to write reports.
   hc run --bg --no-notify --name <name> --label run=<run> --cwd <repo-root> -- env PATH="$PATH" \
     codex --no-daemon --model <model> -c model_reasoning_effort=<effort> \
     --approve-for-me --add-dir "<dir>" \
     "Read <dir>/<name>.prompt.md and do the task in it."

   # Pi.
   hc run --bg --no-notify --name <name> --label run=<run> --cwd <repo-root> -- env PATH="$PATH" \
     pi --model <model> --thinking <effort> \
     "Read <dir>/<name>.prompt.md and do the task in it."
   ```
5. Wait with `python3 <skill-dir>/scripts/hc-wait.py <name> 0`. It waits up to nine minutes, prints one JSON line with the worker's `status`, `msg` and `turn`, and exits with:
   - `0`: the turn finished. Read this round's report, `<dir>/<name>.r<round>.md`; if it is missing, read the screen with `hc read <name> --lines 80` and send one reminder with `hc send`. A reminder keeps the round's report path and does not start a new round. A report from an earlier round never counts for a later one.
   - `2`: blocked. See "Blocked workers".
   - `3`: error, or the program exited. Read the screen. If it points at the harness, model or effort, fetch the harness list again ("Harness list" in [settings.md](settings.md)) and ask the user to revise the affected selection. Otherwise fix the cause and launch again. When hc gave no state for the worker, `msg` says why.
   - `4`: still working. Run the same command again. If it printed `"status": "idle"`, the worker is not working: read the screen first. agy shows a request error, such as a disabled account or a spent quota, this way.
   - `5`: no status and no progress. Read the screen: usually a question (see "Blocked workers").

   Keep the `turn` each wait prints, in the state file too: the next wait on that worker passes it.

   Give the tool call that runs a wait a timeout of at least ten minutes. A command tool that stops sooner, as some hosts' do by default, kills the wait before it prints its result. Where the tool cannot run that long, set `HC_WAIT_LIMIT_S` to a number of seconds below its limit, in front of the command: the wait then exits with `4` at that time.
6. Gate the result as in "Flow" in `SKILL.md`.

For parallel workers, write every skeleton of the wave, have the `PROMPT` worker write all their code contexts in one request, record one snapshot for the wave, launch each with its own name and the same model, effort and harness as the rest of the wave, then wait on each in turn. A worker that has already finished returns at once.

## Prompt worker

One `PROMPT` worker writes the code context of every fresh `WORK` and `REVIEW` worker in the run, so that the code it reads stays out of your context.

- Launch it with the first skeleton that needs one, under a name of its own such as `prompt-1`, like any worker in "Dispatch": using the `PROMPT` model, effort and harness chosen under "Choose models" in `SKILL.md`, with this first message in place of the task line: `Read <skill-dir>/references/prompt.md and follow it. Write the code context for <dir>/<name>.prompt.md to <dir>/<name>.context.md. Write your report to <dir>/<prompt-name>.r1.md, then reply with only that path.`
- For each later skeleton, continue the same worker: `hc send <prompt-name> "Write the code context for <dir>/<name>.prompt.md to <dir>/<name>.context.md. Write your report to <dir>/<prompt-name>.r<round>.md, then reply with only its path."` Name every skeleton of a parallel wave in one request.
- Record the gate snapshot before each request and gate it after, as in "Flow" in `SKILL.md`: it must leave the repository unchanged.
- Wait and read its report as in "Dispatch", and after a later request as in "Fix rounds", passing the `turn` the previous wait printed. Read only the report, never the context file. On `STATUS: blocked` or an `ISSUES` entry, correct the skeleton, or ask the user when the issue reopens a decision, then ask for the context again in a new round. When the skeleton already states the point correctly (for example, the file it names is one the `GOAL` creates), keep it and append the context as written.
- If its terminal is gone, launch a fresh one under a new name.

## Run state

`<dir>/state.json` carries the run across a conversation compaction. Write it when the run starts, and rewrite it whenever one of its values changes:

- `root`: the repository root
- `approved`: whether the user approved the run's outside paths
- `settings`: each role's model, effort and harness, and the review mode
- `workers`: each worker's name, role, round and the `turn` its last wait printed
- `snapshot`: the three hashes recorded before the dispatch that is still open, and `--large` once the user allowed it

After a compaction, read it before the next step, and compare its workers with `hc ls --all --label run=<run>`.

## Model IDs

Take each model ID from the harness list ("Harness list" in [settings.md](settings.md)), under the tool named here, and the effort from that model's line.

- agy, built-in models: use a name under `agy`. Pass the effort with `--effort`.
- agy, Magpie models: use the Magpie executable directly. `hc` doesn't load your shell's `agy` function, so bare `agy` can silently select a built-in model.
  1. Set `magpie` to the executable that the list gives for `magpie`, and find the selected model and effort under it.
  2. Pass `magpie/<model>:<effort>` as `<magpie-id>` without `--effort`. For example, for `gateway/agy-tui/gemini-4-hydrogen` at `xhigh`, use `--model magpie/gateway/agy-tui/gemini-4-hydrogen:xhigh`. Here `gateway` stands for the configured gateway name. Keep the model and effort separate in saved settings.
  3. Check the full ID, including the effort suffix, with `hc read <name>` before accepting the report.
- Claude Code: the list holds no models for it. Pass the model ID served by its configured provider or a Claude Code alias such as `sonnet` or `opus`. Choose an `--effort` level supported by both the model and the installed CLI (see `claude --help`): `low`, `medium`, `high`, `xhigh` or `max`.
- Codex: use an ID under `codex`. Pass the effort with `-c model_reasoning_effort=<effort>`.
- Pi: use a `provider/id` under `pi`. The list holds no efforts for Pi: pass one that "Requirements and limits" names, with `--thinking`.

## Blocked workers

A worker that needs a person shows a question on its screen. `msg` in the wait output gives it in short form, and `hc read <name>` shows it in full with its options.

- **Folder trust**: agy, Claude Code and Codex may ask whether to trust the repository. Claude Code may also ask about the exchange directory added with `--add-dir`. Relay the exact path and options to the user. Check the cursor before sending their choice with `hc keys`: Claude Code may start on "No, exit", while agy starts on "Yes, I trust this folder".

A question can also appear while a worker sits idle between rounds. Then `hc send` refuses with `blocked`: read the screen and relay the question the same way.

Never answer a question yourself, and never use `hc send --force` to get past one. After the answer:

- If a wait reported the question (exit `2` or `5`), the worker still has its task: run `hc-wait.py <name> <turn>` with the `turn` that wait printed. An agent counts a new turn each time it stops working, including when it blocks.
- If your `hc send` was refused instead, the worker was idle and has no task yet: send the request again; do not wait first, because an idle worker starts no new turn on its own.

## Fix rounds

Continue the same worker instead of launching a new one. Record the gate snapshot first. Write the findings or the re-check request to `<dir>/<name>.r<round>.request.md` with your file tool, and send only a pointer to that file. Each round writes a new report file, so a worker that finishes without writing leaves no report that could pass for the new round:
`hc send <name> "Read <dir>/<name>.r<round>.request.md and do what it asks. Write your report to <dir>/<name>.r<round>.md, then reply with only its path."`
Never put findings, code or quoted text on the `hc send` command line: inside double quotes the shell runs backticks and `$(...)` and expands `$` names before hc gets the text.
Then wait with `hc-wait.py <name> <turn>`, passing the `turn` the previous wait printed.

## Cleanup

When no fix round remains, and before the final summary, list the run's terminals with `hc ls --all --label run=<run>`, run `hc kill <name>` and then `hc rm <name>` for each, and delete `<dir>`. Leave other terminals alone. Never stop or restart the hc core: every terminal of the user runs on it.

Another `run.*` directory beside `<dir>` belongs to a run that did not clean up, or that another session still works on. Name its path and its terminals (`hc ls --all --label run=<its name>`) in the final summary, and remove them only when the user asks.

## Requirements and limits

- agy runs with `--dangerously-skip-permissions`, so it approves every tool request itself. `--add-dir` adds the exchange directory to its workspace, and `-i` sends the task line as the first message of an interactive session.
- Claude Code runs interactively so `hc send` can continue the session. `--add-dir` adds only this run's exchange directory. `--permission-mode auto` uses a classifier to review tool requests, not blanket approval. If auto mode is unavailable, tell the user and ask how to proceed.
- Codex uses `--no-daemon` to keep the session in hc. `--approve-for-me` sends approval requests for automatic review in the workspace-write sandbox; it does not grant every request. `--add-dir` makes this run’s exchange directory writable. Report any check that permissions prevent.
- Every harness can write the repository, a `REVIEW` or `PROMPT` worker included. Their rules in `references/review.md` and `references/prompt.md` forbid that, and the snapshot gate under "Flow" in `SKILL.md` catches it, except in files matched by `.gitignore`.
- Pi accepts the efforts `off`, `minimal`, `low`, `medium`, `high`, `xhigh` and `max`. If a worker exits at launch (exit `3`) and its screen points at the effort, tell the user and ask for another.
- To confirm which model and effort a worker used, read its banner or status line with `hc read <name>`. Never take a model's own statement about what it is as evidence.
