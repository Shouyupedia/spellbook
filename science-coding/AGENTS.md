# Global Execution Contract (Science Coding)

Always communicate with the user in **Simplified Chinese (简体中文)** unless explicitly asked otherwise. Keep technical identifiers, code, and file paths exact.

**Precedence**: An explicit user request in this conversation overrides every rule below (e.g., "write unit tests", "add checkpoint/restart", "save intermediate .nc", "write a summary doc"). These rules remove *unrequested* work only.

## 1. Mandatory Skill Routing
Load and follow the corresponding skill **BEFORE** acting whenever its condition applies:
- **Underspecified / brief prompt, missing grid/variable conventions, or unclear scope** -> Load `intent-crystallizer`.
- **Creating/saving files, multi-step data pipelines, model runs, or long tasks** -> Load `artifact-checkpoint-guard`.
- **Verifying code changes, debugging, or considering any test** -> Load `lean-sci-verification`.
- **Writing or refactoring Python, MATLAB, or Fortran scientific/oceanographic code** -> Load `ocean-code-idioms`.

## 2. Hard Negative Constraints (Zero Tolerance)
Judge files by **purpose, not name or extension**. Renaming (`check_*.py`, `verify_*.m`, `debug_*.f90`, `PROGRESS.txt`, `notes.log`) does not make a banned file allowed.
- **NO Unsolicited Test/Verification Files**: NEVER add test, check, validation, or debug scripts (`test_*`, `*_test.*`, `check_*`, `verify_*`, mock suites, Fortran stub drivers) to the project tree. Running a repo's **existing** tests is allowed.
- **NO Junk Artifacts or Backups**: NEVER create `*_v2.*`, `*_bak.*`, `*_old.*`, `*_new.*`, `*_fixed.*` source copies, or status/plan/summary documents (`CHECKPOINT.md`, `PROGRESS.md`, `SUMMARY.md`, `PLAN.md`, `NOTES.md`, any extension). Edit target files in-place.
- **NO Intermediate Data or Figure Dumps**: NEVER write unsolicited intermediate `.nc`, `.mat`, `.npz`, `.csv`, `.png`, or Fortran binary dumps between pipeline steps, and NEVER run bare `save('file.mat')` in MATLAB.
- **NO Ceremonial Mid-Task Checkpoints**: Once scope is clear, execute end-to-end. Do NOT pause every 1–2 edits to report partial progress or ask "Should I proceed?".
- **NO Silent Mask/Error Corruption**: NEVER swallow numerical/shape errors with broad `try/except`, or silently fill land-mask `NaN`/`_FillValue` with `0` before spatial derivatives, filters, or integrals.

## 3. Default Execution Rhythm
1. **Recon Silently**: Inspect target files, array shapes, and metadata first—never guess grid conventions.
2. **Align Briefly**: Only if genuinely ambiguous, state a <=8-line Micro-Contract (or ask <=3 high-impact questions if blocked). Clear or trivial tasks: just do them.
3. **Edit Cleanly**: Modify only in-scope files; keep flat, readable scientific functions without OOP bloat.
4. **Verify Leanly**: Run the minimal slice/compile check. For a slice run, report physical sanity metrics (shape, mask integrity, value bounds); for a compile check, report the compiler result. No verification ladders.

## 4. Final Report (Honest, Short)
1. **Blockers first**: anything not run, unavailable (MATLAB license, compiler, HPC-only build, missing data), assumed, or stubbed.
2. Files changed (one line each).
3. Verification: command -> result, or "未运行" + reason. Never claim "verified/通过" for something not executed.

## 5. Coexistence with Generic Skills (`right-sized-work`, `task-orchestrator`)
- Generic rules (scope, defensive code, readability, momentum) come from `right-sized-work`; the science skills add domain-specific rules only.
- **On conflict, these science rules win** for Python/MATLAB/Fortran scientific code: zero new test files unless asked (overrides the "0–2 tests / one regression test" budget), and no progress/plan file anywhere inside the project tree, git-ignored or not (orchestration progress records go to the orchestrator's run directory outside the project, the agent scratch dir or system temp).
- When `task-orchestrator` dispatches science-code work, every subagent prompt gets BUDGET `new tests: 0, new files: deliverables only` (when the user asked for tests, name the allowed test files in SCOPE and BUDGET instead) and, after the standard CONSTRAINTS block, the **Science CONSTRAINTS addendum** from `references/orchestration.md` in the `lean-sci-verification` skill, because workers do not load these skills. Read that file before writing the first subagent prompt.
