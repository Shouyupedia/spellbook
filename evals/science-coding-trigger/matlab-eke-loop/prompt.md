---
description: 请求优化处理海洋模式输出的 MATLAB 脚本，应加载 science-coding。
tags: [science-coding, positive]
plugins: ["../../.."]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
disallowed_tools: [Agent, TaskStop]
---

下面这段 MATLAB 脚本用 ROMS 输出算表层动能，跑得太慢。帮我优化一下，结果不能变。

```matlab
clear;clc;
filepath = 'D:/ROMS_Output/KE_3km/';
file = dir([filepath, 'KE_3km_avg_*']);
grd = get_roms_grid([filepath, file(1).name]);
%%
ke = nan([size(grd.lon_rho), length(file)]);
for t = 1:length(file)
    u = ncread([filepath, file(t).name], 'u');
    v = ncread([filepath, file(t).name], 'v');
    for i = 2:size(grd.lon_rho, 1) - 1
        for j = 2:size(grd.lon_rho, 2) - 1
            ur = 0.5 * (u(i - 1, j, end, 1) + u(i, j, end, 1));
            vr = 0.5 * (v(i, j - 1, end, 1) + v(i, j, end, 1));
            ke(i, j, t) = 0.5 * (ur ^ 2 + vr ^ 2);
        end
    end
end
```
