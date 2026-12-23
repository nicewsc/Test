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
```

## 二、当前状态（2026-12-23 收尾时）

```
gold:       覆盖度 172/174（2 skipped is Ruby 自身崩）、跨存档 342/342
live:       22/22（快照已从地图 225 换到 224，又换过一次）
unittest:   117 OK (1 skipped)
全量扫描:   5592 只、一致 5551、差异 41（7 个存档）
```

## 三、剩余 41 条差异（7 个存档）

```
motaSave94  地图 65   差 12    eid 73 强哥布林(4) / 68 玛荷托拉祭司(22/23) / 74 萨满祭司(8/10/26)
motaSave116 地图 76   差 3     eid 42 夜魇战兵(13) 等
motaSave166 地图 102  差 1
motaSave167 地图 102  差 5     eid 118 恐怖之种(44) x4 + eid 130 恐怖之芽(30/44)
motaSave191 地图 145  差 5
motaSave223 地图 156  差 2
motaSave281 地图 188  差 13    死亡人形 236 67631 vs 67270 / 背叛人形 234 17877 vs 17527
```

## 四、最近在查的：motaSave167 eid=118（还没修完）

```
118 恐怖之种:10-30（技能 44 法力燃烧）
  core: damage=-114 turncount=3 spcost=35
  ruby: damage=-76  turncount=2 spcost=25

已查明：
· 玩家 mfight = [229, 0 x 8, 28]，mturn 0 → 229。
· 缺的「229 公共尾巴」今天已修（上面 ④），修完后 mturn 与 ruby 对齐
  （tc=1 时 mturn=2 一致），但 damage 数字没变。
· ruby 轨迹（rxdata 115）：
    tc=1 mturn=2 ehp 1770.33
      → ehp 252.67
      → ehp 0                  （同一 tc=1 内！）
      → tc=2 mturn=3 edmg=-76 sp=25
· core 轨迹：
    tc=1 ehp 252.67
      → 怪物施法 44（sp 25→35、edmg -38→-76）
      → tc=2 ehp 252.67
      → ehp 0
      → tc=3
  即：ruby 在 tc=1 就把怪打到 0（进入「对 A」阶段 rxdata 115 的
  `while ealive?` 637-...，即 core 的 _post_loop）；core 多跑了一轮主循环。

下一步 → 比 _post_loop 的进入条件 / 主循环的 while 条件哪里多了 1 轮。
  · 主循环 while 条件：core 是
    (mturn < len(mfight) or not eall_fin() or mdebuff+ealldebuff>0
     or mcanattack+mcanspell+eallcan>0) and ealive()
  · 看 ruby 的 @mcanattack/@mcanspell/eallcan 在这个时刻的值
    （core 跑完 tc=1 后这些是多少？mturn=2 时是不是已经应该退出主循环）
  · 也可能是 _post_loop 的 etd/eatimes 计算里 ehp 被提前打到 0。

⚠️ 重要：rxdata 的 75381327（1896 行）与 archive 的 75381327（3791 行）
   内容不同（rxdata 把 229 系拆成多个 when；archive 是合并 when）。
   **以 rxdata 为准**，archive 只当参考。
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
