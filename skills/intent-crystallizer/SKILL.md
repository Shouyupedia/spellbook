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

Turn vague or terse requests (e.g., "compute EKE", "optimize mixed-layer script", "fix the flux calculation") into an explicit, bounded execution contract before touching code.

## Step 1: Silent Context Recon

Before asking questions or proposing edits, inspect relevant scripts, callers, headers, namelists, or dataset metadata (`ncdump -h`, `xr.open_dataset`, `.m` headers, Fortran `USE` modules)—inferring axis meaning from actual data and callers rather than language defaults alone:

| Convention | What to Check in Code / Data |
| :--- | :--- |
| **Axis & Memory Order** | Dataset dimension order and language layout, e.g., `(t, z, y, x)` vs `(x, y, z, t)` |
| **Vertical Coordinate** | `z <= 0` upward (m) vs `depth >= 0` downward vs pressure (`dbar`) vs sigma/s-level |
| **Horizontal Grid** | Longitude range (`[-180, 180]` vs `[0, 360]`), staggered points (`rho/tracer`, `u`, `v`, `psi`, `w`), spherical vs Cartesian metrics (`dx, dy`) |
| **Land / Missing Mask** | `NaN`, `_FillValue`, `missing_value`, or integer/logical `mask` (`1=wet, 0=dry`) |
| **Units & Equations** | SI (`m/s`, `kg/m^3`) vs practical (`cm/s`, `PSU`, `degC`); TEOS-10 (`gsw`) vs EOS-80 vs linear EOS |

## Step 2: Decision Table

Size the task first (`right-sized-work` Step 0 when installed):

| Situation After Recon | Action |
| :--- | :--- |
| Trivial or unambiguous (one-line fix, rename, clearly specified edit) | Execute directly without a Micro-Contract. |
| Prompt was brief, but target files and conventions are clear from the codebase | Print a <=8-line Micro-Contract, then execute end-to-end in the same turn without waiting for approval. |
| Minor convention missing and a standard oceanographic default is safe | State the default in the Micro-Contract and execute immediately. |
| >=2 mutually exclusive physical definitions remain unresolved (e.g., EOS-80 vs TEOS-10, reference density, or eddy = deviation from which mean for EKE) or a destructive file/API choice exists | Ask at most 3 numbered multiple-choice questions (recommended option first) and wait before editing code. |

Under `task-orchestrator`, the main agent performs this recon and Micro-Contract once and passes the resolved conventions to every worker; when `lean-sci-verification` is installed, read [`lean-sci-verification/references/orchestration.md`](../lean-sci-verification/references/orchestration.md).

## Step 3: Micro-Contract Template (<= 8 Lines)

When proceeding on an initially vague prompt, state this block first (in Chinese when replying in Chinese), then execute in the same turn:

```markdown
**执行契约 (Micro-Contract)**
- **目标**: [一句话说明计算/修改的物理量或修复点]
- **涉及文件**: [精确白名单，不触碰名单外文件]
- **网格与物理约定**: [如: `(t,z,lat,lon)`, `z<0`向上, 陆地`NaN`掩膜, TEOS-10]
- **边界围栏 (Non-Goals)**: [不重构外围接口 / 不新增配置文件 / 不写测试套件]
- **单步验证**: [如: 取单时间步切片校验维度、掩膜与物理量级]
```

## Step 4: Scientific Scope Fence

Generic anti-drift rules are in `right-sized-work` (`"Scope: do what was asked"`). Science-specific rules:

- Keep shared function signatures, array dimension orders, and output variable names/units unchanged unless the task requires changing them.
- Do not silently alter a physical definition while fixing code (reference density, averaging window, climatology period, flux sign convention).
- Reuse the project's existing grid-metric, mask-loading, EOS, and constants helpers before writing new ones.
- If you restrict the computation (one region, year, or level instead of all), state that restriction in the final report.
