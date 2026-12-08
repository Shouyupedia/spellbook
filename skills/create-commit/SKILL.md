---
name: create-commit
description: "Use to draft or create Git commits, select their scope, confirm messages interactively, or push and open a PR as part of committing."
allowed-tools: Bash(git status) Bash(git status *) Bash(git diff) Bash(git diff *) Bash(git log) Bash(git log *) Bash(git add *) Bash(git commit *) Bash(git switch -c *)
---

# Create Commit

When the user asks only for a draft message or a scope recommendation, inspect the existing changes, return the requested text, and stop before staging anything. Use the workflow below when the user asks to create commits.

## Select the files

Use the first rule that applies:

1. The user named files: commit only those. When committing, first stage the named files that are untracked with `git add -- <new files>`, because `git commit --only` accepts only paths Git already knows. Then run `git commit --only -- <files>` with every named file, so other staged changes stay out.
2. The staging area has changes: commit only what is staged.
3. Otherwise: stage the whole worktree, after checking it for secrets (`.env`, private keys, credential or token files, API keys or tokens). Check the added lines in `git diff` and every untracked path in `git status --short -uall`; plain `--short` shows a new directory as one line and hides the files inside it. `git diff` leaves out the contents of untracked files, so read any untracked file that could hold a secret before staging. If none appear, run `git add -A`; otherwise leave out any file with a secret, stage the rest by path, and name the skipped files in the report. Before committing, scan the added lines in `git diff --cached`, which now include the new files. If a secret shows up there, do not commit: unstage that file first, or stop and report it.

A named file that is tracked and was deleted counts as a change: commit the deletion. If a named path is neither on disk nor known to Git, or has no changes, or there is nothing to commit at all, stop and report what `git status` shows.

## Write the message

Read `COMMIT_GUIDELINES.md` at the repository root. When it exists it governs, and the defaults below cover only what it leaves open. Without it, read recent subjects (`git log -n 20 --pretty=format:%s`) only to learn which scopes the repository uses.

Defaults:

- Conventional Commits: `<type>(<scope>): <subject>`. Add a scope when it clarifies, preferring scopes the repository already uses.
- English, whatever the conversation language, unless the user or the guidelines ask for another language.
- A single line: the subject alone, with no body. People read history through one-line views such as `git log --oneline`, and the diff already records which files and lines changed, so a body that restates it adds reading without adding information.
- The subject names the main change in about 72 characters. When a commit does several things, name the one that matters most instead of listing them all; an accurate subject a little over 72 characters beats a vague shorter one.
- Add a body only when a later reader would misjudge the commit without it: a reason the diff doesn't show, a breaking change, or a step others must take. Keep it to one to three short lines about why, and leave out per-file bullets, summaries of the diff, and restatements of the subject.

## Decide whether to confirm

Commit directly with your draft when either holds:

- The user explicitly asked you to commit without confirming the message.
- The run is non-interactive: a one-shot invocation such as `claude -p`, `codex exec`, or `agy -p`, or a CI job or script, where nobody can answer a question.

On this path, decide any split yourself, commit, and push only if the user asked for it. In every other case run the confirmation flow.

## Confirmation flow

### Put the proposal inside the question

Command output, other tool calls, and thinking are often collapsed or hidden, so show the complete proposal in both your reply and the question call—never write pointers like "the message above" or "the draft":

1. Directly before the question call, print each complete commit message in its own fenced `text` block. Put the same verbatim message (including any body) inside the question call itself: either in the question text or in the tool's multi-line preview field (for per-option previews, put the identical content on every option and keep the question text short).
2. Include only the commit messages—no file lists, diff stats, or change summaries. A proposed split is the one exception: add one short scope line per commit naming a few paths or a directory.
3. Commit the approved text verbatim. If anything changes afterward, show the updated version in both places and ask again.

Ask through the agent's structured question tool so the user can answer by picking an option. Offer approve and reject choices, plus a free-form answer when the tool doesn't add one itself. If a rejection comes without direction, ask what to change. Without a question tool, end the turn with the proposal followed by the questions as a numbered list.

### Ask in one question call

1. **The proposal.** Usually one commit message. When rule 3 selected the whole worktree and the changes form several logical commits, such as unrelated features or a fix mixed with a refactor, propose the split with each commit's message and scope line. If the user rejects a split without other direction, propose a single commit and ask again.
2. **After committing.** Push to the upstream, push and create a PR, push and create a draft PR, or don't push.

### Branch for a PR

If the user chose a PR option and HEAD is on a branch, ask whether to push under its name; offer new names when there is a reason, such as the branch being the default branch. On a detached HEAD, offer several names to pick from. Settle the branch before committing: when the PR goes out under a new name, create that branch with `git switch -c <name>` first, so the commit does not land on the current branch. Branch names describe the change and start with its Conventional Commits type (`feat/`, `fix/`); the agent's or model's name stays out of them. Then push and open the PR with `gh pr create`, adding `--draft` for a draft. The PR description says what changed, why, and how to verify it, as three short paragraphs or lists.

## Report

After committing, state which file-selection rule applied, each final commit message, and the stats from `git log --stat --oneline -n <number of commits>`. If a commit fails, give the raw error and a concrete next step.

`allowed-tools` pre-approves only local Git commands. `git push` and `gh pr create` reach outside the machine, so they stay under the harness's own permission check. If it denies them, report the commits as made and the push or PR as not done, with the denial, and do not retry another way.
