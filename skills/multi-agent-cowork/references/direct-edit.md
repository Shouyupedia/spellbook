# Direct edit

Read this before you change a project file yourself. It belongs to "Direct edit" in `SKILL.md`.

A direct edit is a change of a few lines that you make and review yourself: no worker, no question about models, no independent review. `scripts/tree-state.py direct` measures the change against a fixed limit: 2 files, 10 added lines, 10 deleted lines. A change over the limit does not stay: you undo it, and a `WORK` worker makes it in the full flow.

## When it applies

Make a direct edit only when ALL of these hold:

- **The whole request fits.** Everything the user asked for in this request stays within the limit. Never split a request, and never take the small part of a larger one.
- **The change is known.** You can name the lines to change before you edit, after reading no more than the files you will change. No design decision is open.
- **Existing files only.** The edit creates, deletes, renames and moves no file. You stage nothing and commit nothing.
- **Git can measure it.** The project is a Git working tree. Outside Git nothing measures the edit.
- **No worker is open.** In a run of the full flow every change goes to a `WORK` worker, a one-line fix after a review included.
- **The user did not ask for more.** A request for workers or for an independent review means the full flow.

When one of them fails, or you are unsure, use the full flow.

## Steps

1. Tell the user in one line that you make this change yourself as a direct edit. A direct edit needs no task list.
2. Create the exchange directory `<dir>`, and record the tree of the repository root `<root>`. Keep the three hashes it prints. On exit `3`, do what its message says. On exit `1`, nothing can measure the edit: use the full flow.

   ```sh
   mkdir -p "$HOME/.cache/multi-agent-cowork/herdr" && mktemp -d "$HOME/.cache/multi-agent-cowork/herdr/run.XXXXXX"
   python3 <skill-dir>/scripts/tree-state.py record <root> <dir>
   ```
3. Make the edit.
4. Measure the edit before you run anything that writes files:

   ```sh
   python3 <skill-dir>/scripts/tree-state.py direct <root> <dir> <the three hashes>
   ```

   - Exit `0`: the change is within the limit, and its patch follows the verdict line.
   - Exit `4`: the change is over the limit, and the reasons follow. Go to "Over the limit".
   - `unchanged`: the measurement does not see your edit. Undo the edit. If the record came after it by mistake, start again at step 2; otherwise use the full flow.
5. Review the patch. It must hold the change you intended, and nothing else.
6. Run the narrowest command that proves the change once: a named test, a build, or the command the change affects.
7. Measure again with the same three hashes: the command can write files too. The patch must be the one you reviewed. A path the command wrote is part of the change: delete a file it created, and undo its change to an existing file with your edit tool, then measure again. On exit `4`, go to "Over the limit".
8. If the patch or the command shows a fault, correct it and repeat steps 4 to 7. The limit covers the whole edit, corrections included.
9. Delete `<dir>` and report as "Final summary" in `SKILL.md` describes. Say that you made and reviewed the change yourself, with no independent review. Quote the verdict line of the last measurement, and give the command you ran with its result, or say that no command proves the change.

## Over the limit

Do this when a measurement exits with `4`, and when you see while editing that the change needs more than the limit allows:

1. Undo your edit with your edit tool, and delete the files that your command created. Never undo with a Git command such as `git restore`, `git stash` or `git reset`: Git also discards the user's uncommitted work in those files.
2. Run `python3 <skill-dir>/scripts/tree-state.py changes <root> <dir> <the three hashes>`. Repeat both steps until it lists no file you touched. A path you did not touch was changed by someone else: tell the user.
3. Tell the user that the change is larger than a direct edit. Then run the full flow from "Flow" in `SKILL.md`, in which a `WORK` worker makes the whole change.
