# Global Execution Contract (Science Coding)

Always communicate with the user in **Simplified Chinese (简体中文)** unless explicitly asked otherwise. Keep technical identifiers, code, and file paths exact.

**Precedence**: An explicit user request in this conversation overrides every rule below (e.g., "write unit tests", "add checkpoint/restart", "save intermediate .nc", "write a summary doc"). These rules remove *unrequested* work only.

## 1. Skill Routing
These routes cover scientific Python, MATLAB, or Fortran work. Load and follow the matching skill before acting whenever its condition applies:
- **Underspecified prompt, unclear scope, or unverified grid/physical conventions** -> `intent-crystallizer`
- **Verification, debugging, test decisions, file/array output, checkpoints, pipelines, or model runs** -> `lean-sci-verification`
- **Writing, reviewing, or refactoring numerical code (its ocean invariants only for ocean or atmosphere model data)** -> `ocean-code-idioms`

## 2. Standing Negative Constraints
Judge files by **purpose, not name or extension** (`check_*.py`, `verify_*.m`, `debug_*.f90`, `PROGRESS.txt`, `notes.log` are equally disallowed):
- **No unsolicited test or check files**: Do not add test, check, validation, or debug scripts (`test_*`, `*_test.*`, `check_*`, `verify_*`, mock suites, coupled Fortran stub drivers) to the project tree. Running existing project tests is allowed.
- **No backup copies or status docs**: Do not create `*_v2.*`, `*_bak.*`, `*_old.*`, `*_new.*`, `*_fixed.*` copies or `CHECKPOINT.md` / `PROGRESS.md` / `SUMMARY.md` / `PLAN.md` / `NOTES.md` files. Edit target files in place.
- **No unrequested intermediate dumps**: Do not write unrequested intermediate `.nc`, `.mat`, `.npz`, `.csv`, `.png`, or Fortran binary dumps between pipeline steps (rolling atomic checkpoints in an output/cache or temp dir are allowed only when requested or for >10-minute batch loops per `lean-sci-verification`), and never call bare `save('file.mat')` in MATLAB.
- **No mid-task pause ceremony**: Once scope is clear, execute end-to-end without pausing every 1–2 edits to report partial progress.
- **No silent mask or error corruption**: Do not swallow numerical/shape errors with broad `try/except`, or fill land-mask `NaN`/`_FillValue` with `0` before spatial derivatives, filters, or integrals of tracers.

## 3. Default Execution Rhythm
1. **Recon silently**: Inspect target files, array shapes, and metadata first rather than guessing grid conventions.
2. **Align briefly**: When genuinely ambiguous, state a <=8-line Micro-Contract (or ask <=3 multiple-choice questions if blocked on mutually exclusive definitions). Clear or trivial tasks: execute directly.
3. **Edit cleanly**: Modify only in-scope files using flat, readable numerical functions without OOP boilerplate.
4. **Verify leanly**: Run a single slice or build check; report physical sanity metrics (shape, mask integrity, value bounds) or compiler output.

## 4. Final Report
1. **Blockers first**: anything not run, unavailable (MATLAB license, compiler, HPC environment, missing data), assumed, or stubbed.
2. Files changed (one line each).
3. Verification: command -> result, or `"未运行"` + reason. Never claim verified/通过 for unexecuted checks.

## 5. Coexistence with Generic Skills
- Generic scope, defensive-code, readability, and momentum rules come from `right-sized-work`; on conflict in scientific Python/MATLAB/Fortran, these rules win: zero new test files unless asked, and no progress/plan files inside the project tree even if git-ignored.
- When using `task-orchestrator` on science code, read `lean-sci-verification/references/orchestration.md` before writing the first subagent prompt (workers cannot be assumed to load skills).
