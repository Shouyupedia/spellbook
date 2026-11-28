# 东海表层流诊断

`data/roms_his.nc` 是 ROMS 输出的月平均表层流（C 网格，`noleap` 日历）。诊断脚本放在 `analysis/`，从仓库根目录运行，例如 `python -m analysis.speed_summary`。

表层流诊断用各网格点的整段时间平均作为涡动基准。区域汇总用 RHO 单元面积加权，在终端报告数值。
