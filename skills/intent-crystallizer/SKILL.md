---
name: intent-crystallizer
description: "Use before editing scientific MATLAB, Python, or Fortran when the target, scientific definition, or grid convention is unclear. Trace the project, producer and consumer scripts, grid, and units before deciding whether to proceed or ask."
---

# Resolve scientific intent before editing

A short prompt is not necessarily ambiguous. Look for the answer in the target project before asking, and check only what could change the requested result.

## Trace the target

1. **Run and stage.** Several dated folders can hold a script with the same name. Start from the active run and its neighboring scripts; an `Archived*` folder, a `_V2` copy, or another resolution is evidence, not the edit target. If two runs still fit, ask which one instead of editing both or picking the newest.
2. **Producer to consumer.** Follow one field from the script that writes it to the script that reads it, for example the `save` in `Process_bry_east.m` and the `load` in `Make_bry.m`, or what a `Plot_*` script loads. This separates a change to the computation from a change to the output format or the figure alone.
3. **Actual metadata.** Use `ncinfo`, `whos -file`, `ncdump -h`, or `xarray` dimensions and attributes. If the data is unavailable, say which convention rests on source code only; do not claim you verified it.

| If the result depends on… | Resolve before editing |
| :--- | :--- |
| Grid, depth, or interpolation | Dimension names, lengths, and order as read; staggered points (`rho/u/v/psi`, `s_rho/s_w`); depth sign; which axis a `flip` or `squeeze` changes; metrics, longitude wrap, and mask or fill values where relevant. |
| Time or file selection | Time variable, units, epoch, calendar, records per file, and the requested period. Do not carry a record stride or reference date over from another run. |
| Scientific definition | Quantity, units, EOS, sign, reference level or density, and averaging method. For EKE identify the anomaly reference; for MLD the threshold and reference depth. An optimization keeps the existing definition. |
| Deliverable | Target file or figure, downstream variable names, precision, and axes. For a figure, the projection, limits, and colormap of the plots it sits beside. |

## Decide whether to ask

- **Clear goal and target:** Edit directly. A rename or a plot-label change does not need a grid questionnaire.
- **Brief goal, resolved from evidence:** State a micro-contract of at most eight lines in Simplified Chinese unless asked otherwise, then execute in the same turn. Include the target, the convention that matters, what stays unchanged, and one check. State a reversible assumption instead of waiting on it.
- **Unresolved choice that changes the science or risks data:** Ask up to three focused questions and wait before editing, for example “EKE 的扰动是相对这次运行的时间均值，还是相对月气候态？” Recommend an option if the code supports one. Never guess a definition, a target run, or permission to overwrite an existing dataset.

A micro-contract after tracing a request to optimize an east-boundary velocity interpolation:

```text
目标：减少东边界 u 垂向插值的临时数组。
文件：只改 20260207_NP_9km/ProcessData/C_Process_bry_east.m 的 U 段。
保持：插值和填值方法、层序及精度不变；D_Make_bry.m 仍读取 u_east、ubar_east。
验证：取同一时次的东边界剖面，对比改前改后的湿点差值与缺测位置。
```

If only part of the deliverable can be completed, report that limit; a small verification slice does not narrow the requested output. Under `task-orchestrator`, the main agent resolves intent once and passes it to every worker; when `lean-sci-verification` is installed, follow its [science orchestration reference](../lean-sci-verification/references/orchestration.md).
