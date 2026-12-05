# 可优化技术调研（2026-11-23）

> 针对本项目：游戏内注入导出状态 + 外部计算实例 + 面板叠加层 + 候选搜索。
> 下面按「收益 / 成本」排序，附来源。

## 1. IPC：文件轮询 → 命名管道 / 共享内存（推荐）

现状：
```
calc_req.txt / calc_resp.txt 文件轮询，20ms 粒度
每次全量写请求、全量读响应
```

可选：
```
· 命名管道：请求/响应延迟低，实现成本中
· 共享内存：高频大流量最优，成本高
· 文件：适合松散批处理，延迟最高
```

来源：[Windows IPC 选型判断表](https://zenodo.org/records/21614713)

结论：如果以后要把 6 格搜索做到秒级，管道值得做；当前 5~9 秒瓶颈在模拟本身，不在 IO。

## 2. 状态导出：增量而非全量

现状：
```
每秒写 dsh_state.json + 每 5 秒写 dsh_world.bin（约 100KB）
```

可选：
```
· 只导出变化的怪物/变量
· world 只在「战斗相关字段」变化时写
```

收益：减少磁盘 IO 和计算实例的 reload 次数（现在每次 world 变化都会重载）。

## 3. 面板叠加层：分层窗口 + 按需重绘（推荐）

现状：透明分层窗口（已实现），但可能全量重绘。

可选：
```
· WS_EX_LAYERED + 每像素 alpha
· WS_EX_TRANSPARENT 点击穿透
· 用 WM_PAINT/定时器按需重绘，避免循环强制绘制
```

来源：
- [Python 透明穿透 GUI 绘制思路](https://www.volcengine.com/article/1000283)
- [置顶窗口导致游戏掉帧的优化](https://www.volcengine.com/article/3540842)
- [ImGui 透明父窗口掉帧案例](https://github.com/ocornut/imgui/issues/8753)

结论：如果面板有掉帧/闪烁，优先按这个方向改。

## 4. 缓存：文本文件 → SQLite（推荐，低成本）

现状：
```
calc_cache.txt 约 2.2MB / 5.8 万行
每次拟合权重都要全量解析（0.35 秒）
```

可选：
```
· SQLite 单表（key TEXT PRIMARY KEY, value）
· 拟合时直接 SQL 聚合，不用全量读文本
· 自带并发写保护，比现在的 .bak 自愈简单
```

收益：解析快、查询快、并发更稳；成本低。

## 5. 计算宿主：mkxp / 纯 Ruby（已试验，暂不采用）

```
· mkxp-z：真 RGSS 语义、无窗口可隐藏，但要 Ruby3 兼容补丁
  实测单次约 40ms，与 Game.exe 接近，收益不明显
· 纯 Ruby 壳：1.4ms/场，但状态复刻不全，数值不可信
```

来源：[mkxp-z](https://github.com/mkxp-z/mkxp-z)、[mkxp](https://github.com/Alex223124/mkxp)

## 6. 内存直读（不推荐）

```
用 ReadProcessMemory 读 Ruby 对象（RPG:: / Game_*）
  · Ruby 堆对象布局、GC 移动、版本差异
  · 每个游戏版本都要重新逆向
成本极高、风险大，不如注入导出
```

来源：[RGSS 内存读写讨论](https://fearlessrevolution.com/viewtopic.php?f=15&t=5736&sid=4a2bcec0105c06f33c374fbb7addc2e1&view=print)

## 7. 候选搜索：代理模型已上线

```
已完成：装备权重线性模型，recall@5 88.9%
可继续：
  · 加入「装备对」交互项（pairwise）
  · 用残差训练小 GBDT 修正线性预测
  · 在线学习：新结果自动进缓存并重拟合
```

来源：
- [多选背包 DP（Elden Ring 护甲）](https://informatika.stei.itb.ac.id/~rinaldi.munir/Stmik/2025-2026/Makalah2026/13524020_Stevanus%20Agustaf%20Wongso_Applying%20Dynamic%20Programming%20to%20the%20Multiple-Choice%20Knapsack%20Problem%20for%20Optimizing%20Armor%20Loadouts%20in%20Elden%20Ring.pdf)
- [装备组合遗传算法](https://repository.petra.ac.id/17362/1/Publikasi1_14010_2165.pdf)

## 建议顺序

```
1. SQLite 缓存（半天，稳、快）
2. 面板按需重绘（半天，体验）
3. 状态增量导出（一天，减少 IO）
4. 命名管道（可选，等 6 格搜索）
5. 代理模型加交互项（有空再说）
```
