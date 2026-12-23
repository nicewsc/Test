# 下一步 TODO（2026-12-23 · core 会话输出）

> 完整历史背景见 `mota/panel/TODO.md`。
> 本文只回答「接下来做什么、从哪一行开始」。

---

## 一、今天做完的（2026-12-23，按时间顺序）

```
① ActorView 的 buff 方法改读 var232（motaSave297 修好）
   ActorView.check_buff / get_buff_time / get_buff_lv 原来读 states_turn，
   真数据在 $game_variables[232]。ActorView 加 src 参数 → 委托 GameActor。
   影响：279 的 239 集火号令（get_buff_time(12)）之前不触发 → emakedamage
   没乘 1.1 → etd 1207 vs 1340 → damage 21601 vs 26042。修完 297: 18/18。

② 暗绘(var388) / 崩裂禁锢(var303)：96098059:190-211
   live 快照换到地图 224，var303 非空 → 之前 raise。
   388[map_id] 每项 [evid, atk, pdef, hp上限] → ea=atk, ed=pdef, hp=min(...)
   303[map_id] 每项 [evid, atk%, pdef%] → ea*=%, ed*=%
   live 地图 224 → 32/32。

③ marshal_reader 负数变长整数解码（33 条差一次修掉）
   Ruby 负数(c>=252)：读 (256-c) 字节无符号小端 - 2^(8n)
   原实现 signed=True：最高位没置 1 时变成正数（-227 → +29）
   现场：motaSave170 @dex_plus=-227 core 读 29 → md 1148≠892 → eid 128
   damage -405 vs 1137。修完 170: 13/13，170/171/172 共 33 条归零。
   test_marshal 加 4 个样例。

④ 参数技能（雪葬 229 系）公共尾巴：mturn 链式施法
   rxdata 75381327:1741-1753 的公共尾巴（spcost*first/success_magic/
   afterevent[101]/!sw274 时 mturn+=1 再 return my_skill）
   core 的 229/242/273/335/336/357 分支没有 → _my_skill_tail  helper。
   全量 59 → 41：223 地图 156 18→2、181 地图 124 1→0、166 地图 102 2→1

⑤ 雪葬 229 的斩杀 debuff（motaSave167 修好）
   player_end_debuff 缺 when 229 #雪葬斩杀（script_118 技能效果处理:97-100）
     if @ebkb[@rtarget]==0 && @ehp[@rtarget]>0 && @ehp[@rtarget]/@emaxhp[@rtarget] < i[2]
       @ehp[@rtarget]=0
     end
   + 229 单目标出口的 @mdebuff.push([3,229,0.08,0,false])（rxdata 75381327:1611-1613）
     之前挂在 len(a)>3 里（a='600-25-1' 只有 3 段）→ 没 push
   → 167 18/18；全量 41 → 13
```

## 二、当前状态（2026-12-23 收尾时）

```
gold:       覆盖度 172/174（2 skipped is Ruby 自身崩）、跨存档 342/342
live:       22/22（快照已从地图 225 换到 224，又换过一次）
unittest:   117 OK (1 skipped)
全量扫描:   5592 只、一致 5579、差异 13（1 个存档：motaSave281）
```

## 三、剩余 13 条差异（1 个存档）

```
motaSave281 地图 188  差 13
  eid=228 core 10926 vs ruby 10837
  eid=235 68687 vs 68178
  eid=236 67631 vs 67270
  eid=234 17877 vs 17527
  eid=225 2193 vs 2125
  （spcost/turncount 基本一致，turncount 都 3）
```

## 四、最近在查的：motaSave281 的 228（地图 188）

```
玩家 mfight = [242]（雪葬LV2），var284=226，sw206=True
core: damage=10926 turncount=3 spcost=35 mturn=2
ruby: damage=10837 turncount=3 spcost=34.205 mturn=4

mdebuff 一致：[[1,522,1.0,0,True],[5,47,'6-250-50',0]]
eskill [{82:'30'}]、ehp [-170.7486572386442] 一致；ecombo/ma/md/mshield 一致。

线索：
  · spcost 34.205 带小数 → 看是不是 first != 1 的调用 / rmcost 输入不同
  · mturn 2 vs 4 → 242 的 tail 之后 my_skill 调用次数不一样
  · mfight 只有 [242]（size=1）：tail 的 mturn+=1 → 1 不 < size →
    `return my_skill if @mturn < @mfight.size` 不触发 → return true。
    之后 cal_enemy 每一步的 mturn 要和 ruby 对齐看。
```

## 五、其他没看的（按收益）

```
· 地图 156 还剩 2 条（今天从 18→2，可能同类别的尾巴）
· 地图 188 差 13（eid 234 / 236，差 350 左右）
· 地图 65 / 76 / 102 / 145 还没动
· 地图 225（旧 live 快照）现在还在扫描集里吗？—— 注意 live 快照地图会随游戏存档变
```

## 六、调试工具（在 .tmp，用完可删）

```
scan_saves  已收进 mota/core/tools/scan_saves.py
  python -m mota.core.tools.scan_saves [--only 94,167] [--start N --limit N]
  退出码 0=全一致、1=有差异
本轮的注入脚本（battle_ref.rb 要 .dbgbak 备份后还原）：
  .tmp/inject_tc167d.py / inject_mt118.py   TracePoint 抓 @turncount/@mturn 变化
  .tmp/trace_core118.py                      sys.settrace 抓 core 值变化
  .tmp/gen_r*.py                             从 Scripts.rxdata 读 script 原始行
  .tmp/inject_dxc.py                         对比 ruby instance_variables vs core attrs
```

## 七、经验（这轮踩的）

```
· ruby 的脚本是 Scripts.rxdata 里 inflate 出来的；_archive/out/scripts 是旧的
  另一个版本（75381327 行数 1896 vs 3791）——对不上时以 rxdata 为准。
· TracePoint 的 t.path 是 ASCII-8BIT，用 .include?('中文') 会抛
  Encoding::CompatibilityError（被 rescue Exception 吞掉 → 空日志）。
  改用 t.lineno 过滤。
· Ruby 的负数 marshal integer：signed=True 是错的（−227 编码 ff 1d）。
· ActorView 是 M2 的旧占位：fields 拷贝了 states/states_turn，但真正源是
  var232 —— 用 src 委托 GameActor 的方法就不会再错。
```

## 八、备忘：全游戏最优路径的可行性（2026-12-23 记录）

详细见 `handoff/全游戏最优路径可行性.md`。要点：

- 战斗无随机（rand 0 次）→ 可以做精确比较。
- 但现在只有「单场代价函数」：`state + 怪物 → damage/spcost/turncount`。
- 还缺三层：① 事件解释器（门/钥匙/开关/宝箱/剧情，RPG Maker event command）
  ② 状态转移（经验→升级、装备、变量）③ 搜索（状态空间 + dominance 剪枝）。
- 现状：`mota/panel/plan.py` 已有单图 micro planner，但伤害用 `rules.damage`
  的经验模型，不是 core 精确核。
- 路线：L1 core 接进 plan.py（小，先做）→ L2 单图最优（资源约束最短路）
  → L3 跨图（事件解释器）→ L4 全游戏（分章 + beam/DP）。
