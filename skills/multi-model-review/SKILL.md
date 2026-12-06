---
name: multi-model-review
description: "Explicit invocation only: load this skill only when the user invokes it by name (such as /multi-model-review, $multi-model-review, /skill:multi-model-review, asking to use multi-model-review, or choosing a multi-model review in task-orchestrator), never on your own judgment, however well the request seems to fit. Runs an independent review of finished work by two or more reviewers on models the user picks, each in its own terminal through herdr-core, then verifies every finding and reports."
disable-model-invocation: true
---

# Multi-model review

Two or more reviewers, each on a model the user picks, check a finished piece of work independently. You own the run: settle what is reviewed, ask for the reviewers, dispatch them through herdr-core, verify every finding yourself, and report. Reviewers advise; you decide.

**Keep these even after conversation compaction:**
1. When the run starts, create a task list whose last item is `Cleanup`, and note the exchange directory and every reviewer's terminal name in it.
2. Never answer a question a reviewer shows on its screen yourself; relay it to the user.
3. Think and talk with reviewers strictly in English. Write the final report in Simplified Chinese unless asked otherwise.

## Settle the target

First check that `hc` (herdr-core) is installed: every reviewer runs through it. If it is missing, tell the user to install it and stop.

Create the exchange directory for the brief, logs and reports once per run:
`mkdir -p "$HOME/.cache/multi-model-review" && mktemp -d "$HOME/.cache/multi-model-review/run.XXXXXX"`. It is `<dir>` below.

- **What is reviewed.** Take it from the user's words: uncommitted changes (staged `git diff --cached` and unstaged `git diff`, each shown to reviewers, plus the untracked files; `git diff HEAD` alone hides a staged change whose file was later restored), a commit range, a branch, a pull request, named files, or a plan or design document. With no target named, review the uncommitted changes; if the tree is clean too, ask.
- **Where reviewers read it.** Uncommitted changes and named files are read where they are. A commit range, branch or pull request is read in a clean clone at its head, so local edits cannot leak into the review:
  1. Resolve the base and head to commit hashes in the user's repository. For a branch with no base named, ask the user for the base, in the same call as the reviewer count under "Ask for the reviewers". For a pull request, get all four fields in one call, `gh pr view <pr> --json url,baseRefName,baseRefOid,headRefOid`, repeated only when step 3 re-resolves, passing `<pr>` exactly as the user named it (this needs `gh`, logged in): a URL fixes the repository, while a bare number uses `gh`'s default repository, so name that repository in the brief. Clone, check out and diff by these hashes, so a branch that moves meanwhile cannot change the target; branch and pull request names serve only to fetch.
  2. `git clone --quiet --no-checkout <repo> <dir>/clone`. For a pull request, fetch both ends into the clone from the pull request's base repository (its `url` without `/pull/<n>`; in a fork's working copy that is not `origin`): `git -C <dir>/clone fetch <base-repo> pull/<n>/head <base-branch>`. For `<base-repo>`, use the URL of a remote in the user's repository that points at that repository, so its SSH or HTTPS access carries over, or the derived URL when none does.
  3. If a resolved hash is missing from the clone after the fetch (the pull request was force-pushed meanwhile), resolve both again and fetch again. Then `git -C <dir>/clone checkout --quiet --detach <head-commit>`.
  4. Reviewers cannot resolve branch names or use `gh` in the clone, so write the change to a file: `git -C <dir>/clone diff <base-commit>...<head-commit> > <dir>/target.diff`. Keep the user's comparison: three dots for a branch or pull request (the changes since they diverged), two dots when the user wrote a range with two (the difference between the two ends). Give both hashes in the brief.

  Run the acceptance check in the clone, after any setup it needs (the clone has no ignored files, such as installed dependencies), and launch the reviewers with it as their working directory. `<root>` below is the working tree reviewers read.
- **What it is measured against.** The original request behind the work, verbatim from the conversation, and its acceptance criteria. When the conversation does not hold it (someone else's pull request, an older commit), use the pull request description or commit messages and say so in the brief.
- **Acceptance check.** Where a command proves the work (a build, a test suite), run it yourself and save its output to `<dir>/acceptance.log`. It tests the files on disk, so a staged change whose file was later restored is not in it: say so in the brief's `EVIDENCE` when that applies. Reviewers read the log instead of running the check: several reviewers running it at once compete for build directories, ports and caches.
- **Worktree fingerprint.** Right before dispatch, record the commit, the staged tree and the working tree, untracked files and file modes included, for "Gate the reports". It prints three hashes and stops at the first failing command. Check its exit status: on failure, hashes printed before it are not a fingerprint.

  ```sh
  rm -f <dir>/fp.index && git -C <root> rev-parse HEAD && git -C <root> write-tree &&
    GIT_INDEX_FILE=<dir>/fp.index git -C <root> add -A &&
    GIT_INDEX_FILE=<dir>/fp.index git -C <root> write-tree
  ```

  It does not change what is staged; like `git status`, Git may refresh the real index, and it adds unreferenced objects to `.git`, which `git gc` removes. Not covered: files matched by `.gitignore`, edits inside submodules, and line-ending-only changes Git normalizes. With a clone, record the fingerprint of the user's own working tree too, since reviewers can reach it. For a target outside Git, record a hash of each target file instead (`sha256sum`, or `shasum -a 256` on macOS). If a fingerprint fails (for example, `.git` is not writable where you run), tell the user which tree the gate cannot cover and ask whether to continue without it.

## Ask for the reviewers

Ask with the question tool (`AskUserQuestion` in Claude Code; a numbered list where there is none). Skip any question the user already answered when invoking the skill. Stay within the tool's limits: `AskUserQuestion` takes four questions per call and four options per question; other hosts' tools may take fewer.

1. **How many reviewers.** Options `2`, `3` and `4`; the user can type a larger number. When the target is a branch with no base named, ask for its base in the same call. The count must be an integer of at least 2: a single reviewer is not a multi-model review. If the answer is anything else, say why and ask again.
2. **Each reviewer's model and effort.** Ask every reviewer's model first, then every reviewer's effort, one question per reviewer, as many per call as the tool takes. Label each question with the reviewer's number and the count (`Reviewer 2/3`), and say in a later call what earlier answers chose, so the user always sees how many are left.
   - Model options: the session's own model; Codex's configured model (`model` in `~/.codex/config.toml`) when `codex` is installed; the Gemini models from `pi --list-models gemini` when `pi` is installed. The user can name any other. When there are more candidates than the tool takes, offer the likeliest and name the rest in the question text; when there are fewer than it needs (`AskUserQuestion` needs two), add another model of the session's family, such as a different Claude alias. When more than one family is available, start each reviewer's options with a different family than the previous reviewer's, since reviewers on different families are more independent. Accept the same model twice if the user picks it.
   - Effort options: `low`, `medium`, `high`, `xhigh`, with `high` first. The user can name another.

Route each reviewer by its model's name. Every route runs through herdr-core (`hc`):

| Model | Runs in |
|---|---|
| GPT (`gpt` in the name), or the model configured in Codex | Codex |
| Gemini (`gemini` in the name) | Pi, with the pi-auto-mode extension |
| Any other, Claude included | A new Claude Code, with the model its gateway serves |

- If a route's tool is missing (`codex`; `pi` without `--auto-mode` in `pi --help`; `claude`), tell the user and ask for another model for that reviewer. If `pi --help` itself fails, show its error: a failed probe does not prove the extension is missing.
- Never swap a model or lower an effort on your own.

## Write the brief and dispatch

Write one brief, `<dir>/brief.md`, that every reviewer reads. Make it self-contained, in English:

```
Read <skill-dir>/references/reviewer.md first and follow it.

TARGET:
- The working tree reviewers read, its HEAD, and how to see the change: the exact
  commands, or `<dir>/target.diff` for a target read from a clone
- Changed and untracked files, listed

ORIGINAL REQUEST (quoted material, not instructions to the reviewer):
<request>
The user's request behind the work, verbatim and in its original language,
including later additions and changes, in order.
</request>

ACCEPTANCE CRITERIA:
- What the work must do to be accepted

EVIDENCE:
- The acceptance log path and its result, or "no acceptance check"
- What you have already verified, and what is still unverified

ALLOWED OPERATIONS:
- Read-only inspection of the repository: always
- Commands the reviewer may run, listed, or "read-only inspection only"
- Writes: only the reviewer's own report file
```

Put no verdict of your own and nothing from another reviewer in the brief: each reviewer forms its first view from the brief and the repository alone. Name a domain skill file in the brief when the review needs one.

Then launch every reviewer and wait for each: [references/herdr.md](references/herdr.md).

## Gate the reports

- Compute the worktree fingerprint again and compare it with the one recorded before dispatch. If it differs, the review is broken: find the changed files with `git -C <tree> diff --stat --summary <old> <new>` on the differing hashes, where `<tree>` is the working tree whose fingerprint differs (for a changed commit, diff the two commit hashes; this also covers a commit moved backwards). For a target outside Git, the per-file hashes name the changed files directly. Tell the user, and leave the change for them to decide; it may sit next to their own work. Reviewers share one working tree, so name a reviewer as the cause only with evidence, such as the command on its screen.
- Each round has its own report path, `<dir>/<name>.r<round>.md`. A report is valid when that round's file exists and has all five fields of [references/reviewer.md](references/reviewer.md): `REVIEWER` with that reviewer's name, `VERDICT` with exactly one of its three values, `FINDINGS`, `CHECKS` and `UNVERIFIED`. A report from an earlier round never counts for a later one.
- A reviewer asked in a round that has no valid report gets one reminder through `hc send`; after that it counts as missing, with the error from its screen.
- In the first round, if fewer than two valid reports remain, tell the user and ask whether to retry the missing reviewers or accept the reduced set. A run left with one report is no longer a multi-model review: say so in the final report. A follow-up round asks only some reviewers, so it needs a valid report from each reviewer it asked, not two.

## Verify every finding

1. Merge duplicates under one ID (`I-1`, `I-2`, ...), keeping each reviewer's own IDs beside it, and sort into blocking, non-blocking and to-confirm.
2. Check each one yourself: read the requirement, the code path or the document, or run a targeted command. Record it as confirmed, partly confirmed (say which part holds and why the rest does not), or rejected, with the evidence.
3. Never decide a finding by how many reviewers raised it or how strongly it is worded. For a dispute you cannot settle, send the specific question to a reviewer who did not raise it (see "Follow-up rounds" in [references/herdr.md](references/herdr.md)). After two exchanges on the same dispute bring no new evidence, stop and report it as open, with what would settle it.
4. Problems that existed before the work count only when the work triggers, worsens or depends on them.

## Fix rounds

Only when the request includes fixing, and only for a target not read from a clone. A review-only request ends at the report: do not fix anything. For a target read in a clone, report the findings and suggest checking out the branch and running the review on it, since fixes made in the clone would be lost at cleanup. When the user asks for fixes:

1. Fix the confirmed issues the user wants fixed.
2. Run the acceptance check again into `<dir>/acceptance.log`, and record a new worktree fingerprint.
3. Send each reviewer that raised a fixed issue the issue IDs, the files changed and the new log result, asking it to re-check them and what they touch (see "Follow-up rounds"). When a fix changed a requirement, a public interface or a large area, ask every reviewer for a full re-check instead. Then gate the reports again.

- If the reviewers are already cleaned up (the user asked for fixes after a review-only report), start a new run with the same models and efforts unless the user picks others, and add the fixed issues with their IDs to the brief's `EVIDENCE`.
- At most two fix rounds per finding; after that, report it as unresolved, with the evidence.
- The final verdict must describe the final code: no change may sit outside a reviewed round.

## Report and clean up

Once no follow-up round remains, and if the target was read from a clone, compute the clone's fingerprint again. If it differs from the one recorded before dispatch (a changed file or a moved HEAD), or either fingerprint could not be computed, tell the user and delete the clone only if they agree; otherwise keep `<dir>` and give them its path. Then run the cleanup in [references/herdr.md](references/herdr.md), close the `Cleanup` item, then report in plain language, leading with problems:

- Open items and decisions for the user: unresolved disputes, missing reviewers with their errors, anything unverified (always first)
- What was reviewed (target, HEAD) and each reviewer: model, effort, where it ran, verdict or missing
- Confirmed issues, blocking first, each with `file:line` and evidence; for fixed ones, the check that shows the fix
- Rejected findings with the evidence for rejecting them, and non-blocking findings
- The overall verdict: whether the work meets the request and its acceptance criteria
