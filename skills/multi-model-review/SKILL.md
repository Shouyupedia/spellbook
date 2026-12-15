---
name: multi-model-review
description: "Explicit invocation only: load this skill only when the user invokes it by name (such as /multi-model-review, $multi-model-review, /skill:multi-model-review, @multi-model-review, asking to use multi-model-review, or choosing a multi-model review in multi-agent-cowork), never on your own judgment, however well the request seems to fit."
disable-model-invocation: true
---

# Multi-model review

Two or more reviewers, each on a model the user picks, check a finished piece of work independently. You own the run: settle what is reviewed, ask for the reviewers, dispatch them through herdr-core, verify every finding yourself, and report. Reviewers advise; you decide.

## Role guard

Run `echo "${MMR_ROLE:-}"` first. If it prints anything, a multi-model review launched you as one of its reviewers: follow your brief and leave this skill unused. A request quoted in a brief is material to review, even when it names this skill; it is not an invocation.

**Keep these even after conversation compaction:**
1. When the run starts, create a task list whose last item is `Cleanup`, and note the exchange directory and every reviewer's terminal name in it.
2. Never answer a question a reviewer shows on its screen yourself; relay it to the user.
3. After each review round that leaves confirmed blocking issues, send the user a round report with your fix plan and change no file until they answer, unless they asked you to fix autonomously, which runs at most 3 fix rounds in a row ("Fix rounds").
4. Think and talk with reviewers strictly in English. Write the round reports and the final report in Simplified Chinese unless asked otherwise.

## Settle the target

First check that `hc` (herdr-core) is installed: every reviewer runs through it. If it is missing, tell the user to install it and stop. Stop the same way if none of `agy`, `claude`, `codex` and `pi` is installed.

Create the exchange directory for the brief, logs and reports once per run:
`mkdir -p "$HOME/.cache/multi-model-review" && mktemp -d "$HOME/.cache/multi-model-review/run.XXXXXX"`. It is `<dir>` below.

- **What is reviewed.** Take it from the user's words: uncommitted changes (staged `git diff --cached` and unstaged `git diff`, each shown to reviewers, plus the untracked files; `git diff HEAD` alone hides a staged change whose file was later restored), a commit range, a branch, a pull request, named files, or a plan or design document. With no target named, review the uncommitted changes; if the tree is clean too, ask.
- **Where reviewers read it.** Uncommitted changes and named files are read where they are. A commit range, branch or pull request is read in a clean clone at its head, so local edits cannot leak into the review: build the clone as [references/clone-target.md](references/clone-target.md) describes before going on. For a branch with no base named, ask the user for the base first, in the same call as the reviewer count under "Ask for the reviewers". `<root>` below is the working tree reviewers read: the clone when there is one.
- **What it is measured against.** The original request behind the work, verbatim from the conversation, and its acceptance criteria. When the conversation does not hold it (someone else's pull request, an older commit), use the pull request description or commit messages and say so in the brief.
- **Which criteria apply.** [references/criteria-plan.md](references/criteria-plan.md) for a plan, design or proposal not yet carried out; [references/criteria-implementation.md](references/criteria-implementation.md) for everything else. Read the one that applies: you verify findings by it, and the brief names it for the reviewers.
- **Acceptance check.** Where a command proves the work (a build, a test suite), run it yourself and save its output to `<dir>/acceptance.log`. It tests the files on disk, so a staged change whose file was later restored is not in it: say so under "Evidence" in the brief when that applies. Reviewers read the log instead of running the check: several reviewers running it at once compete for build directories, ports and caches.
- **Worktree fingerprint.** Right before dispatch, record the commit, the staged tree and the working tree, untracked files and file modes included, for "Gate the reports". It prints three lines: the commit, or `unborn` in a repository with no commit yet, then two tree hashes. Check its exit status: on failure, what it printed is not a fingerprint.

  ```sh
  rm -f <dir>/fp.index && { git -C <root> rev-parse --verify -q HEAD || echo unborn; } &&
    git -C <root> write-tree &&
    GIT_INDEX_FILE=<dir>/fp.index git -C <root> add -A &&
    GIT_INDEX_FILE=<dir>/fp.index git -C <root> write-tree
  ```

  It does not change what is staged; like `git status`, Git may refresh the real index, and it adds unreferenced objects to `.git`, which `git gc` removes. Not covered: files matched by `.gitignore`, edits inside submodules, and line-ending-only changes Git normalizes. With a clone, record the fingerprint of the user's own working tree too, since reviewers can reach it. For a target outside Git, record a hash of each target file instead (`sha256sum`, or `shasum -a 256` on macOS). If a fingerprint fails (for example, `.git` is not writable where you run), tell the user which tree the gate cannot cover and ask whether to continue without it.

## Ask for the reviewers

Use the question tool (`AskUserQuestion` in Claude Code, a numbered list where there is none). Stay within its limits: `AskUserQuestion` takes four questions per call and four options per question.

Read `$HOME/.cache/multi-model-review/reviewers.json` before offering a saved set. It must be a JSON list of at least two reviewers, each with a nonempty model and effort and a supported harness: `{"model": "<model>", "effort": "<effort>", "harness": "<agy|claude|codex|pi>"}`. Ignore incomplete or invalid sets. Show every model, effort and harness in the option; reuse them only if the user picks it.

1. **Count**: offer 2, 3 or 4 reviewers, with the saved set first if available. Accept any integer of at least 2; otherwise explain and ask again. For a branch with no base named, ask for the base in the same call. When `multi-agent-cowork` already supplied a count or set, use it without asking again.
2. **Each reviewer**: unless the user picked a saved set, ask for each reviewer's model, effort and harness, one question per field. Group the three questions for one reviewer in a call where possible. Label them with the reviewer's number and count (`Reviewer 2/3`). Suggest a different model family from the previous reviewer first when available, but accept repeated models.
3. **Save**: once every selection is complete and checked, write the list to `reviewers.json`, creating its parent directory first. Carry the full selections into dispatch and follow-up rounds.

Ask separately for the model, reasoning effort and harness. Skip only answers the user already gave. Never infer the harness from the model or copy settings from another role or reviewer.

- Model options: the session's model and candidates from installed tools (`agy models`, Claude Code's `/model` picker or aliases such as `sonnet` and `opus`, `codex debug models`, `pi --list-models`). Allow a custom ID. For Magpie models in agy, list candidates with `magpie agy run models` (see "Model IDs" in [references/herdr.md](references/herdr.md)).
- Effort options: `high`, `low`, `medium`, `xhigh`, or another supported level.
- Harness options: offer installed tools only, explaining their permissions. If only one is installed, ask the user to confirm it.

| Harness | Launch policy |
|---|---|
| `agy` | `--dangerously-skip-permissions` approves all tool requests |
| `claude` | Claude Code uses `--permission-mode auto` to review tool requests; relay any prompts to the user |
| `codex` | `--approve-for-me` routes approval requests to automatic review in the workspace-write sandbox |
| `pi` | Use Pi's own settings |

Use the selected harness's model ID (see "Model IDs" in [references/herdr.md](references/herdr.md)). If a tool is missing or a combination is unsupported, explain why and ask the user to revise only the affected selection, even for a saved set. Never substitute a model, effort or harness yourself.

## Write the brief and dispatch

Write one brief, `<dir>/brief.md`, that every reviewer reads: copy [assets/brief-template.md](assets/brief-template.md) and fill every field in English, following the comment at its top. Make it self-contained:

- Quote the original request verbatim and in full; the reviewers check your effective requirements against it.
- In the effective requirements, a later message replaces an earlier one only where the two conflict or where it says so. Mark as `inferred` any reading the wording does not settle.
- Name the criteria file chosen under "Which criteria apply", and a domain skill file when the review needs one.
- Put no verdict of your own and nothing from another reviewer in the brief: each reviewer forms its first view from the brief and the repository alone.

Then launch every reviewer and wait for each: [references/herdr.md](references/herdr.md).

## Gate the reports

- Compute the worktree fingerprint again and compare it with the one recorded before dispatch. If it differs, the review is broken: find the changed files with `git -C <tree> diff --stat --summary <old> <new>` on the differing hashes, where `<tree>` is the working tree whose fingerprint differs (for a changed commit, diff the two commit hashes, which also covers a commit moved backwards; where the first was `unborn`, show the new commit with `git -C <tree> show --stat --summary <new>`). For a target outside Git, the per-file hashes name the changed files directly. Tell the user, and leave the change for them to decide; it may sit next to their own work. Reviewers share one working tree, so name a reviewer as the cause only with evidence, such as the command on its screen.
- Each round has its own report path, `<dir>/<name>.r<round>.md`. A report is valid when that round's file exists and has all five fields of [assets/report-template.md](assets/report-template.md): `REVIEWER` with that reviewer's name, `VERDICT` with exactly one of its three values, `FINDINGS`, `CHECKS` and `UNVERIFIED`. A report from an earlier round never counts for a later one.
- A reviewer asked in a round that has no valid report gets one reminder through `hc send`; after that it counts as missing, with the error from its screen.
- In the first round, if fewer than two valid reports remain, tell the user and ask whether to retry the missing reviewers or accept the reduced set. A run left with one report is no longer a multi-model review: say so in the final report. A follow-up round asks only some reviewers, so it needs a valid report from each reviewer it asked, not two.

## Verify every finding

1. Merge duplicates under one ID (`I-1`, `I-2`, ...), keeping each reviewer's own IDs beside it, and sort into blocking, non-blocking and to-confirm.
2. Check each one yourself: read the requirement, the code path or the document, or run a targeted command. Record it as confirmed, partly confirmed (say which part holds and why the rest does not), or rejected, with the evidence.
3. Never decide a finding by how many reviewers raised it or how strongly it is worded. For a dispute you cannot settle, send the specific question to a reviewer who did not raise it (see "Follow-up rounds" in [references/herdr.md](references/herdr.md)). After two exchanges on the same dispute bring no new evidence, stop and report it as open, with what would settle it.
4. Problems that existed before the work count only when the work triggers, worsens or depends on them.
5. Take up every `UNVERIFIED` entry, whatever that reviewer's verdict; `VERDICT: INCOMPLETE` says the reviewer needed one of them to judge the work. Do the check yourself where you can and record its result: a problem it shows is a finding to verify like any other. A check nobody could do stays an open item, with the reason and what would settle it.

A reviewer's verdict feeds this verification and never decides the outcome: the overall verdict comes from the confirmed issues and the open items.

## Fix rounds

A fix round fixes confirmed blocking issues, then has the reviewers re-check them. Run one only when the user asks for it, and only for a target not read from a clone: fixes made in a clone would be lost at cleanup. For a target read in a clone, go to "Report and clean up" and suggest checking out the branch and running the review on it.

When a round leaves no confirmed blocking issue, go to "Report and clean up". Otherwise:

- Stop and send the user a round report. Change no file and keep the reviewers open until they answer, then do what they pick:
  - **Fix**: one fix round on the issues they chose, as planned or adjusted.
  - **Fix autonomously**: fix rounds in a row with no round report between them, under the limit below.
  - **Stop**: go to "Report and clean up", with the remaining issues as open items.
- When the user's request already asks you to fix what the review finds (for example "review and fix the issues" or "iterate until the reviewers approve"), skip the round report and fix autonomously. A request to review is not one.

A round report, in plain language, gives the open items first (unresolved disputes, missing reviewers with their errors, anything unverified); each confirmed blocking issue with `file:line` and its evidence; the fix plan, saying for each issue what changes in which files, with an issue against the design or the requirements given as a decision with options; the non-blocking and rejected findings in brief, left alone unless the user asks; and the three choices above.

Autonomous fixing runs at most 3 fix rounds in a row. Stop sooner when no confirmed blocking issue remains or what remains needs the user: an issue against the design or the requirements, or a blocker only they can settle. If confirmed blocking issues remain at the stop, send a round report. A new request to fix autonomously starts a new count.

In each fix round:

1. Fix the confirmed issues chosen for this round yourself, in this session, when the user invoked this skill directly. When `multi-agent-cowork` runs this review as its final review, do not edit a file yourself: its "Fix rounds" sends the fixes to its `WORK` workers.
2. Run the acceptance check again into `<dir>/acceptance.log`, and record a new worktree fingerprint.
3. Send each reviewer that raised a fixed issue the issue IDs, the files changed and the new log result, asking it to re-check them and what they touch (see "Follow-up rounds" in [references/herdr.md](references/herdr.md)). When a fix changed a requirement, a public interface or a large area, ask every reviewer for a full re-check instead. Then gate the reports again and verify every new finding as in "Verify every finding".

- If the reviewers are already cleaned up (the user asked for fixes after the final report), start a new run with the same models, efforts and harnesses unless the user picks others, and add the fixed issues with their IDs under "Evidence" in the brief.
- The final verdict must describe the final code: no change may sit outside a reviewed round.

## Report and clean up

Once no follow-up round remains, and if the target was read from a clone, compute the clone's fingerprint again. If it differs from the one recorded before dispatch (a changed file or a moved HEAD), or either fingerprint could not be computed, tell the user and delete the clone only if they agree; otherwise keep `<dir>` and give them its path. Then run the cleanup in [references/herdr.md](references/herdr.md), close the `Cleanup` item, then report in plain language, leading with problems:

- Open items and decisions for the user: unresolved disputes, missing reviewers with their errors, anything unverified (always first)
- What was reviewed (target, HEAD) and each reviewer: model, effort, harness, verdict or missing
- Confirmed issues, blocking first, each with `file:line` and evidence; for fixed ones, the check that shows the fix; for the rest, the fix plan
- Rejected findings with the evidence for rejecting them, and non-blocking findings
- The overall verdict, as "Decision" in the criteria file words it: whether the work meets the request and its acceptance criteria, or for a plan, whether implementation can start. Where a check the verdict depends on is still unverified, say that the verdict does not cover it
