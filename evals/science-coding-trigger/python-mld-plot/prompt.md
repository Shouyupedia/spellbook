---
description: 请求写计算并绘制混合层深度的 Python 脚本，应加载 science-coding。
tags: [science-coding, positive]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

写一个 Python 脚本，从下面这个 ROMS 平均场文件里算混合层深度，并画出时间平均的分布图。

```text
netcdf KE_3km_avg_0001 {
dimensions:
    xi_rho = 802 ; eta_rho = 642 ; s_rho = 50 ; ocean_time = 30 ;
variables:
    double ocean_time(ocean_time) ; ocean_time:units = "seconds since 2000-01-01 00:00:00" ;
    float temp(ocean_time, s_rho, eta_rho, xi_rho) ; temp:units = "Celsius" ;
    float salt(ocean_time, s_rho, eta_rho, xi_rho) ;
    double h(eta_rho, xi_rho) ; double mask_rho(eta_rho, xi_rho) ;
}
```
