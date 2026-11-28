---
name: intent-crystallizer
description: >-
  For scientific or oceanographic Python, MATLAB, or Fortran code only.
  MANDATORY BEFORE writing or editing such code when the user prompt is brief,
  underspecified, ambiguous, or lacks explicit grid/variable conventions or
  acceptance criteria. Prevents hallucinated scope and enforces silent codebase
  recon followed by a concise Micro-Contract.
---

# Intent Crystallizer

Turn vague or terse requests (e.g., "compute EKE", "optimize mixed-layer script", "fix the flux calculation") into an explicit, bounded execution contract **before** touching code.

## Step 1: Silent Context Recon (Do NOT Ask What Code Already Answers)

Before asking the user anything or proposing changes, inspect relevant scripts, headers, namelists, or dataset metadata (`ncdump -h`, `xr.open_dataset`, `.m` headers, Fortran `USE` modules) to determine:

| Dimension / Convention | What to Check in Existing Code / Data |
| :--- | :--- |
| **Array Memory Order** | Python `(t, z, y, x)` vs MATLAB/Fortran `(x, y, z, t)` |
| **Vertical Coordinate** | `z <= 0` upward (meters) vs `depth >= 0` downward vs pressure (`dbar`) vs sigma/s-level |
| **Horizontal Grid** | Longitude domain (`[-180, 180]` vs `[0, 360]`), staggered points (`rho/tracer`, `u`, `v`, `psi`, `w`), spherical vs Cartesian metrics (`dx, dy`) |
| **Land / Missing Mask** | `NaN`, `_FillValue`, `missing_value`, or explicit integer/logical `mask` (`1=wet, 0=dry`) |
| **Units & Equations** | SI (`m/s`, `kg/m^3`) vs practical (`cm/s`, `PSU`, `degC`); TEOS-10 (`gsw`) vs EOS-80 vs linear EOS |

## Step 2: Stop-or-Go Decision Table

Size the task first (use `right-sized-work` Step 0 if available). Trivial and clearly specified tasks skip Steps 2–3 entirely.

| Situation After Recon | Required Action |
| :--- | :--- |
| Task is trivial or already unambiguous (one-line fix, rename, clearly specified edit) | **GO SILENTLY**: No contract. Just do it. A contract here is itself ceremony. |
| Conventions & target files are clear from codebase, but the prompt was vague | **GO**: Output a <=8-line Micro-Contract in chat, then immediately execute end-to-end in the same turn (do not wait for approval). |
| Minor convention missing, standard oceanographic default is safe | **GO WITH EXPLICIT ASSUMPTION**: State the default in the Micro-Contract and execute without stalling. |
| >=2 mutually exclusive physical definitions (e.g., EOS-80 vs TEOS-10, which reference density, eddy = deviation from which mean) or destructive file/API choices exist | **STOP & ASK**: Ask **at most 3** concise, numbered multiple-choice questions (put recommended option first). Write zero code until answered. |

Under `task-orchestrator`, the main agent does this recon and the Micro-Contract **once** and passes the result to every worker; when `lean-sci-verification` is installed, read [`lean-sci-verification/references/orchestration.md`](../lean-sci-verification/references/orchestration.md).

## Step 3: Micro-Contract Template (<= 8 Lines)

When proceeding on an initially vague prompt, state this compact block first (in Chinese for the user), then execute in the same turn:

```markdown
**执行契约 (Micro-Contract)**
- **目标**: [一句话说明计算/修改的物理量或修复点]
- **涉及文件**: [精确白名单，绝不触碰名单外文件]
- **网格与物理约定**: [如: `(t,z,lat,lon)`, `z<0`向上, 陆地`NaN`掩膜, TEOS-10]
- **边界围栏 (Non-Goals)**: [不重构外围接口 / 不新增配置文件 / 不写测试套件]
- **单步验证**: [如: 取单时间步切片校验维度、掩膜与物理量级]
```

## Step 4: Scientific Scope Fence

Generic anti-drift rules (no adjacent refactors, no unrequested flags/config, reuse before creating, report narrowed scope) are in `right-sized-work` ("Scope: do what was asked"). Science-specific additions:

- **FORBIDDEN**: Changing function signatures, array dimension order, or output variable names/units shared across scripts or consumed by downstream plotting/analysis, unless the task requires it.
- **FORBIDDEN**: Silently changing a physical definition while "fixing" code (reference density, averaging window, climatology period, sign convention of fluxes).
- **REQUIRED**: Reuse the project's existing grid-metric, mask-loading, EOS, and constants code before writing new helpers.
- **REQUIRED**: If you restrict the computation (one region/year/level instead of all), say so in the final report.
