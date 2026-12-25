# Workers through herdr-core

Read this before the first dispatch: every worker runs through herdr-core. It belongs to "Flow" in `SKILL.md`.

herdr-core (`hc`) runs each worker as an interactive agent in its own terminal, using the harness the user chose for that worker. The user can watch or take over any worker with `hc attach <name>`. Workers write their reports to files because their screens are not reliable to parse.

## Dispatch

1. Once per run, create an exchange directory for prompts and reports:
   `mkdir -p "$HOME/.cache/multi-agent-cowork/herdr" && mktemp -d "$HOME/.cache/multi-agent-cowork/herdr/run.XXXXXX"`. It is `<dir>` below, and its last path component is `<run>`: every worker carries the label `run=<run>`. Start the state file (see "Run state").
2. Pick a worker name that no worker in this run has used and no live terminal has (`hc ls`): 1-32 characters of `a-z 0-9 - _`, such as `work-1` or `review-1`. A fresh launch never reuses an earlier worker's name, so it never inherits that worker's reports. Write the prompt ("Prompt format" in `SKILL.md`) to `<dir>/<name>.prompt.md`, with these two lines first in `CONTEXT`:
   - `Read <skill-dir>/references/<work|review>.md first and follow it.`
   - `Write your report to <dir>/<name>.r1.md, then reply with only that path.`

   Where the user approved the run's outside paths ("Check tools and paths first" in `SKILL.md`), add a third line: `The user approved reading <skill-dir> and reading and writing <dir> for this task.`
3. Record the gate snapshot ("Flow" in `SKILL.md`), then launch the worker. Pass the exact model ID (see "Model IDs"), and the chosen effort and harness as given.

   ```sh
   python3 <skill-dir>/scripts/launch.py worker --name <name> --dir <dir> --root <repo-root> \
     --harness <agy|claude|codex|pi> --model <model> --effort <effort>
   ```

   For agy, add `--dangerously-skip-permissions`; the script refuses agy without it. agy then approves every tool request itself, and the option keeps that visible to the user and to your host's permission rules.

   The script starts the harness with its launch policy ("Ask" in [settings.md](settings.md)), labels the terminal `run=<run>`, and tells the worker to do the task in `<dir>/<name>.prompt.md`. Do not write the `hc run` command yourself.

   The script prints what `hc run` prints. If it exits with `1` or `2`, it launched nothing: fix what its message names, then run it again. If you, your host or its permission rules refuse the command, tell the user which harness and launch policy it would start, and let them decide. Do not start the harness another way.
4. Wait with `python3 <skill-dir>/scripts/hc-wait.py <name> 0`. It waits up to four minutes, prints one JSON line with the worker's `status`, `msg` and `turn`, and exits with:
   - `0`: the turn finished. Read this round's report, `<dir>/<name>.r<round>.md`; if it is missing, read the screen with `hc read <name> --lines 80` and send one reminder with `hc send`. A reminder keeps the round's report path and does not start a new round. A report from an earlier round never counts for a later one.
   - `2`: blocked. See "Blocked workers".
   - `3`: error, or the program exited. Read the screen. If it points at the harness, model or effort, fetch the harness list again ("Harness list" in [settings.md](settings.md)) and ask the user to revise the affected selection. Otherwise fix the cause and launch again. When hc gave no state for the worker, `msg` says why.
   - `4`: still working. Run the same command again. If it printed `"status": "idle"`, the worker is not working: read the screen first. agy shows a request error, such as a disabled account or a spent quota, this way.
   - `5`: no status and no progress. Read the screen: usually a question (see "Blocked workers").

   Keep the `turn` each wait prints, in the state file too: the next wait on that worker passes it.

   Give the tool call that runs a wait a timeout of at least five minutes. A command tool that stops sooner, as some hosts' do by default, kills the wait before it prints its result. Where the tool cannot run that long, set `HC_WAIT_LIMIT_S` to a number of seconds below its limit, in front of the command: the wait then exits with `4` at that time. Never set `HC_WAIT_LIMIT_S` above 240. Many providers drop a prompt cache after five minutes without a request, and your next request then pays for your whole context again.
5. Gate the result as in "Flow" in `SKILL.md`.

For parallel workers, write every prompt of the wave, record one snapshot for the wave, launch each with its own name and the same model, effort and harness as the rest of the wave, then wait on each in turn. A worker that has already finished returns at once.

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

- agy, built-in models: use a name under `agy`.
- agy, Magpie models: use an ID under `magpie` as the list shows it, such as `gateway/agy-tui/gemini-4-hydrogen`, where `gateway` stands for the configured gateway name. The script finds the model in the saved list and runs it through the Magpie executable as `magpie/<model>:<effort>`. It launches nothing when the list does not show that effort for the model. Check that full ID, including the effort suffix, with `hc read <name>` before accepting the report.
- Claude Code: the list holds no models for it. Pass the model ID served by its configured provider or a Claude Code alias such as `sonnet` or `opus`. Choose an effort supported by both the model and the installed CLI (see `claude --help`): `low`, `medium`, `high`, `xhigh` or `max`.
- Codex: use an ID under `codex`.
- Pi: use a `provider/id` under `pi`. The list holds no efforts for Pi: pass one that "Requirements and limits" names.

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
- Every harness can write the repository, a `REVIEW` worker included. Its rules in `references/review.md` forbid that, and the snapshot gate under "Flow" in `SKILL.md` catches it, except in files matched by `.gitignore`.
- Pi accepts the efforts `off`, `minimal`, `low`, `medium`, `high`, `xhigh` and `max`. If a worker exits at launch (exit `3`) and its screen points at the effort, tell the user and ask for another.
- To confirm which model and effort a worker used, read its banner or status line with `hc read <name>`. Never take a model's own statement about what it is as evidence.
