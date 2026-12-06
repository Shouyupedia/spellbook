# A commit range, branch or pull request as the target

Read this when the target is a commit range, a branch or a pull request. It belongs to "Settle the target" in `SKILL.md`, where `<dir>` is the exchange directory.

Such a target is read in a clean clone at its head, so local edits cannot leak into the review. Reviewers get the clone as their working directory and the change as a diff file.

## Build the clone

1. Resolve the base and head to commit hashes in the user's repository. The base of a branch comes from the user's answer when they named none. For a pull request, get all four fields in one call, `gh pr view <pr> --json url,baseRefName,baseRefOid,headRefOid`, repeated only when step 3 re-resolves, passing `<pr>` exactly as the user named it (this needs `gh`, logged in): a URL fixes the repository, while a bare number uses `gh`'s default repository, so name that repository in the brief. Clone, check out and diff by these hashes, so a branch that moves meanwhile cannot change the target; branch and pull request names serve only to fetch.
2. `git clone --quiet --no-checkout <repo> <dir>/clone`. For a pull request, fetch both ends into the clone from the pull request's base repository (its `url` without `/pull/<n>`; in a fork's working copy that is not `origin`): `git -C <dir>/clone fetch <base-repo> pull/<n>/head <base-branch>`. For `<base-repo>`, use the URL of a remote in the user's repository that points at that repository, so its SSH or HTTPS access carries over, or the derived URL when none does.
3. If a resolved hash is missing from the clone after the fetch (the pull request was force-pushed meanwhile), resolve both again and fetch again. Then `git -C <dir>/clone checkout --quiet --detach <head-commit>`.
4. Reviewers cannot resolve branch names or use `gh` in the clone, so write the change to a file: `git -C <dir>/clone diff <base-commit>...<head-commit> > <dir>/target.diff`. Keep the user's comparison: three dots for a branch or pull request (the changes since they diverged), two dots when the user wrote a range with two (the difference between the two ends). Give both hashes in the brief.

## Use the clone

- Run the acceptance check in the clone, after any setup it needs: the clone has no ignored files, such as installed dependencies.
- Launch the reviewers with the clone as their working directory. It is `<root>` in `SKILL.md`.
- The rest of `SKILL.md` says what else changes for a clone: a second fingerprint under "Worktree fingerprint", no fixes under "Fix rounds", and the check before deleting it under "Report and clean up".
