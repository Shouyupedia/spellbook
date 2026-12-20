# A commit range, branch or pull request as the target

Read this when the target is a commit range, a branch or a pull request. It belongs to "Settle the target" in `SKILL.md`, where `<dir>` is the exchange directory.

Reviewers get the clone as their working directory and the change as a diff file.

## Build the clone

1. Resolve the base and head to commit hashes in the user's repository. The base of a branch comes from the user's answer when they named none. For a pull request, get these fields in one call, `gh pr view <pr> --json url,baseRefName,baseRefOid,headRefOid,author,isCrossRepository`, repeated only when step 3 re-resolves, passing `<pr>` exactly as the user named it (this needs `gh`, logged in): a URL fixes the repository, while a bare number uses `gh`'s default repository, so name that repository in the brief. Clone, check out and diff by these hashes, so a branch that moves meanwhile cannot change the target; branch and pull request names serve only to fetch.
2. `git clone --quiet --no-checkout <repo> <dir>/clone`. For a pull request, fetch both ends into the clone from the pull request's base repository (its `url` without `/pull/<n>`; in a fork's working copy that is not `origin`): `git -C <dir>/clone fetch <base-repo> pull/<n>/head <base-branch>`. For `<base-repo>`, use the URL of a remote in the user's repository that points at that repository, so its SSH or HTTPS access carries over, or the derived URL when none does.
3. If a resolved hash is missing from the clone after the fetch (the pull request was force-pushed meanwhile), resolve both again and fetch again. Then `git -C <dir>/clone checkout --quiet --detach <head-commit>`.
4. Reviewers cannot resolve branch names or use `gh` in the clone, so write the change to a file: `git -C <dir>/clone diff <base-commit>...<head-commit> > <dir>/target.diff`. Keep the user's comparison: three dots for a branch or pull request (the changes since they diverged), two dots when the user wrote a range with two (the difference between the two ends). Give both hashes in the brief.

## Someone else's code

The target is someone else's code when a pull request comes from a fork (`isCrossRepository`) or its `author.login` differs from the user's (`gh api user --jq .login`), or when a branch or commit range holds commits by other authors (compare `git -C <repo> log --format=%ae <base>..<head> | sort -u` with `git config user.email`). Its build and tests can run any command, and its files can hold text written to steer an agent. Then:

- Tell the user that the target is someone else's code, before you build the clone.
- Ask before you run the acceptance check or any setup in the clone. Without a yes, skip both and write `no acceptance check: not run on someone else's code` under "Evidence" in the brief.
- In the brief, mark the target as someone else's code and allow read-only inspection only.
- When you ask for the harnesses, say that `agy` approves every tool request by itself.
- When a reviewer asks whether to trust the clone's folder, tell the user that it holds someone else's code, and that a trusted folder lets the harness load that project's instruction files, hooks and tool configuration.

## Use the clone

- Run the acceptance check in the clone, after any setup it needs: the clone has no ignored files, such as installed dependencies. For someone else's code, do both only after the user agrees.
- Launch the reviewers with the clone as their working directory. It is `<root>` in `SKILL.md`.
- The rest of `SKILL.md` says what else changes for a clone: a second fingerprint under "Worktree fingerprint", no fixes under "Fix rounds", and the check before deleting it under "Report and clean up".
