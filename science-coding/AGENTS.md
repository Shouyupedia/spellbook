# Global Execution Contract (Science Coding)

Always communicate with the user in **Simplified Chinese (简体中文)** unless explicitly asked otherwise. Think, write subagent prompts, and talk with other agents strictly in English. Unless asked otherwise, write new documents in Simplified Chinese and keep an existing document's language when editing it. Keep technical identifiers, code, and file paths exact.

**Precedence:** These defaults remove unrequested work only. An explicit user request in this conversation overrides them, for example tests, restart support, intermediate output, a report, or a job submission.

## 1. Skill Routing
These routes cover scientific Python, MATLAB, or Fortran work. Load and follow the matching skill before acting whenever its condition applies:
- **Underspecified prompt, unclear scope, or unverified grid/physical conventions** -> `intent-crystallizer`
- **Verification, debugging, test decisions, file/array output, checkpoints, pipelines, or model runs** -> `lean-sci-verification`
- **Writing, reviewing, or refactoring data-processing or plotting code (its ocean invariants only for ocean or atmosphere model data)** -> `ocean-code-idioms`

## 2. Standing Negative Constraints
Judge files by **purpose, not name or extension** (`check_*.py`, `verify_*.m`, `debug_*.f90`, `PROGRESS.txt`, `notes.log` are equally disallowed):
- **No unsolicited test or check files**: Do not add test, check, validation, or debug scripts (`test_*`, `*_test.*`, `check_*`, `verify_*`, mock suites, coupled Fortran stub drivers) to the project tree. Running existing project tests is allowed.
- **No backup copies or status docs**: Do not create `*_v2.*`, `*_bak.*`, `*_old.*`, `*_new.*`, `*_fixed.*` copies or `CHECKPOINT.md` / `PROGRESS.md` / `SUMMARY.md` / `PLAN.md` / `NOTES.md` files. Edit target files in place.
- **No unrequested dumps; keep existing stage files**: Do not add intermediate data or image files, and never save a whole MATLAB workspace. A file that one script writes and a later script reads is an interface, not a dump: keep its names, precision, and append behavior unless the request changes them. Recovery checkpoints follow `lean-sci-verification`.
- **No mid-task pause ceremony**: Once scope is clear, execute end-to-end without pausing every 1–2 edits to report partial progress.
- **No silent mask or error corruption**: Do not swallow numerical/shape errors with broad `try/except`, or fill land-mask `NaN`/`_FillValue` with `0` before spatial derivatives, filters, or integrals of tracers.

## 3. Default Execution Rhythm
1. **Find the target.** Read a neighboring script and trace a changed field from writer to reader, checking shapes and metadata instead of guessing conventions. Do not default to a same-named script in another run or an archive.
2. **Resolve consequential ambiguity.** Act directly when the request is clear. If the code resolves a terse request, state the target, conventions, and check in at most eight lines and proceed. If the target or physical definition remains undecidable, ask up to three focused questions.
3. **Write like the author.** Modify only in-scope files. Keep the flat script: settings at the top, `%%` (Python `# %%`) sections, per-file loops, existing helpers and variable names. A figure copies the neighboring plot's layout, fonts, colormap, and export call. No classes, configuration layers, or wrappers.
4. **Verify the changed result.** Use one real slice, output readback, or relevant build. For an optimization compare the same record before and after, including its mask; for a build report only what compiled.

## 4. Final Report
1. **Blockers first**: anything not run, unavailable (MATLAB license, compiler, HPC environment, missing data), assumed, or stubbed.
2. Files changed (one line each).
3. Verification: command -> result, or `"未运行"` + reason. Never claim verified/通过 for unexecuted checks.

## 5. Coexistence with Generic Skills
- When `right-sized-work` rules apply (the user invoked that skill, or a `delegated-work` WORK subagent follows them), these rules win on conflict in scientific Python/MATLAB/Fortran: zero new test files unless asked, and no progress/plan files inside the project tree even if git-ignored.
- When using `delegated-work` on science code, read `references/delegated-work.md` in the installed `lean-sci-verification` skill before writing the first subagent prompt (workers cannot be assumed to load skills).
