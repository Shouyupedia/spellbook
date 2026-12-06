# Reviewers through herdr-core

Read this before launching the reviewers. It belongs to "Write the brief and dispatch" in `SKILL.md`.

herdr-core (`hc`) runs each reviewer as an interactive agent in its own terminal, routed by the table in "Ask for the reviewers" in `SKILL.md`: Codex for GPT models and the model configured in Codex, Pi for Gemini models, and a new Claude Code for any other model, which the Claude Code gateway must serve. The user can watch or take over any reviewer with `hc attach <name>`. Reviewers write their reports to files because their screens are not reliable to parse.

## Launch

1. Pick a name per reviewer that is unique among live terminals (`hc ls`): 1-32 characters of `a-z 0-9 - _`, such as `mmr-1`, `mmr-2`.
2. Launch every reviewer before waiting on any, with the task line as its first message. Use the exact model ID, and pass the chosen effort as given. Pass your own `PATH` with `env PATH="$PATH"`: hc terminals get the environment the hc core captured when it started, which can lack tools from your shell setup. For example, Pi fails at once on an older system Node. `MMR_ROLE=reviewer` marks the session for the role guard in `SKILL.md`.

   ```sh
   # GPT model, or the model configured in Codex: Codex. Its sandbox can write the repository and the exchange directory.
   hc run --bg --no-notify --name <name> --cwd <root> -- env PATH="$PATH" MMR_ROLE=reviewer \
     codex --no-daemon -m <model> -c model_reasoning_effort=<effort> \
     -s workspace-write -a never --add-dir "$HOME/.cache/multi-model-review" \
     "Read <dir>/brief.md and do the review in it. You are reviewer <name>; write your report to <dir>/<name>.r1.md."

   # Gemini model: Pi, with the pi-auto-mode extension approving routine actions.
   hc run --bg --no-notify --name <name> --cwd <root> -- env PATH="$PATH" MMR_ROLE=reviewer \
     pi --model <model> --thinking <effort> --auto-mode auto \
     "Read <dir>/brief.md and do the review in it. You are reviewer <name>; write your report to <dir>/<name>.r1.md."

   # Any other model: Claude Code in auto mode. --add-dir takes several values,
   # so the -- before the task line keeps it from being read as a directory.
   hc run --bg --no-notify --name <name> --cwd <root> -- env PATH="$PATH" MMR_ROLE=reviewer \
     claude --model <model> --effort <effort> --permission-mode auto \
     --add-dir "$HOME/.cache/multi-model-review" \
     -- "Read <dir>/brief.md and do the review in it. You are reviewer <name>; write your report to <dir>/<name>.r1.md."
   ```

   Model IDs: for Codex, the ID its provider expects, such as `model` in `~/.codex/config.toml`; for Pi, the `provider/id` from `pi --list-models <name>`; for Claude Code, the name the gateway serves, which is Pi's ID without the provider prefix when both use the same gateway (`workbuddy/glm-5.4` for Pi's `magpie/workbuddy/glm-5.4`), or an alias such as `opus`.
3. Wait on each reviewer in turn with `python3 <skill-dir>/scripts/hc-wait.py <name> 0`. A reviewer that has already finished returns at once. The script waits up to nine minutes, prints one JSON line with the reviewer's `status`, `msg` and `turn`, and exits with:
   - `0`: the turn finished. Read this round's report, `<dir>/<name>.r<round>.md`; if it is missing, read the screen with `hc read <name> --lines 80`.
   - `2`: blocked. See "Blocked reviewers".
   - `3`: error, or the program exited. Read the screen, then fix the cause and launch again, or ask the user for another model.
   - `4`: still working. Run the same command again.
   - `5`: no status and no progress. Read the screen: usually a startup question (see "Blocked reviewers").

   Keep the `turn` each wait prints: the next wait on that reviewer passes it.

## Blocked reviewers

A reviewer that needs a person shows a question on its screen. `msg` in the wait output gives it in short form, and `hc read <name>` shows it in full with its options.

- **Folder trust**: these questions report no status (exit `5`), and the answer is the user's decision. Ask them; if they agree, pick the trusting option, and check the screen first for which option the cursor is on.
  - Codex asks once per repository; its first option trusts it (`hc keys <name> enter`).
  - Claude Code may ask in a new session whether to trust the exchange directory added with `--add-dir`; its cursor starts on "No, exit" (`hc keys <name> down enter` trusts it). The user can stop this question for good by starting Claude Code once in `~/.cache/multi-model-review` and trusting that directory.
- **Approvals**: pi-auto-mode blocks risky actions and tells the reviewer why; after too many denials it asks the person instead. Relay that question to the user, or tell them to answer in the terminal with `hc attach <name>`.

A question can also appear while a reviewer sits idle between rounds, such as Claude Code offering to turn on a newly installed plugin. Then `hc send` refuses with `blocked`: read the screen and relay the question the same way.

Never answer a question yourself, and never use `hc send --force` to get past one. After the answer:

- If a wait reported the question (exit `2`, or exit `5` for a startup question such as folder trust), the reviewer still has its task: run `hc-wait.py <name> <turn>` with the `turn` that wait printed. An agent counts a new turn each time it stops working, including when it blocks.
- If your `hc send` was refused instead, the reviewer was idle and has no task yet: send the request again; do not wait first, because an idle reviewer starts no new turn on its own.

## Follow-up rounds

For a reminder, a disputed finding or a re-check after fixes, continue the same reviewer instead of launching a new one. Send one request per reviewer at a time. A reminder keeps the round's report path; a dispute or a re-check starts a new round with a new path, so a reviewer that finishes without writing leaves no report that could pass for the new one:
`hc send <name> "<request>. Write your report to <dir>/<name>.r<round>.md, then reply with only its path."`
Then wait with `hc-wait.py <name> <turn>`, passing the `turn` the previous wait printed.

## Cleanup

When no follow-up round remains (see "Report and clean up" in `SKILL.md`), run `hc kill <name>` and then `hc rm <name>` for every reviewer you started. Then delete `<dir>`, unless the user chose to keep a clone in it (see "Report and clean up" in `SKILL.md`). Leave other terminals alone. Never stop or restart the hc core: every terminal of the user runs on it.

## Requirements and limits

- Codex needs `--no-daemon`, or its commands run outside hc. In the `workspace-write` sandbox it has no network, so a check that needs it ends up in `UNVERIFIED`.
- Pi has no sandbox and no approvals of its own. Launch it only with the pi-auto-mode extension: `pi --help` lists `--auto-mode` when it is installed. If it is missing, tell the user and ask for another model; do not run Pi without it unless the user explicitly accepts that.
- Claude Code reads the gateway settings from its own `~/.claude/settings.json`, so a new instance reaches the same gateway as you. Its auto mode lets a classifier approve or block each action.
- Every harness can write the repository. The reviewer rules forbid that, and the gate in "Gate the reports" in `SKILL.md` catches it, within the limits listed under "Worktree fingerprint" in `SKILL.md`.
- Pi accepts the efforts `off`, `minimal`, `low`, `medium`, `high`, `xhigh` and `max`. Claude Code accepts `low`, `medium`, `high`, `xhigh` and `max`. Which efforts Codex accepts depends on the model. If a reviewer exits at launch (exit `3`) and its screen points at the effort, tell the user and ask for another.
- To confirm which model and effort a reviewer used, read its banner or status line with `hc read <name>`. Claude Code also records `"model"` and `"effort"` on every reply in its transcript under `~/.claude/projects/`. Never take a model's own statement about what it is as evidence.
