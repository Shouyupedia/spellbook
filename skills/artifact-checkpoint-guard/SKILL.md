---
name: artifact-checkpoint-guard
description: >-
  For scientific or oceanographic Python, MATLAB, or Fortran work only.
  MANDATORY whenever creating files or saving data arrays in such a project,
  or running multi-step scientific data pipelines or model runs. Eliminates
  junk backup files, unsolicited status markdown, intermediate data dumps
  (.nc/.mat/.npz), and ceremonial mid-task pauses.
---

# Artifact & Checkpoint Guard

Prevent disk bloat, workspace pollution, and fragmented execution across Python, MATLAB, and Fortran workflows.

## 1. Forbidden Artifacts vs. Required Practice

| Category | STRICTLY FORBIDDEN | REQUIRED INSTEAD |
| :--- | :--- | :--- |
| **Source Backups & Status Docs** | `*_v2.*`, `*_bak.*`, `*_old.*`, `*.orig`; `CHECKPOINT.md`, `PROGRESS.md`, `SUMMARY.md`, `REPORT.txt` | Edit in-place; summary goes in the chat reply (same as `right-sized-work` "Files: leave no litter"). |
| **Conversational Checkpoints** | Stopping every 1–2 file edits to announce "Checkpoint reached" or ask to continue | Execute all agreed steps continuously in one cohesive flow until task completion. |
| **Debug Data Dumps** | Dumping `step1_filtered.nc`, `debug_u.mat`, `tmp_arr.npz`, `fort.99` mid-pipeline | Pass arrays in-memory or keep lazy computation graphs; delete any scratch file before exit. |
| **Debug Figures** | Saving `check_sst.png`, `debug_section.fig`, quick-look plots into the project for self-inspection | Print scalar diagnostics instead. Save figures only when the user asked for plots, to the requested path. |
| **Renamed Evasions** | Same content under a different name/extension (`progress.log`, `status.txt`, `run_notes.org`) | The ban is on the file's *purpose*. Put it in the chat reply. |

**Pre-finish sweep**: Before the final reply, list files you created or modified (`git status`, or a directory listing if not a git repo). Every new file must be part of the deliverable; delete the rest.

**Orchestration progress records** (`task-orchestrator` "Run directory", `right-sized-work` "Files: leave no litter"): keep them in the orchestrator's run directory, the agent's scratch/brain directory or system temp only—**never inside the project tree, even in a git-ignored path**. Science project trees are often synced to HPC or shared drives where ignored files still travel.

## 2. Language-Specific I/O & Persistence Guardrails

### Python (`xarray`, `netCDF4`, `numpy`, `dask`)
- Keep multi-stage diagnostics in memory or as lazy `xarray`/`dask` graphs; materialize/write to disk **only** at the final requested output stage.
- When writing final NetCDF outputs, preserve coordinate attributes/units and clean `_FillValue` encoding rather than dumping raw unlabelled arrays.

### MATLAB (`.mat`, binary I/O)
- **STRICTLY FORBIDDEN**: Bare `save('filename.mat')` without explicit variable names—this dumps the entire interactive workspace (often tens of GBs of 4D ocean fields).
- **REQUIRED**: When saving is requested, pass exact variable names: `save(out_file, 'eke', 'lon', 'lat', '-v7.3')` (use `-v7.3` only when arrays >2 GB or HDF5 chunking is needed; standard MAT otherwise).

### Fortran (Ocean Models & Numerical Solvers)
- **STRICTLY FORBIDDEN**: Lowering `nhis` / `nrst` / `dumpFreq` namelist intervals to dump frequent 3D/4D history/restart files for routine code edits, or inserting unrequested `write(unit)` full-field binary dumps inside time loops.
- The model's **own** restart/history mechanism is the checkpoint system—never build a second one alongside it. Leave existing restart settings untouched unless the task is about them.
- Keep build artifacts (`.o`, `.mod`, executables) inside the project's designated build directory.

### Large Runs / HPC Jobs
- Do not submit, cancel, or resubmit batch jobs (`sbatch`, `qsub`, `scancel`) or launch multi-hour runs unless the user asked. Prepare the command and state it instead.

## 3. Legitimate Checkpoint Admission Gate

Implement runtime state/data checkpointing **ONLY IF** at least one condition holds:
1. The user explicitly asks for checkpoint/restart or caching support.
2. The job is a genuinely long-running batch loop (e.g., multi-decade high-resolution archive processing or heavy iterative inversion, roughly >10 minutes per run) where losing progress on failure is costly.

When admitted, enforce **all three rules**:
- **Rolling Overwrite**: Keep at most `latest` (and `best` if optimizing)—overwrite in place rather than accumulating `ckpt_0001`, `ckpt_0002`, ...
- **Isolated Path**: Write only to an existing output/cache folder the project already uses for run products (e.g., `outputs/cache/`) or system temp, never the project root or source directories.
- **Atomic Write**: Write to a temporary filename `*.tmp` and rename to target so interrupted writes never corrupt the checkpoint.
