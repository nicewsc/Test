# TODO 归档（2026-12-26 重梳前的旧 TODO 原文）

> 新版见 TODO.md。这里保留全部「今日已完成」流水与旧待办，仅供查历史。

---

# TODO

## 下一阶段（2026-12-08 起）：战斗核心抽离

目标：把游戏的战斗数值核心抽成独立 Python 核心，逐步摆脱「第二个 Game.exe」，
最终做成可自由调参数的外置工具。

### 长期目标（2026-12-24 记）：全游戏路线规划 / 自动通关

```
对标：B站「6.3 Astra 无联网 max+1 实录」（BV1ZJSszgE79）——模型读本地游戏原件、
自主解析机制 + 规划全局路线，实机打通《永不复还(500F)》v0.621 初心试炼。
它展示了「AI 自主通关魔塔」的可能性；我们把它作为后面的目标之一。

我们的路线（分层）：
  L1  plan.py 的 main() 用 core 的 State/GameActor 换掉假想 st（atk/dfn/hp），
      把 rules.damage 经验模型替成精确核             ← 进行中（core 桥已加）
  L2  单图最优：资源约束搜索（pos + HP/SP + 钥匙）→ 走位/开箱/杀怪顺序/换装
  L3  事件解释器（门/钥匙/开关/宝箱/剧情/商店）→ 跨图
  L4  全游戏：分章/beam 搜索 → 全游戏路线
  L5  实机执行：让 agent 真正玩（读屏/按键或改状态）
详见 handoff/全游戏最优路径可行性.md。
```

### 里程碑

```
M1  marshal_reader.py   Python 解析 Ruby Marshal（读存档 / Data/*.rxdata）
M2  双向伤害 + 蓝耗      你打它 / 它打你 / 每击杀蓝耗 / raw 与 net 区分
M3  充能与回复           mp_regen 建模（不死者大盾、仙灵之心等）
M4  单怪最优             无伤优先 → 净蓝耗最小
M5  CLI                 「当前地图每只怪：推荐配装 + 无伤类型 + 净蓝耗」
```

### 已确认的前提（勿重复验证）

- 战斗脚本里 `rand` 出现 0 次 → 结果确定，可逐值复现
- 无时间维度（战斗开始后不可干预，不存在「打得更快」）
- 经验/金钱/军功/积分/充能点数有上限 → 不作优化目标
- 真正的目标：净蓝耗最小 + 尽量无伤（绿=回血覆盖，青=破不了防）
- 形态 = `$game_variables[284]`（253/254/328/331）+ `$game_switches[69]`，战斗外切换免费，应作为决策变量
- 战斗相关脚本 9 个约 11,088 行，核心是 `Enemy_property`

### 验证方式

差分测试：以计算副本的 Ruby 结果为参考答案，Python 逐条比对，修到一致。

### 进度

```
M1  ✅ marshal_reader.py（2026-12-08）
    mota/core/marshal_reader.py      纯 Python Ruby Marshal 4.8 读写（967 行）
    mota/core/adapters/save_reader.py  RMXP 存档：gzip → 多段 Marshal → zlib sections
    mota/core/adapters/rxdata.py      Data/*.rxdata
    mota/core/tests/test_marshal.py   21 项测试，支持 pytest 或直接跑
    mota/core/tests/ruby_ref.rb       Ruby 侧参考答案导出器（便携 ruby 3.3.6）
    验收：Data/*.rxdata 650 ok / 7 skip（Challenge1~7 是 gzip 的 Bitmap，非游戏数据）/ 0 fail
          六类表与 Ruby 参考逐字段 0 差异；三个真实存档与 Ruby 参考 0 差异（含 chunk 边界）
    附带确认：dsh_world.bin（42KB 世界快照）能被同一读取器一次读完
             键：supskill / vars / new_map / map_id / self_switches / party / mstates /
                 actors / switches / v130 / events
    审查抓到的真 bug：_hash 的 `{` 分支凭空消费 `}` 当默认值 → 合法 [{}, Hash.new(0)] 解析崩，
    已删该分支 + 加回归测试（硬编码 04085b077b007d006900，不依赖 ruby）
    环境坑：本机 ruby 子进程只能写仓库内路径（系统 Temp 报 EACCES），
            测试临时目录改用仓库内 .tmp/（已在 .gitignore）

M2  🔄 双向伤害 + 蓝耗（进行中，2026-12-08）
    ✅ battle_ref.rb：纯 Ruby 命令行参考计算器（695 行）
       加载游戏脚本 + dsh_world.bin → Enemy_property，不需要 Game.exe / 游戏窗口
       --repeat 3 实测三遍一致（确认无随机数）
       CALC 源码与 helper/calc 里那份逐字节一致（25,617 字节）
    ✅ mota/core/state.py：State 容器
       from_world(dsh_world.bin) / from_save(Save/*.rxdata) 两个入口
       静态数据表从 Data/*.rxdata 读；地图事件从 MapNNN.rxdata 读
    ✅ 怪物属性覆盖表 mota/core/data/enemy_overrides.json（756 条 set + 72 条改名，55KB）
       来源 1212556_怪物属性拓展.rb 的 Monster.Load：
         set(id, hp, atk, pdef, agi, armor, gold, exp) 整表覆盖 $data_enemies
       例：eid 225 在 Data/Enemies.rxdata 里 atk=0，set() 覆盖成 6200
       没有这张表，所有怪物属性都会错一个量级
       提取器 mota/core/tools/extract_enemy_overrides.py（可重复跑）
    ✅ State.enemy_skills：从 element_ranks 重建 $enemies_skills（have_skill 全靠它）
       225 → [24,42,60,61]、226 → [31,36]、227 → [6,75]、203 → [72]
    ✅ Python EnemyProperty 静态属性第一片对齐（eid 225 / 226）
       ea / ed / emaxhp / ecombo / eshield / enomagic / emiss 七个字段与 battle_ref --attrs 完全一致
       公式：ecombo = sqrt(agi)/10（原脚本 376/951 行）
             eshield = rshield(eva - armorbreak)（原脚本 236-237 行）
             rshield(a) = 1 - (a*0.06)/(1+0.06a)（★主角面板属性:1914）
       仍缺：armorbreak 等角色派生属性目前靠外部传入（真实值已确认：来自装备名 BA<n> 段）
        → 2026-12-08：mota/core/game_actor.py 已实现全套派生属性（22 组合 × gold 0 DIFF），
          EnemyProperty 换用 GameActor 的接线还没做，仍以 ActorView 过渡

## 今日已完成（2026-12-26 · 三）· 妖术频率纠正 + 188 否决挂饰 / 微光披风主动

- **纠正**：玩家技能 152 妖术不是每回合释放。turn0 放一次后 mturn=1 == mfight.size，
  `if @mturn<@mfight.size` 不再成立 → 之后全是普攻（core trace：my_skill 只被调 1 次）。
- 实现 **188 否决挂饰** 相关：
  - battle_init 96098059:1834-1860：buff21 且 mequip 188 → 对每个 q：elevel<35 或 200<elevel<208
    且 dex<1002 → epassbreak(q, 6)（devotion 时 7）；另 buff22（量贩）/194 仍 raise。
  - player_miss 5552905:1833-1836：同条件下 ehit -= 0.1。
  - 修名字冲突：实例属性 self.epassbreak (list) 压住方法 → 方法改名 `_epassbreak`。
- **「是否使用装备主动」也是决策**：
  - 微光披风 155 主动「隐身」：15% init_maxsp(=630→94 SP) → add_buff(7,0)→ 战斗中 check_buff(7)
    （mskilldef×0.75、155 破隐一击 vcs=min(5+power2/100,10) 等）。
  - 否决挂饰 188 主动「否决之力」：18% init_maxsp(→113 SP) → add_buff(21,0) → 上面的 epassbreak
    + player_miss -0.1。迷幻噩梦 elevel 26、dex 66 → 条件满足。
- 440 档（hp 6808058）实测：无主动 6010239 / 隐身 5300482 / 188+两个主动 5124486（ruby 对拍一致）。
  91 个合法单格 loadout × 4 种 buff 选项 → 最低 5124486 @ (169,188,150,155,164,85) + both；
  次优 5235697 @ (169,157,150,155,164,85) + 隐身。
- 注：16:13 world 快照 5710124 与 440 档 6010239 差（ruby 两边同值）→ world 与 save 还有某字段不同，待查。

## 今日已完成（2026-12-26 · 二）· 新档 427-439（210 只，205 → 150 差）

- 新档 427-439 首扫 210 只全 raise「玩家被动 150 未复刻：96098059:1262-1291」。
  实现三个玩家通用被动：150 神圣霜冻光环（每个 elist：oldecombo -= int(power3*0.5)，重算 ecombo）、
  301 我方恩赐解脱（estatus[301]=True、mhitrate+=0.3、mdebuff [5,539,24,0,True]）、
  330 灵动迅捷（ma += 0.06*ma、oldmcombo += 0.12*oldmcombo、mdebuff [4,330,...]、有 352 的怪 enodamage*=1.4）。
- **小蓝帽对象身份判定**：`_bluehat_in_party` 原来用 actor_id 判 True → shield +5（85）。
  ruby 的 `$game_party.actors.include?($game_actors[3])` 是 Object#== 身份比较，save Marshal.load 后
  party.actors 与 $game_actors[3] 是两个实例 → false（80）。改成按对象身份判 → 205 → 150 差（60 一致，numeric 差清零）。
- **玩家主动技能 152 妖术**（world 的 var183=[152] 后才会用到）：spc=rmcost(50)；
  target=is_bkb(rtarget,true)；若非幻象 → exuanyun(target,3/4)+epassbreak(target,3/4)；若 emirror[target]!=nil
  → 非 249 直接 ehp[target]=0（秒幻象）；enemy_magic_counter → spcost+=spc → success_magic →
  未禁魔(switch274) 时 mturn+=1，<mfight.size 就递归 my_skill()，否则返回 nil。
  新增 epassbreak(q,i)（epassskill 为空时只设 epassbreak[q]=i；否则 raise enemy_lose_pass 未复刻）。
- 验证：world 351 状态 449 evid28/30/31/32 与 ruby --world 完全一致 5710124 / -68 / 134 回合。
- 剩余：153 法球 132 条（5552905:946-989）、155 被动 2 条（96098059:503-978）。

## 今日已完成（2026-12-26 · 一）· 新档 401-426（537 只，73 → 0）

- 401-426 首扫 73 条差异 / 13 档 → 全部清完。
- **85/122 爆破人形（42 条）**：玩家技能多了 122（爆破人形Lv2）。
  ruby 的 `when 85,122` 里硬编码写 **85**：`@mdebuff.insert(0,[..,85,..])`、
  `mp` 的加成读 `$data_skills[85].name.split("|")[1]`（Lv1 的 |2:0）→ core 原来用 sid 的
  （122 的 |5:）→ mdebuff 122 走 mcleardebuff 报错。两处都改硬编码 85。
- **Untouchable（24 条）**：counterskill 里 `Untouchable(i)` 被写成 raise → 调 `self.untouchable(i)`；
  并补 ecleardebuff 312（不可侵犯到期：estatus[312]=false、oldmcombo += i[2]*mdecelresi）。
- **244 能量转移**（3 条）：enemy_gain_pass 分支（li=actor.power1；li>a[0] → oldmshield-=li2*0.1、
  oldeshield[q]+=li2*0.1…）+ implemented_passives。
- **协同克星 var226[18]**（2 条）：emakedamage*=1-v18*0.05、enodamage*=1+v18*0.04、
  v18>5 / ==10 时 `self.edamage-=maxhp/100`（**setter** → _set_edamage）。
- **137 绝对净化**（1 条）：enemy_skill 分支 → mpurge()；eturn+=1 再递归 enemy_skill。
  + **mpurge**（37263335:1505-1531）：mdebuff[4]==true 的条目 player_end_debuff 后删；mofang=0；
    var232!=0 → 用 actor 的 base 值还原 oldmcombo/miss/hitrate/skilldam/vampire + del_all_buff + afterevent[7]。
  + **del_all_buff**（script 15:81）：战斗中只删 var232 中 j[4]==nil 且 id∉(32,46,47,25) 的条目；39 刷新球重置 var183。
- 踩到的坑（都修了）：
  - mdebuff 有些条目只有 4 格（`[5,25,'5-200-100',0]`）→ ruby 越界取 [4] 为 nil，Python IndexError → 判 len。
  - actor_view 的 base 方法（atkspeed_base 等）没有 → __getattr__ 返 0 → 要用 `actor._src.xxx_base()`（并括号调用）。
  - `mpurge` 里 `self.actor.del_all_buff()` → ActorView 无此方法 → 同样走 `_src`。
  - **battle_end** 的 `if self._v232():` → 被 del_all_buff 清成 [] 后是 falsy，但 ruby 是 `!=0`（[] 也算 true）
    → 没恢复 var232 → 401 战斗之后同档的 392 全错（18 条）。改成 `if self._var(232) != 0:`。
  - 雪葬 else 分支原来是「242 风格」的通用块 → 273 冰花LV2 需要 per-sid：
    `val=a[3].to_i + actor.power3`（195×1.25）、oldecombo-=val、estatus[273][target]=a[4]/100、
    edebuff 加 [4/6,242,val] + [6/8,273,0]。
    顺手按 ruby 1611-1709 拆了 242 / 335,357 / 273 / 336 / 229 各分支（AOE 分支此前只做了 242）。
  - estatus[273] 回复削减：erecover / erecover2 里 `value *= 1 - estatus[273][q]`。
  - enemy_end_debuff 273：封回血到期 → estatus[273][q]=0。
- 调试技巧：TracePoint 每次 line 做 `t.binding.eval('self')` 会**扰动** ruby 结果（405: 8832797 vs 1276194）。
  改成 :call 时（battle_init）记 `$dsh_cur_pr`、:line 里只读它的 ivar 就不扰动。
- 验证：401-426 537/537；gold 172/0/2 + 342/342；unittest 117 OK；全量 426 见下。

## 今日已完成（2026-12-25 · 八）· 新档 388-400（232 只，2 条 → 0）

- 388 无怪；389-397/399 全绿；**398、400（地图 303）各 1 条：eid 388 梦多古 evid 9 → 神圣劝化 138**。
  - `_expand_summon_teams` 的 138 分支（96098059:89-99）：
    `a=arg.split("-")`（名字 `梦多古:150-120-110`）；`$game_variables[234][map_id]`（=362）非 nil 时
    emirror[elist.size] = "100-100-#{a0.to_f}-#{a1.to_f}-#{a2.to_f}"（"150.0" 这种），
    elist.push(362)，evlist.push(@evlist[q])。
- 验证：398/400 各 17/17；全量 400 见下。

## 今日已完成（2026-12-25 · 七）· 妖精之泉白天/黑夜（effect_surface.alpha）+ 387 档 143

- **effect_surface.alpha（$game_map.effect_surface.alpha）**：之前 core 全局假设 0（「快照里没有灯光」），
  battle_ref.rb 也把 Game_Map#effect_surface 硬编码 alpha=0。
  存档 Game_Map 其实带 @effect_surface（Light_Surface，@a）：378 白天 a=0 / 379 黑夜 a=105。
  - 读：save_reader step_map → `effect_alpha`；State.effect_alpha；battle_ref.load_save 把
    saved_map.@effect_surface.@a 拷到 $game_map.effect_surface.alpha
    （注意这个 Light_Surface 的 `alpha` 方法返回 nil，得直接读 @a）。
  - 用：GameActor._effect_alpha()：198 银月之晶的 `alpha>50 || $ymjl` 分支；
    enemy_property `night_time = alpha>50 or has_ymjl`：86 暗夜猎影。
  - 另修：86 分支漏 `@estatus[86]=a[3].to_i`（69 伤残恐惧 4019/5646 会用到）；
    以及 **`@mturn=0 if @mturn==nil`**（96098059:1004）——core 原来无条件 `self.mturn=0`，
    把 86 设的 -1 覆盖掉 → 1678 `if @mturn<0` 的固定回血/回蓝/暗杀全没走（287/288/379 的 6 条差异）。
  - 夜晚存档 36 个（alpha>50）复扫 509 只全绿。
- **143 致命链接**（新档 386 eid 396）：enemy_skill：edebuff[rtarget]+= [a0+1, efight, [alldamage, ehp[rtarget]], a1/100]，
  estatus[143]=ehp[rtarget]（115:280 早已有）；ecleardebuff：eholydam0(min(max((i2[1]-est143)*i3,0), mmaxhp*0.5))，
  ebkb==0 时 ehp -= min(max((alldamage-i2[0])*enopuredam*i3,0), emaxhp*0.5)，i2 更新。
- 验证：382-387 111 只（383 之前 110/1 → 143 后 13/13）；全量 387 见下。

## 今日已完成（2026-12-25 · 六）· 新档 367-381（203 只，72 → 0）

- 367-381 首扫：72 条差异 / 8 档 → 一路补到 0。修的根因：
  - **var232 块 96098059:1293-1317**：4 恢复神符（edamage-=maxhp/10：**setter** → `_set_edamage`）、
    18 玉璋崩陨（estatus292=mofang；mofang+=j[2]*1.5*maxhp/50；mdebuff 292/516）、
    33 幻象神符（mdebuff538 + summon0）、16 结晶（mhprerate-=0.1*min(j[2],10)）
  - **1110-1116**：`actor.check_buff(7)` → 155/193 mskilldef*=0.75，145 → *0.8
  - **142 毒素烙印**（`_toxin_brand`）：afterevent[8] 累加 / 新建（var226[21]==5 与 switch212 的 -1/×2 变体）
    —— 48 与 274 两处调用
  - **主动技能**：270 属性反转（afterevent 18）、147 寄生种子、195 虚弱之诏（afterevent 15）、
    145 强力击、285 疯狂生长、140 狂战怒吼、141 吸魂巫术、146 风行、148 活体护甲、267 水色吐息
  - **139 反击螺旋**；**289 结晶**（enemy_gain_pass + implemented_passives）
  - **到期/逐回合**：mdebuff 147 寄生种子（118:309-354 整段）、
    ecleardebuff 145/285/148、enemy_end_debuff 140/146/148/285、player_end_debuff 140、
    mcleardebuff 140/126 进「case 落空」pass 名单
  - **141 吸魂**：enemy_skill 386-406、after_battle 1203-1216、对A法球 1286-1290；对A法球 217 怒意狂击一起补
  - **影刃破隐** 5552905:476-497 与 对A 685-708（condition 加 mequip 128/136；estatus666 门）
  - **$game_player.opacity**：原来 core 硬编码 `player_hidden=False`。
    存档里 Game_Player 的 @opacity 是有的（371=125 ≤200 → 隐身 → 突进/技能走 `next` 分支；
    `$game_player.opacity<=200` 的隐藏判定）。→ save_reader 回传 `player_opacity`、State 存
    `player_opacity`、enemy_property `player_hidden = opacity is not None and <=200`。
    （opacity=125 时 371 的 eid386 差异 1157717 vs -137743 才归位。）
  - **setter vs ivar**：`self.edamage-=…` 走 setter（`_set_edamage`），`@edamage-=…` 是直接减——
    恢复神符 / 影刃 694 行两处按 setter 修。
- 妖精之泉（switch 166）已确认：14:492 hprecover +2000；113:1801 全体 emaxhp/ehp ×1.2；
  110:604 夜间删事件 394/419。378(开关关) 与 379(开关开, 夜) 同在 map318，都过。
- 验证：367-381 203/203；gold 172/0/2 + 342/342；unittest 117 OK；全量 381 见下。

## 今日已完成（2026-12-25 · 五）· 新档 366 / live 295（紫罗兰战刃 164）

- 存档 365（地图 291）0 差异；**366（地图 295，19 只）13 条差异**，且只在带 164
  紫罗兰战刃的配装下（随机配装全 ok）。
  - 根因：`GameActor._calc_armorbreak` 最后 `return int(n)` 把 Float 截断。
    164 走 `n += min(shield/6, 30)`（shield 76.0 → 12.666）→ ruby armorbreak=30.6667，
    core=30 → 后续 eshield（40.5 → 0.5435 vs 0.5556）跟着差 → ±1 到 3 千的差异。
    ruby：`n=[[n,0].max,99999999].min; return n`（不取整）→ core 改成 `return n`。
    → 366 19/19、live 295 38/38 全绿；gold/unittest 不变。
- 另外（已提交 5cce0e9）：world 快照的 `state.self_switches` 是 RubyHash（key 是
  `_UnhashableKey(.value)`），而存档里是 list of [key, bool]。
  `_page_conditions_met` 的 `for k,v in self_switches` 在 world 下抛
  `TypeError: cannot unpack non-iterable _UnhashableKey object`（eid 360 / evid 45，
  echo_strike_count → _event_character_name → _page_conditions_met）。
  → hasattr(items) 分流 + getattr(k,'value',k)。

## 今日已完成（2026-12-25 · 四）· 新档 364（地图 291）的 8 条差异清零

- 364 存档出现（地图 291，20 只怪，8 条差异 3 个根因）→ 全跟到 0：
  - **结阵作战 135**（96098059:980-1003）：`@estatus[135]` 展开后按
    `b=非幻象怪数`；`a=estatus[135].split("-")`（"M" 前缀=负），
    ehp/emaxhp *=1+a[0]*b/100，ea 1+a[1]，ed 1+a[2]，emakedamage 1+a[3]，
    eskilldamage 1+a[4]，enomagic/enodamage/enopuredam *(1-a[5]/100)**b
  - **126 电磁脉冲**：enemy_skill 912-914 push mdebuff；player_end_debuff
    1000-1010（skilldmg += magicdam(i[3],a[1])；同召唤则减 sp：a[2]*mmagicdef[1]）；
    mcleardebuff 没有 126 case → 把它加进「case 落空」的 pass 名单
  - **127 超震声波**（915-919）：skilldmg += summon_injured(magicdam(q,a[0]))；
    check_sumalive；mxuanyun(a[1])
  - **390 魔法护盾**：battle_init 618-627（estatus[390][q]=[a0,a1] 塞进 ehudun，
    var371==3 时 ×0.6）；emagicdam/emagicdam2/backlashdam 3 处
    `dam=min(dam, emaxhp*sh[1]/100)`
  - **134 神龙摆尾**：enemy_skill 920-930（mxuanyun(a0)+抗性穿透(39)后 enodamage*=val +
    edebuff [a1+1, ..., val, true]）；enemy_end_debuff 3409-3411（enodamage/comp /= i[3]）
  - **284 湖水里的绝对防壁**：行动列表 1567-1568（map==3 且非 mzmcheck 且 ecanspell==0 → mturn=-1）；
    enemy_skill 1585-1595（ecrit=ecritvalue=0；抗性穿透 39 后 enodamage*=1-a0/100）
- 验证：364 20/20；gold 172/0/2 + 342/342；unittest 117 OK；全量见下。

## 今日已完成（2026-12-25 · 三）· 新存档 349-363 的 74 条差异清零

- 新存档 349-363（173 只）：99 一致 / 74 差异（356→ 363 存档涨到 363）。
  两类根因：
  1) **116 决斗 两块放反了**（14 条，eid=329 皇家英雄骑士）：
     `37263335:278-284` 是 mcleardebuff 的逐回合（ehp<=0 → i[0]=0；否则
     ecanspell/mcanspell=1），`37263335:982-994` 是 player_end_debuff 的到期
     （v1/v2 → ea*=1+a[1]%、oldecombo+=a[2]）。上轮把两块对调了 → core 每回合
     给怪乘 1.25 ea → 伤害暴涨 → 走到 nowin。互换后 353-356 全绿。
  2) **var226 天赋（60 条，存档 357 起开了天赋 [2,4,10,25,999]）**：
     - battle_init `96098059:1095-1105`：无垢仙体(21) → mphysicaldef/mskilldef *= 1-0.02*v；
       绝境挣扎(38) → mphysicaldef *= 1-0.04*v+0.04*v*actor.hp/maxhp
     - `37263335:1345-1370` 第一回合：23 熔炎漩涡（削盾 + edebuff 527）、15 诅咒王冠
     - **`_skill_name(k)[:12] == "冰海之川"` 的字节/字符差**：Ruby 1.8 是 `name[0,12]`
       按字节切 → 4 个汉字；Python str[:12] 是 12 个字符 → 永不相等。
       → 10 处中文字符串比较改成 `.startswith("...")`（魔王降临/冰海之川/川潮悲歌/
         灵魂支配/真红血脉/冰海之潮）。
       这是 hprecover(1040.5 vs 212.5) 差 828 的根因：冰海之川的 `n+=maxhp/a[2]` 没加。
- 验证：357-359 各 22/22；gold 172/0/2 + 342/342；unittest 117 OK；全量 363 见下。

## 今日已完成（2026-12-25 · 二）· 彻底删 panel 运行时（用户：留下对 core 有用的就行）

- 删 `helper/calc/`（38.1 MB 旧计算副本）；清用户环境变量 `DSH_CALC_ENGINE`
- git rm 36 个 panel 运行件/旧文档：live / gear_calc / gear_watch / overlay / helper_host /
  calc_server / ingame / cross_exact / surrogate / cache_db / collect / regression /
  spot_check / admin / backup / restore / watchdog / cmd / verify / test_calc /
  test_pipeline / setup_device / health / smoke / export_data + 11 份旧 .md
- 保留（对 core 有用）：plan.py / macro.py / rules.py / paths.py / deploy.py /
  compat_check.py / data_check.py / gen_skill_types.py / equip_browser.py +
  out/ 数据 + allow_dup_items.json + config.json + TODO.md / NOTES.md
- 清 helper/io 里面板残留 27 个文件（calc_cache/calc_log/flag 等 8.24 MB）；
  保留注入仍在写的 dsh_world.bin / supskill / items / kills / hunt / mobcur / gear /
  cmd_token / panel_off.flag
- 停掉残留 helper_host 进程（文件已删）；python 进程清零，Game 仍在跑、dsh_world.bin 仍更新
- 清 out/ 运行时状态 11 个（calc_cache.db 22MB 等共 21.6 MB）：gear_history / gear_stats /
  advice_cache / monster_comp / near / visited_maps / skill_costs / phase_debug /
  equip_weights / regression_cases
- compat_check 的 io 段改看 dsh_world.bin / dsh_supskill.txt
- 验证：compat_check OK；unittest 117 OK；gold 172/0/2、跨存档 342/342
- 副作用：mota/_tools 下老探针脚本（import live/gear_calc 等）会 ImportError（历史脚本，
  不在版本库跟踪的人用范围内）

## 今日已完成（2026-12-25）· panel 侧交接 + 清理

- 接手 panel 侧（以后 core 会话也管 panel）。
- **退役 Ruby CALC 路（第二个 Game.exe）**：`calc_server.py` 重写为 core-only
  （启动 `python -m mota.core.calc_service`），删 `_transparent / _hide_windows /
  suspend / resume / _trim_log / _calc_engine / CALC_EXE` 等 ~250 行；
  `gear_watch` 去掉 suspend、`collect` 去掉 resume；`deploy.py` 删 `build_calc`；
  `setup_device.py` 不再建 helper/calc；`paths.py` 删 calc_dir/calc_exe；
  `gear_calc.py` 删 CALC 常量；`health/overlay/backup` 相关行清掉。
- `smoke.py` 的注入产物校验改纯 Python（`mota.core.adapters.rxdata.read_rxdata`），
  `compat_check.load_scripts` 也改用它（原来依赖本机没有的 rubymarshal 会报 NoneType）。
- 删一次性诊断脚本 8 个：monitor_events / monitor_fast / monitor_console /
  monitor_foreground / monitor_windows / monitor_calc_window / test_desktop / probe_eids
  + 6 个 window_watch 日志。
- 删 0 引用的旧公式数据 6 个（out/formula_items.json、formula_by_eid.json、
  item_weights.json、formula.json、dmg_calibration.json、eval_req.log）。
- 验证：smoke --quick 全过；compat_check OK；新 calc_server 临时 IO 起 core 服务
  0.8s healthy；gold 172/0/2 + 342/342、unittest 117 OK。
- 待定：游戏目录 `helper/calc` 40MB 的旧计算副本可删（代码已无引用，这次没动）。

## 今日已完成（2026-12-23）

> 上一轮扫图剩 95 条差异（12 个存档）；本轮修了 6 个根因，**95 → 0** 全绿！
> 全量扫描数字：5669 只，一致 5669 / 差异 0。

### ✅ ① ActorView 的 buff 方法改读 var232（motaSave297 的 279 修好）

```
ActorView.check_buff / get_buff_time / get_buff_lv 读的是 states_turn，
但 Ruby 的 Game_Actor#check_buff 等读的是 $game_variables[232]。
GameActor 自己已经实现了正确的 var232 版本，ActorView 是旧占位。
→ ActorView 加 src 参数（GameActor），有 src 就委托；
  optimizer.actor_view / test_cover.view_of / test_scan.view_of 都传 src。

影响链（motaSave297，地图 225，装备含 147）：
  279 的 e=239 集火号令判定 `self.actor.get_buff_time(12) >= 1` 之前是 0
  → 没触发 → emakedamage 没乘 1.1 → etd 1207 vs ruby 1340
  → damage 21601 vs 26042
修完 motaSave297 18/18。
```

### ✅ ② 暗绘(var388) / 崩裂禁锢(var303)：96098059:190-211

```
live 快照换到了地图 224，var303 非空，之前这里直接 raise。
  var388[map_id] 每项 [evid, atk, pdef, hp上限]
    → evlist[i]==evid：ea=atk, ed=pdef, hp=min(hp, 上限)（上限>0 才取）
  var303[map_id] 每项 [evid, atk%, pdef%]
    → evlist[i]==evid：ea*=atk%/100, ed*=pdef%/100
已按 ruby 条件（evlist 为 0/nil 跳过）实现。
live 地图 224：32/32 一致。
```

### ✅ ③ marshal_reader 的负数变长整数解码（33 条差一次性修掉）

```
Ruby Marshal 负数(c>=252)：读 (256-c) 字节无符号小端，再减 2^(8n)。
原实现用 int.from_bytes(signed=True)：最高位未置 1 时解成正数。
  -227 编码为 ff 1d → 原实现得 +29（应该 -227）
现场：motaSave170 的 @dex_plus 是 -227，core 读成 29
  → dex = base_dex(120) + (dex_plus+999) = 892 vs core 1148
  → @md = @actor.dex 也错 → eid=128 core -405 vs ruby 1137
修完 motaSave170: 13/13；170/171/172（地图 103/118）33 条全好。
test_marshal 新增 4 个最高位未置 1 的负数样例。
```

### ✅ ④ 参数技能（雪葬 229 系）的公共尾巴：mturn 链式施法

```
75381327 rxdata 版在参数技能 case 后有公共尾巴（rxdata 1741-1753）：
    @spcost += spc*first
    success_magic(spc*first)
    mequip 169/55 → @afterevent.push([101,0])
    if !$game_switches[274]
      @mturn += 1
      mdcskill==1 && !sw199 → @mturn-=1; @mdcskill=0; my_skill(1.5); return true
      return my_skill if @mturn < @mfight.size
    end
core 的 229/242/273/335/336/357 分支没有这段。
→ 新增 _my_skill_tail(spc, first)，两条出口都调它。
→ 全量 59 → 41：223 地图 156 18→2、181 地图 124 1→0、166 地图 102 2→1
```

### ✅ ⑤ 雪葬 229 的斩杀 debuff（motaSave167 修好；41 → 13）

```
player_end_debuff 缺 `when 229 #雪葬斩杀`（script_118 技能效果处理:97-100）:
    if @ebkb[@rtarget]==0 && @ehp[@rtarget]>0 && @ehp[@rtarget]/@emaxhp[@rtarget] < i[2]
      @ehp[@rtarget]=0   # 即死
    end
core 的 player_end_debuff 把 229 落到 else: pass → 没斩杀。

229 的 debuff 也没挂上：
  rxdata 75381327:1611-1613（单目标分支）: when 229 → @mdebuff.push([3,229,0.08,0,false])
  core 的 229 分支把 [6/4,229,0.12,...] 挂在 len(a)>3 里；a='600-25-1' 只有 3 段 → 没 push。

修复：player_end_debuff 加 229 分支 + 229 单目标出口无条件 push [3,229,0.08,0,False]
验证：motaSave167 13/18 → 18/18
→ 全量 41 → 13：94/116/166/191/223 也全归零，只剩 motaSave281
```

### ✅ ⑥ motaSave281 的 228 修好（最后 13 条 → 0）

```
根因有 2 个：

① `result` 是 Ruby 方法级局部变量，跨 while 迭代保留
     result=my_skill if @mturn<@mfight.size
     if !result → @mturn-=1
   条件为假时 Ruby **不赋值** → result 还是上一轮的 true → 不减 mturn
   core 写成 `result = ... if cond else None` → 清成 None → 多减一次
   → mturn 2 vs ruby 4
   修：while 之前 result=None，循环里只在条件为真时赋值。

② AOE 分支缺 75381327:1442-1523 的雪葬系 case
   switch206=True 时走 AOE 分支（本例 sw206=True）。rxdata 在 for i 末尾有
     case @mfight[@mturn]
     when 242 ... @oldecombo[i] -= a[3].to_i; @espcomp[i] += a[3].to_i;
       @ecombo[i]=sqrt(...)/10; @edebuff[i].push([6/4,242,a[3],i,false])
   core 的 AOE 分支在 exuanyun 之后直接 return _my_skill_tail → 整段没有。
   只补了 242（当前存档用到的）→ oldecombo 130→80 → ecombo 1.1402→0.8944
   （不修：怪物反击伤害 a 302.82 vs ruby 237.55）

验证：motaSave281 14/14；全量 5669 只：一致 5669 / 差异 0
```

### 2026-12-23 晚：快照随时变 → 冻结副本再跑 live

```
用户正在玩，dsh_world.bin 随时变。
pair_live 里 Python 先读一次 State，Ruby 稍后又自己读一次文件把 --world 传进去——
中途换图/换装 → 两边读到不同快照 → 假差异（283/286 那一次）。
做法：跑 live 前把 helper/io 的 dsh_world.bin + dsh_supskill.txt 复制到
.tmp/io_frozen/，再 `python -m mota.core.tools.pair_live --io .tmp/io_frozen`。
（State.from_world 还会读同目录的 dsh_supskill.txt，两份都要）
全量 scan_saves / gold 读存档文件，不受影响。
```

### ✅ 新快照地图 219 的 eid 289 修好（法球技能 96 阎刃）

```
冻结副本（2026-12-23 晚）：
  地图 219，15 只怪，装备 [150,154,149,155,147,157]
  30 条：一致 26 / 差异 0 / core 未实现 4
  未实现 = eid 289（evid 7 和 75）× 2 种配装
  NotImplementedError: 怪物法球技能 96 未复刻：5552905:1004-1057
  （栈：eturn_damage → enormal_attack → 法球 96）

已修：ruby rxdata 115:1004-1011 阎刃
    if have_skill(q,96)
      a=@eskill[q][96].split("-")
      if @estatus[230]==2
        d+=magicdam0(q,(@mmaxhp*a[1].to_f/100.0+a[0].to_f)*fq)*combo
      else
        d+=magicdam(q,(@mmaxhp*a[1].to_f/100.0+a[0].to_f)*fq)*combo
      end
    end
  eid 289 冰封地狱岩:130:1000-1 → eskill[96]='1000-1'
  core 原来把 (96,119,175,233,276) 一起 raise；实现 96，留 119/175/233/276。
  → 冻结快照 地图 219：30/30 一致、未实现 0（原 26/0/4）
  → 全量 5669 只仍 0 差异；gold 绿；unittest 117 OK
```

### ✅ 新快照带来的缺口（2026-12-23 下午）

```
快照地图 219 → eid 289 → 怪物法球技能 96 未复刻
  ruby rxdata 115:1004-1011 阎刃：
    a=@eskill[q][96].split("-")
    d+=magicdam(q,(@mmaxhp*a[1].to_f/100.0+a[0].to_f)*fq)*combo   (230==2 用 magicdam0)
  实现 96；同组 119/175/233/276 仍 raise。
  冻结快照 219：30/30 一致。

快照地图 230 → eid 295 无影的炼 → 107 无影拳 / 108 火焰壁垒 / 106 阳炎之索 未复刻
  · 107 无影拳（怪物非永久被动 114:159-161）
      @oldecombo[q] -= agi - $game_variables[351]*@eskill[q][107].to_f
    重要发现：$game_variables[351] 不是存档旧值！★主角面板属性:1786 的 atkspeed
      里 `$game_variables[351]=n`（n*=atsp 之后、if !base 的 buffs 之前）→ 随配装变
      （默认装备 420，随机配装 240）→ oldecombo 1680 vs 960 → ecombo 4.0988 vs 3.0984
    修：_calc_atkspeed 记 self._atkspeed_351 = n；GameActor.atkspeed351 属性；
        ActorView.FIELDS 加 "atkspeed351"；107 分支用 actor.atkspeed351（拿不到退回 _var(351)）。
  · 106 阳炎之索（116:778-793）：照 89 的写法（a[1]），ejiaoxie/mjiaoxie
  · 108 火焰壁垒（116:794-801 + 115 的 1129/1618/1642）：
      estatus[108][q]=[a[1].to_i,a[0].to_i]（var371==3 时 [0]×0.6）
      1129-1137 eturn_damage2 每回合 magicdam(i,sh[1])（sh[0]<=0 清掉）
      1618-1628 emagicdam 吸盾；1642-1648 emagicdam2 盾>0 返回 0
      （backlashdam 的 108 吸收之前已实现）
  冻结快照 230：295 两种配装 2/2 一致（原来 0/2 未实现）。
```

### ✅ motaSave306（地图 229）的 eid 291 修好：104 狂战士之血 + 233 弧形闪电（全量 5724 → 0 差异）

```
motaSave306.rxdata 是玩游戏新存的档（存档数 305 → 306）。
全量 5696 只：一致 5695 / 差异 1
  motaSave306 地图 229 怪 7：eid 291 evid 13
    core RAISE: 怪物被动 104 未复刻：96098059:503-978
    ruby = (102391, -6)

104 狂战士之血 涉及（rxdata）：
  113:755  battle_init 入口：@estatus[104]=[]; @estatus[104][q]=[0,0,0]; enemy_new_pass(q,104)
  114:157  enemy_new_pass 104：@evampire[q] += @eskill[q][104].split("-")[2].to_f/100.0
  114:407  反向（还原）：@evampire[q] -= ...
  115:240  （怪物回合）if @estatus[104]!=nil → hskup(q) if @estatus[104][q]!=nil
  115:473  if @estatus[104]!=nil → hskreturn(q) if @estatus[104][q]!=nil
  115:561  after_battle 前：if have_skill(q,104) && !hasika(q) → edamage=次大, nowin=1, battle_end
  115:905  enormal_attack：if have_skill(q,104) → hskup(q) if estatus[104][q][2]==2; combo=@ecombo[q]
  115:1065 enormal_attack 末尾：hskreturn(q) if @estatus[104][q][2]==2
  115:1165 after_battle：if @evampire[q]>0 && !have_skill(q,104) → 老逻辑（狂战士之血另算）
  116:1775 counterskill：hskup(i) if [i][2]==0; skip=true if [i][2]==1
  116:1883 counterskill 末尾：hskreturn(i) if [i][2]==0
  116:3571 hskup(q) / 3579 hskreturn(q)
  119:3    hasika(q)   ← 另一脚本（index 119）
```

已修（2026-12-23 下午）：
· 104 狂战士之血：battle_init 入口（estatus[104]=[], [q]=[0,0,0], enemy_new_pass）
  enemy_gain_pass 104 → evampire += eskill[104][2]/100
  新增 hskup(q) / hskreturn(q)；115:240/473、115:905/1065（enormal_attack 头尾）、
  116:1775/1883（counterskill 头尾）钩子；115:561 hasika(q) → false 时
  edamage=9999999999999, nowin=1, battle_end；新增 hasika(q)（119:3-85 整段）
· 233 弧形闪电（5552905:1037-1047）：
    b=a[0].to_i；for j in 0...b：d += magicdam(q, fq*a[1].to_i*((1-a[2]*0.01)**j))*combo
· 另外 312/313（地图 237 的 299）也是 233 未实现 → 已修 6/6
· 全量 316 存档 5724 只：一致 5724 / 差异 0 ✅
  gold 172/0/2、342/342；unittest 117 OK
```

### L1 起步：plan.py 接上 core 精确核（2026-12-23 晚）

```
mota/panel/plan.py 新增：
  core_state(path)        存档(.rxdata)/世界快照(.bin) → mota.core.state.State
  core_monster_damage(state, eid, evid, equips=None) → (damage, spcost, turncount)
  core_map_monsters(state) → [(evid, eid)]
  core_report(path) + CLI：python mota/panel/plan.py --core <save|world>
    用 core 精确核打印当前地图每只怪的 damage/spcost/turncount

验证：
  motaSave306（地图229，7 只）：eid291 102391/-6 … 和之前一致
  live 快照（地图246，0 只）跑通

还差：
  main() 的 safe monster 走 monster_damage(eid, st["atk"], st["dfn"],...)，
  st 是「假想状态」（atk/dfn/hp 由拾取累加）——和 core 的 GameActor 状态模型
  不是一套。下一步要把 main() 的假想状态换成 core 的 State/GameActor，
  才能把 rules.damage 整段替掉。
```

### ✅ 2026-12-25：地图 244-287 一大波新技能（316 → 348 存档，104 条差异清零）

```
快照一路上涨：247 → 257 → 保存到 348 个档、6309 只怪（其中 104 条差异）
根因（按出现量）：
  怪物技能 94 掘地穿刺 47          怪物主动技能 118 飓风 23
  先手/无限精力 114/259/298 14     法球 154 幽冥之触 14
  首发法球 310 法术反制 3          主动 116 决斗 1
  怪物被动 99 镜像 1               飓风 eturn_damage2(1138-1158) 1

实现的：
· 装备 174 不洁之像：battle_init → afterevent.push([27,"3-3-100000-0"])
· 111 风漩：enemy_skill 844-848；mcleardebuff 272-277；player_end_debuff 975-981
  （注意两个 when 111 不是同一个函数：272 是每回合 mcleardebuff，975 是到期）
· player_end_debuff 缺整段 skilldmg 尾巴（1067-1098）→ 补（buff34/腾焰斗篷/
  mofang/知识之书/buff28/`self.edamage += skilldmg.to_f`）
· 314 痛苦尖叫：enemy_skill 1650-1652（edebuff push）；ecleardebuff 3207-3218
· 113 野性掠夺：first_attack_debuff 1937-1953（actor.base_str * states.str_rate）
· **var163/292 计数去重**：new_enemy 里 `if $floorenemies.include?(i)==false`
  → 同一 eid 只算一次（map257 有 3 个「怪物325」事件，只能计 1）
  core 之前按事件数数 → 3 → 亡灵协同 ehp ×2.2 错
· **map_dam 的 hunt 不是 0**：`$game_variables[395][map_id][evid]`
  （map257 evid66 = 100000 → ehp 132000→32000）。
  旧注释「快照没有 hunt、按 0」是错的；同时 enemy_fuck 取 var396[map][evid][1]
· 94 掘地穿刺（1497-1514）：hidden_or_mzm / tdcheck2 → pop；否则 mturn=-1、
  magicdam(a[1]) + mxuanyun(a[0]) + 不对称 pop（efightvalue 删 倒数第二）
· 154 幽冥之触（931-938）：poison_damage0/poison_damage(q, a[0].to_f*fq*plmiss)*combo
· 114/259 潜影/混沌潜影（看 switch158 / 229）；288 分则能成；298 无限精力
· 118 飓风：enemy_skill 856-865（estatus118 填 dict、ecanspell/ecanattack=-1、
  eskill=1）；eturn_damage2 1138-1158（ecanspell>=0 → 还原 & 清；else 伤害）
· 310 法术反制（first_attack 2066-2073）；116 决斗（849-855 / 982-994 / 278-284）
· 99 镜像（96098059:503-506）：ea=ma, ed=md
· 顺手：enemy_property.mrecover 里 `_num(...)` 未定义（潜在 NameError）→ 改字面量
· 第二轮（26 条）：
  - 154 的主动技能段（5552905:354-385）→ 后置 afterevent[0] 累加
  - 154 的对 A 段（5552905:1258-1285）→ normal_battle_eattack（×turns）
  - 暗杀 115（113:1682-1706）与瘟疫之触 260（1707-1727）→ battle_init 先手回合
  - （召唤态 eturn_summon 仍未实现，命中会 raise 96098059:1689）
  → 全量 348 存档 6309 只：一致 6309 / 差异 0
```

## 新发现：地图 177（归亡死域核心）的缺口

> 来源：`motaSave289.rxdata` 的 17 只怪，core vs ruby **0/17 一致**
> （但 `damage` 全是负数，是回血型怪，先对齐 `spcost` 再看 `damage`）

### ✅ 已修：Monster.special_set（2026-12-11 深夜）

```
Scripts.rxdata[20]（▲●Game_Map）setup 里 69-77 行按地图名前缀触发：
  归亡*     → special_set(1)  按玩家等级动态生成 217/218/219/220/221/238/239
  闪烁*     → special_set(2)  固定改 343/344
  绝望之塔* → special_set(3)  第 3-5 章 BOSS 整表 + sw176 按 var255 覆盖

编码陷阱：Ruby 的 mapname 是 ASCII-8BIT，name[0,6] 取 6 字节
（「归亡」UTF-8 三字节 ×2），Python 要按字符切（归亡=2 字）。

已验证：217 hp 1560→38400、220 name→"永无宁静:700:6666-300"
```

### ✅ 已修：地图 177 的 17 只怪全部对齐（2026-12-11 深夜）

```
motaSave289（地图 177 归亡死域核心）core vs ruby：0/17 → 17/17

两个根因（都是"看起来对但其实是错的"，值得记住）：

① State.actor 是方法不是属性
   _special_set(1) 里写成 `self.actor` 拿到 bound method，
   _attr(读 level/exp) 全是 None → fallback lv=1 → l=16.5 → a=10
   实际是 lv=18 + exp/expmax[18]=0.75 → l=18.75 → a=19
   导致 217 的 pdef 6600（实际 11580）、maxhp 38400（实际 67379）

② 怪物主动技能 251（剧毒魔爪）未实现
   65115778:2843-2889：poison_damage(q, (poison+var192)*a[0])
   + have_skill(q,142) 时改 @afterevent[8]（毒素烙印）
   已实现，221 从 RAISE 变成 damage=21345 spcost=-6（= ruby）
```

## 批量扫图（2026-12-11 深夜，全部 305 个存档）

```
扫描方式：每个存档的当前地图，逐值对比 core vs ruby（damage + spcost）
结果：
  总计算数      5561 只
  一致          5466 只（98.3%）
  差异            95 条（分布在 12 个存档）
  存档级一致率  293/305（96.1%）

分段明细：
  1-12     216 只   全对
  13-50    768 只    2 条差 → motaSave42，已修（hprate）
  51-90    790 只   全对
  91-150  1327 只   15 条差
  151-210  949 只   46 条差
  211-305 1511 只   34 条差
```

### ✅ 已修（本轮）

```
① 嗜血本能(4) 的 hprate（motaSave42 地图 39）
   @actor.hprate 不是存档里的旧值：★主角面板属性:2210 在战斗开始前
   把它重设成 hp/maxhp。存档里那份是上次离开地图时的残留。
     存档 0.6497（2249/3461）vs 战斗 0.6815（2249/3300）
   影响：嗜血本能加成 52→47，ecombo 偏大，damage 差 3 和 26
   修完：eid=40 229→226、eid=45 697→671（都 = ruby）
```

### ⬜ 未修：95 条差异的完整分类

> 全部集中在**之前没覆盖过的新地图**（65/76/102/103/118/124/145/156/188/225）。
> 已核对的根因写在每条后面；没写的是还没挖。

```
【地图 65】motaSave94，12 条
  eid=73  强哥布林:1.5（技能 4 嗜血本能）  -258 vs -253   差 5
    hprate/eskill[4]=60/ecombo=1.3784 都已验证一致
    → 差在回血链路：core mrecover(5.0) 多次 + mrecover2(124.6)→124
      下一步：对比 ruby 的 mrecover / mrecover2 / _add_edamage 序列
  eid=68  玛荷托拉祭司:240:10（技能 22/23）  1251 vs 1214   差 37
  eid=74  萨满祭司:160-50:100（技能 8/10/26） 618 vs 363   差 255  ← 最大

【地图 76】motaSave116，3 条
  eid=42  夜魇战兵:15-1.75（技能 13）  1485 vs 1328
  另 1 条 520 vs 525（差 5，spcost 一致）

【地图 102】motaSave166/167，7 条
  eid=123 剧毒野兽:30:24-100-7（技能 29/45） 490/25 vs 528/40  ← spcost 也差
  eid=130 恐怖之芽:118-2:15-40（技能空）     2216/75 vs 1832/65 ← spcost 也差
  → spcost 差异指向 manareply 调用次数（见下「已知未修机制」）

【地图 103】motaSave170/171，22 条
  eid=128 中空盔甲:3（技能 36 突进）  core=-405 vs ruby=1137  ← 符号相反
    已查：enemy_skills=[36]，但 eskill=[{}] 空（36 是 scope=1，走 zdskill 分支）
    efight=[[0]] 没被填 → 「突进」这类先手技能的 efight 构建缺失
    → 下一步：查 96098059:1907 之后的 @efight 填充逻辑

【地图 118】motaSave172，11 条
  eid=138 古代食人魔:25-3-9（技能 31/42）   330 vs 2130
  eid=131 隔断之瞳:5-250:4-50-300（技能空） 292 vs 854
  eid=140 恶魔侵蚀者:8-50-100（技能空）     4722 vs 9387
  eid=139 修罗幻影:50:1-100-100（技能 6）   321 vs 5082  ← 差 15 倍
  → 这一组偏差极大（数倍），疑似整个伤害链路缺失某个机制

【地图 124】motaSave181，1 条
  eid=146 恐怖利刃（技能 378）  9533 vs 9543   差 10

【地图 145】motaSave191，5 条

【地图 156】motaSave223，18 条（最多）
  eid=195 燃烧小恶魔:125:50（17/53）   5714 vs 5991
  eid=177 厄运剑宗（3/31/38）          -63/30 vs -63/80  ← spcost 差 50
  eid=173 灼热战斗法师:900:350（26）   1454 vs 1517
  eid=183 食人魔小队（63）            8508 vs 8140
  eid=194 涅尔玟:25:99-6（68）        26117 vs 25901
  eid=193 火燃法影（6/21/70）         853 vs -63      ← 符号相反
  eid=190 双生地狱蝠:189-2（4/6/17）  1947 vs 5921    ← 差 3 倍
  eid=191 熔岩兽人:6-350（11）        18725 vs 18133
  eid=181 地狱食人魔:70-20（空）      -139 vs -126
  eid=188 迷失的剑王:10-4:70（13/68） 294 vs -126     ← 符号相反
  eid=186 精锐贝基拉玛:1:4-400-50     4061 vs 4186

【地图 188】motaSave281，13 条
  eid=236 死亡人形:780-2-25（空）  67631 vs 67270   差 361
  eid=234 背叛人形（空）           17877 vs 17527   差 350

【地图 225】motaSave297，3 条  ← 唯一在已覆盖地图上的
  eid=279 暗影沃瑞尔  core=21601 vs ruby=26042  差 4441
    装备是 [150,154,149,155,147,157]（dsh_world.bin 是 ...39...）
    第 5 格 147 = 恐鳌之戒:A15:D5，core 里**没有** mequip_has(147) 的分支
    turncount 33、spcost -9 都一致，只有 damage 差
    → 下一步：找 147（恐鳌之戒）在 ruby 里的所有分支
```

### 已知未修机制（按影响面排序）

```
① 装备 147（恐鳌之戒:A15:D5）—— core 完全没有它的分支
   影响地图 225 的 279（本来以为是全修好的，换装备就露出来了）

② @efight 的填充逻辑（96098059:1907 之后）
   scope=1 的技能（突进 36 这类「先手」）只进了 zdskill，
   没转成 efight，导致 efight=[[0]]、怪物不出招
   影响 eid=128 这种「符号相反」的大偏差

③ 回血链路 mrecover / mrecover2 / _add_edamage 的序列对不上
   影响 eid=73（差 5）

④ manareply 调用次数（之前就记过）
   ruby 有 6 处调用，core 只实现了 4 处
   影响 eid=123 / eid=130 的 spcost

⑤ 地图 118 那一组（差数倍到 15 倍）
   疑似整个伤害计算链路缺一个倍数机制，优先挖这个可能一次修多条
```

## 覆盖率现状（2026-12-11 深夜）

```
全存档扫描（305 个存档，5561 次计算）：
  ok 5561（100.0%） / raise 0（0.0%）

这是第一次做到 raise 归零。之前那 3 条"技能 48 越界"
根因是 special_set 没实现导致 name 缺段，不是 Ruby 自身崩。
```

## 今日已完成（2026-12-11 晚）

- **263（王牌冰封夜魇）damage 修复**：115749 → 209183（= ruby）
  根因：`mrecover2` 漏了 322（回血归零）和 29（淬毒攻击取反）两个门控
- **292（暗影赛特）完全修复**：188337 → 184079（= ruby），turncount 43 → 42
  根因：`1212556` 里 `set()` 之后还有三处单独改 `mdef`（360/292/291），
  core 的 `_apply_enemy_overrides` 只应用了 `sets`，漏了这三处
- **地图 225 live 差分达到 100%**：36 条 一致 32 / 差异 0 / 未实现 4
- gold 全程绿：覆盖度 172/0/2，跨存档 342/342
- 新沉淀的方法：
  · 用 `TracePoint.new(:return)` 抓方法返回值序列，直接看出「调用次数一样但
    总和不同」这类问题（mrecover2 就是这样定位的）
  · 跨语言复刻时，`set(id,hp,atk,pdef,atkspeed,armor,...)` 这类「位置参数」要
    核对每个位置到底赋给哪个字段（core 把 row[5] 当 eva 是对的，但漏了额外的
    `mdef=` 赋值）
  · 属性初始化里「先套表、再单独改某几只怪」的写法要单独提取成 overrides 字段

## 今日已完成（2026-12-11）

- **279（暗影沃瑞尔）完全修复**：damage 12576 = ruby，turncount 35 = ruby，
  ecombo 1.4213 = ruby（精确一致）
  完整根因链见 ①.7；四个提交 705831c / 4a1a0ac / e1b7f30 / 7ea6e06
- **263（王牌冰封夜魇）turncount 修复**：82 → 97（= ruby）
  damage 仍差（115749 vs 209183），线索见 ①.5
- **关键方法沉淀**：
  · `TracePoint.new(:line)` 里 `t.binding.eval('@var')` 可抓任意实例变量变化，
    绕开 battle_ref 的 `_lt`（set_trace_func）覆盖
  · 复制 `Data/Scripts.rxdata` 到 `.tmp/data117`，改其中某个脚本的某行加
    `$stderr.puts`，再把 `rgss_shim.rb` 的 `DATA_DIR` 临时指向副本，就能在
    「真实加载的脚本」里插调试输出——这是确认 Ruby 实际执行路径最可靠的办法
  · `Ripper.sexp` 能精确算出某个 `if` 的 then_body 行号范围（比缩进匹配可靠）
  · **Ruby 的 eval 行号 = `Data/Scripts.rxdata` 行号 + 1**（`load_scripts` 里
    拼了 `"class Object\n"` 前缀）
  · **Ruby 1.8 的整数除法**：`75/2 = 37`，Python 的 `/` 是 37.5，跨语言复刻时
    凡是 `/` 对整数都要检查
- **gold 全程绿**：覆盖度 174 total / 172 ok / 0 diff / 2 skipped；跨存档 342/342

## 今日已完成（2026-12-10）

```
· ✅ 支援技能数据通道打通（dsh_supskill.txt）
   panel 侧导出 helper/io/dsh_supskill.txt（kind<TAB>value，一行一条）
   state.py / battle_ref.rb 在 EnemyReady.refresh 之后读取
   enemy_property.py 只用 state.supskill（不再 _build_supskill 自建，
   避免和 Ruby 的「快照为空」产生假差异）
   临时快照验证：Ruby 与 Python 完全一致（damage=2124124、turncount=1170）

· ✅ var163（亡灵协同）修复
   EnemyReady.refresh 重置后需要按源类型重新计数：
   world 源遍历地图怪，save 源 refresh_replica 不填充 → 0
   修 eid 244 的 ehp 70000 被错压成 58100（turncount 8 vs 11）

· ✅ 地图 225 的 4 个缺口（18 只 raise -> 0）
   battle_end var232 恢复（含 mallbuffsave 拷贝）、
   生命流失加成（var232 kind 5）、怪物被动 252 崩裂禁锢、239 集火号令

· ✅ enemy_end_debuff 34（驱逐取消魔免）
   往昔之园的 39 条 SKIP 全是这一条缺失

· ✅ support_skill 补 6 个（376/198/158/210/256/308）
   从 9 个 case 扩展到 15 个（Ruby 的 14 个全覆盖，332 是额外）

· ✅ 实机对拍全通
   地图 92（33 洗礼）     34/34
   地图 194（92/91/67）   36/36
   地图 74（33/34/35）    42/42
   支援技能已实机验证 6 种：33/34/35/67/91/92

· ✅ 全游戏覆盖率 99.9%（5558/5561，剩 3 个 Ruby 也崩的技能名越界）
```

## 今日已完成（2026-12-08）

```
· ✅ 机制覆盖率清零（2026-12-08 晚，M2 追加）
   mota/core/tests/test_cover.py（lead 建）174 条样本：48 只怪 × 多装备 × 两种输入源
   结果：diff 29 → 0（ok=168 / skipped=6），KNOWN_DIFF_MAX=0；其余 6 个测试全绿
   三处根因修复：
   1) 多怪对 A / 倒影 5 条：battle_init 漏了「目标重置为最后一只怪」
      （@rtarget=@elist.size-1，96098059:1139-1140）——单怪战斗恰好无影响，
      所以 test_scan 一直没暴露；补上后 212×4、234 与 Ruby 逐值一致
   2) 85/68/182 探针 19 条：GameActor 不处理 eset 表——Monster.Load 末尾调
      equipLoad（1212556:898，两种输入模式都生效）改写 54 件武器的
      str_plus/dex_plus/atk/pdef/mdef + 4 条名字；game_actor.py 新增
      apply_weapon_eset（22572262:4-63 逐条转录），角色属性与 Ruby 逐字段一致
      （含 magicpower 7560 这种派生链）
   3) enemy_property.py 追加的机制实现：超新星 65（+技能 17/66）、
      突进 36/凤凰冲击 24 夺先手、盛宴 37、怪物被动 3/4/5/9/13/14/18/21/32/
      45/46/54/55/68/70/153/203/223/280、主动技能 7/12/16/33/43/47/48/58/61/
      69/76/79/80/274 + 前置 23/63/117/298、行动列表展开、闪电链 85/182、
      多怪对 A（5552905:712-754）、edamage setter 语义（_set_edamage）
   保留的 6 条 skipped（全部是「Ruby 参考自己也算不出」或刻意 raise）：
      eid=220 技能名越界 ×2（Ruby 同样崩）、回音击 40 ×2（需要地图运行时
      精灵计数）、嗜血术 60 ×2（zdvalue 配对有一个未解微差，宁可 raise）
   注意：mota/core/optimizer.py 是会话里出现的不明未跟踪文件，非本任务产物
```

```
· ✅ （2026-12-08 夜）calc_service 上线 + panel 协调完成
   mota/core/calc_service.py：用纯 Python 替代「第二个 Game.exe + CALC 脚本」
   协议与 CALC 完全一致（calc_req / calc_resp / calc_heartbeat），panel 无需改格式
   支持：装备组合+槽+evid、技能 tag（n/s<id>/k<槽>_<id>/c<12值>）、
        被动切换（第 7 字段 0/1 和 >200）、跨地图（静态事件表）
   实测 1.36 ms/组（游戏内 Ruby 慢 10~50 倍）
   test_calc_service 17 项

· ✅ （2026-12-08 夜）真实快照对拍工具 pair_live
   python -m mota.core.tools.pair_live
   读 helper/io/dsh_world.bin → 当前地图每只怪 ok / DIFF / SKIP + 一致率
   面板侧也能直接用

· ✅ （2026-12-08 夜）与 panel 会话的协调（handoff/双方状态.md）
   核心修复：calc_service 空闲时每 5 秒写心跳（否则 MAX_IDLE=120 会误判卡死）
   -2 哨兵：实现后检查发现 panel 只认 -1，-2 会被当成「正常伤害 -2」→ 回退
        panel 随后加了 _invalid(v)（02c667a），现在 -2 可以安全启用了
   panel 的 70631cf 已验证：MAX_IDLE 120、DSH_CALC_ENGINE 开关、core 分支启动均正确

· ✅ （2026-12-08 夜）冰系技能补齐（地图 206 的阻塞）
   88 冰霜新星 / 89 冰封禁制 / 90 极寒之触 / 93 极寒领域
   221 抗性皮肤 / 290 寒冰尖刺 / 87·365 行动列表分支 / 对 A 阶段技能吸血
   7 种核心被动（226 冰潮1 / 253 冰潮2 / 329 真红 / 227 冰川1 / 254 冰川2 / 328·331 川潮）
   地图 206 覆盖度：ok 3 → ok 6

   试过但回退：
   · 87 霜冻护甲 / 60 嗜血术 → gold 出现 7 条 turncount 差异，eturn 推进逻辑不对
   · 91 精气光环 → 实现后整张地图全崩（冒出「玩家主动技能 85」），原因未查

· ✅ （2026-12-09）修 _skill_description 的 BOM 截断
   Ruby 1.8 的 `[3, size-3]` 按**字节**跳过 UTF-8 BOM（3 字节）；
   Python 用 `text[3:]` 会跳 3 个**字符**（BOM + 2 个汉字），
   实测「本回合不攻击」被吃成「合不攻击」。
   改用 `encoding="utf-8-sig"` + 不截断。gold 零回归。

· 🔶 （2026-12-09）发现但未解的疑点：efight 与 efightvalue 疑似错位
   复现：eid 225（狱炎魔导师）在 cover_motaSave280 里，
   Ruby trace 给出 `efight=[[61, 60]]` 但 `efightvalue=[["750", "120-15-0"]]`。
   "750" 是技能 24 的参数（name 第 2 段），"900-3" 才是 61 的（第 4 段）。
   Python 侧按 kk 逻辑算出来是 '900-3'（和 Ruby 的 "750" 不符）。
   已排除：kk 推进次数（Ruby 每个 scope 只推一次，我一度误改成两次导致越界）；
           zdvalue 的 push 与 zdskill 配对；冒泡排序三个数组都交换了。
   影响：技能 60 嗜血术实现后 gold 出现 4 条 turncount 差异（44 vs 37 等），
        因为拿到的参数是错的。60 已回退。
   下一步：用 Ruby 单独跑 battle_init，打印排序前后的 zdskill/zdvalue/zdnum 三数组。

· ✅ （2026-12-09）覆盖率 93.1% → 95.8%（5102 → 5250 / 5480）
   本轮补完：昏睡红茶 var232 / 引燃 62 / 法力燃烧 44（+erecover2）/
   灵魂燃烧 163 / 死亡 84 / 驱逐 34 / 雪葬系列 229·242·273·335·336·357（105 行）
   两个基础设施修复：
     · _skill_description 的 BOM 截断（Ruby 按字节跳 3，Python 按字符跳 3，
       把「本回合不攻击」吃成「合不攻击」）
     · ecleardebuff 里「不在 51 个 case 里」的 debuff 不再 raise（Ruby 的 case 落空）
   踩过的坑：雪葬技能名 `雪葬☆Lv1|4:128:128:64`，Ruby 的 .to_f 宽容取 4.0，
   Python 的 float() 会因冒号报错（覆盖率一度崩到 92%，修好后 95.8%）

· ✅ （2026-12-09 下午）efight/efightvalue 错位已解（60/87 解锁，+122 次）
   根因：Ruby `96098059:1373-1374` 在技能 24（凤凰冲击）分支里**先删 @efight，
   再用删后的 size-1 去删 @efightvalue** → 删掉的是倒数第二个元素。
   这是游戏脚本自己的不对称 delete_at（36/94/339 也有同款），必须照抄。
   修好后 eid 225 的 `efight=[[61,60]] / efightvalue=[["750","120-15-0"]]`
   与 Ruby trace 一字不差。
   连带修复：
    · enemy_skill 61 用 svi 宽容取段（Ruby 的 nil.to_i = 0）
    · 新增 ruby_to_f（Ruby 的 String#to_f 宽容前缀解析）
    · ActorView.FIELDS 漏了 skillminus（默认 0 → 玩家技能蓝耗恒为 0），
      eid 146 的 spcost 127 vs 147 就是它；缺省值改为 1.0

· ✅ （2026-12-09 下午）覆盖率 96.0% → 99.9%（5259 → 5477 / 5480）
   两小时补完剩下的 51 类缺口，按顺序：
    · 60 嗜血术 / 87 霜冻护甲（+ mturn_combo_ok 的攻速削减）
    · mdebuff 88/89/90 的逐回合与到期效果（88 在 mcleardebuff 里**没有 case**）
    · 技能 120 地震 / 230 阴邪凝视的蓄力，edebuff 93/120/230，mdebuff 120
    · 被动 378 恶魔狂热、精气光环 91（重复行动列表）
    · 微光披风 155 的破隐一击 + counterskill2 / Untouchable（+23 次）
    · 严寒灼烧 97 / 寒冬诅咒 98
    · **回音击 40（+33 次）——原以为要注入端补数据，其实可以算**：
      character_name = 最后一个条件成立的 page 的 graphic，
      page 条件只看开关/变量/独立开关，存档里全都有
    · 关键副作用修复：部分存档把 `$game_self_switches` 直接存成普通 Hash
      （游戏脚本替换过），按类名找不到对象 → 独立开关全被当作未设置。
      存档分段位置固定（第 3 段），save_reader / ruby_ref 都补了位置回退
   验证：eid 202（motaSave260）两边事件计数都是 5、damage 756 一致
   现状：跨存档 342/342 全对、test_cover 172/0/2、10 个套件全绿
   剩余 3 次：技能 48 的 name.split(':')[2] 越界（Ruby 自身也崩，保留报错）

· ⬜ 下一步（core 侧，2026-12-10 20:20 收尾版）

   ① 支援技能实机验证（9 种）—— 需要玩到对应地图

   ①.5 地图 225 的 21 条 DIFF（2026-12-10 发现，2026-12-11 进展）
        263 是「小队作战」（技能 64），展开成 9 只：
          253/261/262 + 246×2/247×2/248×2

        ✅ turncount 已修复：82 -> 97（= ruby）
           根因：242 的 switch206 判断是**双分支**，core 只实现了 AOE 那支，
           导致 263（sw206=false）把 9 只怪全打了一遍。
           修复提交 7ea6e06（242 按 switch206 分两支）。

        ✅ damage 也修复了（2026-12-11 晚）：115749 -> 209183（= ruby）

           根因：mrecover2（5552905:3747-3777）有三个门控，core 只实现 198：
             if value>0 && @estatus[322]!=nil  → value = 0
             if value>0 && @estatus[29]        → value *= -1（淬毒攻击）
           漏了这两个，core 把 47555 全当回血，把 @edamage 从 209183 压到 115749。
           用 TracePoint(:return) 抓 ruby 的 mrecover2：28 次调用总和只有 838，
           core 同样 28 次但总和 47555 —— 差异一目了然。

           ✅ 292（暗影赛特）也修复了：188337 -> 184079（= ruby）
           根因：1212556 里 set() 之后还有三处单独改 mdef
             （1371: 360=-33、1513: 292=-10、1517: 291=-40）
           core 的 _apply_enemy_overrides 只应用了 sets，漏了这三处。
           mdef 25 -> -10 → enomagic 0.75 -> 1.1 → mtd_extra 613.5 -> 899.8
           → 每回合少打 150 → eatimes 33 vs 32 → turncount 43 vs 42。

           ✅ 地图 225 live 差分：36 条 一致 32 / 差异 0 / 未实现 4，一致率 100%
               （未实现的 4 条是 284 本身 SKIP）
        原记录：
       pair_live（地图 225）36 条：一致 15 / 差异 21
       差异怪：263/279/282/280/281
       263: core=142638 ruby=230253
       279: core=19999  ruby=13629
       282: core=13587  ruby=8430
       280: core=8731   ruby=7302
       不是技能 85 引入的（回退后仍在），是地图 225 的别的机制，
       之前被 SKIP 掩盖。明天逐只对比 Ruby 的中间量（oldmshield/mshield/edamage）。

   ①.7 279（暗影沃瑞尔，单怪）的 DIFF 根因链（2026-12-10 收尾）
        · oldecombo: core=240（怪的 agi 初始值） vs ruby=202（减了 38）
        · → ecombo: 1.549 vs 1.421
        · → etd（怪每回合伤害）: 916.8 vs 841.1
        · → eatimes: 32 vs 28
        · → turncount: 38 vs 35
        · → damage: 18164 vs 12576
        已排除：ea/md/mshield/mdecdamage/emakedamage/ecrit/pmiss/mtd 全部一致
        已定位（2026-12-11）：
          · ruby 的 oldecombo 从 240 减到 165（减 75），发生在第一次 enemy_skill 时
          · 手动把 core 的 oldecombo 设为 165 后 damage 12283（接近 ruby 12576）
          · 所以「减 75」是 damage 差异的主因
          · 但 turncount 仍是 38（ruby 35）—— 这是「另一个独立问题」
            （eatimes 32 vs 28，涉及 esd/pcs，与 oldecombo 无关）
        ✅ 已完全修复（2026-12-11）：damage 12576 = ruby，turncount 35 = ruby，
           ecombo 1.4213 = ruby（精确一致）

        完整根因链（TracePoint + 临时改 Scripts.rxdata 副本实测）：
          1) oldecombo 240 -> 165：my_skill 的 1629 行
             `@oldecombo[target]-=a[3]`（a[3]=75）
          2) oldecombo 165 -> 202：enemy_end_debuff 的 when 242（6903-6951）
             `@oldecombo[q] += i[2]/2`（Ruby 1.8 的 75/2 = 37，整数除法）
             → 净减 38 → ecombo 1.4213

        Ruby 1378 的 `if $tuihua==false && $game_switches[206]` 是**双分支**：
          · then_body 行号 1379..1553（AST 实测）：AOE，for i 每个怪
          · 1556 else（1557-1740）：单 target，含 1629
        core 之前只实现 AOE 分支 → 263 被错打成 AOE、279 被 switch206 拦住。

        四个提交：705831c（去 switch206 拦截）/ 4a1a0ac（enemy_end_debuff 242）/
        e1b7f30（整除）/ 7ea6e06（242 按 switch206 分两支）

        用 Ruby 读 Scripts.rxdata 第 117 个（主角技能）确认 1629 行：
          @oldecombo[target]-=a[3].to_i    # a[3]=75，就是减 75 的代码
          @espcomp[target]+=a[3].to_i
          @ecombo[target]=Math.sqrt(...)/10

        1629 的上级 if 是 switch206（1378），但 TracePoint 实测它执行了
        → 说明 switch206 在那一刻实际为 true（MYSKILL 打印的 false 可能是 Hash inspect 差异）

        结论：core 的 242 收尾被 switch206 拦住（2680 return True）是错的，
              应该执行（把收尾移到 switch206 检查之前，用 rtarget）
        下次可以试：把 @oldecombo 换成 HookArray（覆盖 []=）或在 5552905 的
        initialize 里加 hook——但需要改脚本（battle_ref 用 dsh_world.bin 的脚本，
        不能直接改归档目录）
          @oldecombo[target] -= a[3]（75381327:3257）
          —— 和 core 的 242 分支补的「收尾」是同一处（a0a8809）
        矛盾：242 的收尾在 switch206 里（2755-3479），但 trace 显示 sw206=false
              却又执行了（减 75 生效）—— 需要确认 sw206 在 242 收尾时的真实值
        下一步：确认 sw206 在「242 收尾」和「mturn_damage」之间的差异
               （可能 trace 读取的 $game_switches[206] 是 Hash 的默认 nil）
        和 263 是同一类问题（eatimes 差 → turncount 差 3）

   ①.6 玩家主动技能 85（爆破人形V1）保持 raise
       当前装备 [150,154,149,155,39,157] 会触发它 → panel 显示 -1
       实现后 pair_live 变 21 条 DIFF（但回退后仍在，说明不是它的锅）
       success_magic 已加（158 实现，187/228/162/71 等装备分支待补）
      句芒传承 577-580      210 回溯共鸣 + 332 月之祝福
      妖精之泉 317-320      148 活体护甲
      中路战场 353-357      158 幽冥守卫
      不朽山谷 339/342/343  156 禁魔
      多兰大陆 443-459      308 梦境缠绕
      炎煌传承 516          198 壮烈成仁
      鵐目山脉 398/400      256 再装填
      圣光礼拜堂 630-637    345 天国恩赐
      （376 激光天网：eid 949 基恩修补匠，地图未知）
      验证方式：切过去跑 python -m mota.core.tools.pair_live

   ② panel 灰度切换（阶段 1 四个条件已满足，见 handoff 路线图）
      DSH_CALC_ENGINE=core 跑，出问题改回 ruby（协议没变）

   ③ 充能覆盖（第 8 字段）/ var 覆盖（第 9 字段）
      panel 当前不发这两个字段，低优先级

   ④ 跨地图的运行时坐标
      快照数据限制（只带当前地图 events），暂不可修

   —— 以下 12-10 已完成 ——
   ✅ 支援技能数据通道（dsh_supskill.txt，state.py + battle_ref.rb）
   ✅ support_skill 15 个 case 全覆盖（376/198/158/210/256/308）
   ✅ var163（亡灵协同）按源类型重新计数
   ✅ 地图 225 的 4 个缺口（battle_end var232、生命流失、252、239）
   ✅ enemy_end_debuff 34（驱逐取消魔免）
   ✅ 3 张实机地图 pair_live 100%（地图 92 / 194 / 74）

· ⬜ 全游戏覆盖率现状（2026-12-10 实测）
   5561 次计算：ok 5558（99.9%） / raise 3（0.1%）
   剩余全部是「技能 48 名称越界」，Ruby 参考也算不出（保留 raise）
```

```
· ✅ （面板/数据）新装备 141 动力假腿(一阶):MI20:D5 —— atk/pdef/mdef +10、MI20、充能；
   已确认 panel/out/database.json 认识它（无需重建数据），第四章暂不设池所以直接参与推荐；
   注意：同为充能装备，MP/充能的实际结算由 core 侧 M3 建模，面板的蓝耗估计暂不含它
· ✅ mota/core/game_actor.py：Game_Actor 派生属性 Python 复刻（★主角面板属性.rb 全量）
   power1/2/3、str/dex、maxhp/maxsp、armorbreak、atkspeed、shield、miss、
   hprecover/sprecover/sprecover2、vampire/magicvp、hitrate、defence、
   magicdef、skilldam、skillminus、magicpower、agi/int/hit/eva、
   all_skill/check_buff/get_buff_time/rshield/prshield/decelresi
   权威参考：mota/core/tests/fixtures/actor_gold.json（22 个装备组合），
   python mota/core/tests/test_actor.py 10 项全过，484 项字段对比 0 DIFF
   关键语义（实测）：$game_variables nil→0，裸访问 var226[k] 走 Integer#[] 位运算；
   存档模式不跑 equipLoad（eset 错位赋值不生效）；Integer() 向零截断、
   Int/Int 除法向下取整；快照缺的 $tuihua/$fanzhuan/$jinmo 按 false/[0,0] 处理
   测试：mota/core/tests/test_actor.py（独立可跑，python 直接运行）
   回归：test_damage 4 / test_attrs 5 / test_marshal 21 全部保持
```

## 今日已完成（2026-12-07）
    ⛔ 修 rgss_shim.rb 的 Table bug（重要，参考实现自己错了）
       Table 的 payload 是 20 字节头 dim,xsize,ysize,zsize,count；
       shim 从第 16 字节就取 data，少跳 count → element_ranks/state_ranks 整体偏移 2 个 int16
       后果：$enemies_skills 的 id 全部 +2（227 真实 [6,75] 被读成 [8,77]，
             凭空多出技能 77「恶念瞥视」，于是 battle_ref 算出 41 回合 / damage 113535）
       修复后 Ruby 与 Python 完全一致：[72] / [24,42,60,61] / [31,36] / [6,75]
       gold 随之全变：227 → damage 3208360 / spcost -24 / turncount 481
                     203 → damage 1574 / ea 5015.4（技能 72 剑舞，怪物非永久被动:140-150）/ turncount 2
       注意 mota/_tools/ 被 gitignore，修复副本已放到 mota/core/tests/rgss_shim.rb（入库）
    ✅ 回合循环（cal_enemy）复刻 + 两个样本对齐（2026-12-08）
       203（存档，2 回合） damage=1574 spcost=0 nowin=0 havedamage=true turncount=2 ea=5015 ed=2700
       227（快照，481 回合）damage=3208360 spcost=-24 nowin=0 havedamage=true turncount=481 ea=7200 ed=5200
       实现：battle_init 主段 + cal_enemy 主循环 + 主循环后的「对 A」阶段
             mturn_damage/mtd_extra/mrealdam/emagicdam2/eturn_damage/enormal_attack
             mrecover/mrecover2/manareply/mcleardebuff/player_end_debuff/enemy_skill(enemy 0/77)
             enemy_gain_pass 的 6(闪避)/31(混沌一击)/72(剑舞)/75(反击)、got_damage/got_spcost
       测试：mota/core/tests/test_damage.py（4 项）+ damage_gold.json + 存档副本 fixture
       player_first_active 改成白名单：不在 FIRST_ACTIVE_EQUIPS 里的装备直接 raise，
       不再静默跳过（当前只实现 150/21，其余 33 个 id 已登记行号区间）
       仍缺（命中会 raise 并带 文件:行号）：闪电链 85/182、召唤物、心控 245、荆棘迷宫、
       狂战士之血、怪物主动技能除 0/77 外、玩家主动技能、其它 mdebuff id、多怪对 A
    ✅ 换装扫描（2026-12-08，M2 总验收）
       mota/core/tests/test_scan.py + fixtures/scan_gold.json（79 组，第三章池 14 件单格替换）
       链路：State.from_save → GameActor（角色属性）→ EnemyProperty（怪物 + 回合循环）
       结果：79/79 全部能跑完；78 组与 Ruby 逐值一致；1 组已知差异
       补掉的三个分支：装备 18（寒铁钢爪，96098059:382-388）、
                       装备 42（勇气勋章，37263335:1181-1193）、
                       装备 139（魔童之爪，37263335:1115-1118 + mdebuff 521）
       ✅ 79/79 全部与 Ruby 逐值一致（2026-12-08 收尾）
          最后一条 `[139,147,140,145,8,8]` 的根因：mdebuff 521 的 `mhitrate -= 0.6`
          只在「到期」那一回合生效（i[0]==0），不是每回合生效。
          定位手段：给 battle_ref.rb 加了 `DSH_LOOP_TRACE=1`（TracePoint 跟
          player_first_active / mturn_damage / mtd_extra / mcleardebuff），
          实测 Ruby 前 3 回合 mhitrate 一直是 1.6、第 4 回合才变 1.0。
          修正后：damage=2698 / turncount=4，与 gold 一致
    🔶 机制覆盖度扩展（2026-12-08 下午，半成品，18:00 后继续）
       mota/core/tests/test_cover.py + fixtures/cover_*（174 条样本，48 只怪 + 装备探针）
       现状：ok=138 / diff=29 / skipped=7（覆盖率从 39/170 提到 138/174）
       已补的机制（都带 Ruby 行号）：
         超新星 65、突进 36 + mxuanyun、盛宴 37、嗜血本能 4、亡灵协同 3、上位威压 5、
         领主光环 9、致命一击 13、皮肤硬化 14、魔法免疫 18、过载 21、魔法抗性 32、
         腐蚀皮肤 45、龙裔血脉 46、模糊 54、幽魂形态 55、生命吸取 68、不朽之力 153、
         海妖外壳 203、抗性穿透 223、磐石皮肤 280、破甲熔炎 70、
         首发法球 1/29/31、反击 11/82/83、主动技能 7/12/16/33/43/47/48/58/61/69/76/79/80/274、
         法球 26/29/37、scope5 展开 30/64/135/288/49、金箍棒 170、闪电链 85/182、缚灵锁 171/182
       ⚠️ 29 条已知差异（test_cover.py 的 KNOWN_DIFF_MAX=29 守着，只许减不许增）：
          · 212×4、234×1   多怪对 A / 幻象，差 3~4 回合 —— **最优先**
          · 85/68/182 探针  根因是 GameActor 不处理 eset 表（第四章装备，第三章池用不到）
          · 其余            零星，多为 spcost 差 1
       ⚠️ 还有 7 条 skipped：回音击 40（需要地图事件计数）、技能 48 越界、
          主动技能 60（嗜血术，实现后引入新 DIFF，已按「宁可报错」回退）
       18:00 后第一件事：把这 29 条降到 0，并把 KNOWN_DIFF_MAX 跟着调小
    ✅ 29 条差异已清零（2026-12-08 晚）
       test_cover：174 条里 168 一致 / 0 差异 / 6 条合理跳过（KNOWN_DIFF_MAX = 0）
       三个根因：battle_init 漏了 @rtarget=@elist.size-1（多怪时先打错了目标）、
                 spcost 差 1 是它的下游、GameActor 补 apply_weapon_eset（54 件 eset 表）
    ✅ 覆盖度扫描器 + 补 7 个机制（2026-12-08 晚）
       mota/core/tools/coverage_scan.py：拿真实存档批量测「能不能算」
       覆盖度：早期 0%→100%、中期 70.9%→100%、后期 83%（剩 2 个机制）
       补的：奋勇反击 27、腐蚀毒素 2、怪物主动 10/19/125/22/25、
             debuff 10/62/106/22 逐回合 + 10/62/25 到期还原
       顺带修真 bug：Ruby 的 String#to_i 是宽容解析（"3-300" → 3），
                     Python 的 int() 会崩，新增 ruby_to_i() 替换了 10 处
       后期还剩：mdebuff 技能 3（亡灵协同持续伤害）、回音击 40（要运行时事件计数）
    ✅ 后期补齐（2026-12-08 晚）
       debuff 技能 3 的到期还原（勇气勋章主动，37263335:722-735）—— 后期 83% → 93.6%
       现在只剩 **回音击 40**（占比 6.4%）：
         它需要「地图上 character_name != "" 且名字不含 EV 且 x>=5 的事件数」
         （65115778:216-223 遍历 $game_map.events 的运行时状态）
         但快照里没有 character_name（那是 Game_Event 的方法，要从 @event.pages
         的 graphic 取），存档模式更只有静态事件
         → 按「宁可报错不静默算错」保持 raise
         → 要解决得在注入端多导一个「回音计数」字段（需要关游戏重注）
    ✅ 覆盖度冲到 99.8%（2026-12-08 晚）
       前 140 个存档 × 2971 次计算：ok 2965（99.8%）/ raise 6（只剩回音击）
       中期（offset 100）100%、后期（offset 240）93.6%（回音击 14 次）
       这一轮补的：
         · 玩家主动技能框架（rmcost / is_bkb / enemy_magic_counter / my_skill）
         · 技能 28 风暴之拳、15 雷霆一击、41 惑幻
         · emagicdam（玩家打怪的魔法伤害，之前只有反方向的 magicdam）
         · 雪葬系列 229/242/273/335/336/357：整段包在 `switch206`（真红血脉）里，
           开关关着时**连蓝都不扣**——实测 140 个存档 switch206 全是关的，
           所以按「无操作」处理，比硬啃 200 行装备特判划算
           🔶 支援技能效果（2026-12-08 晚，12 条差异待查）
       列表构建已完成（_build_supskill，99 个怪有支援技能）
       9 个高频 case 已实现（33/34/35/67/92/148/156/332/345）
       但开启后 test_cover 174 条出现 12 条差异、跨存档 342 条出现 7 条
       差异集中在 eid 187（67 绝望）/196（35 退化）/232/235
       已排除：mmiss/mmisszero/oldmcombo 的中间量与 Ruby 一致
       已排除：support_skill2 误报（已改成只对 91 精气光环 raise）
       已排除：efightvalue 的 split 越界（新增 sv()/svi() 宽容取段）
       下一步：逐回合对比 edamage 轨迹，看是哪个 case 的语义没对上
       开关：ENABLE_SUPSKILL_EFFECTS（默认 False）
唯一的缺口：回音击 40（需要运行时事件计数，快照里没有 character_name）
    🔶 跨存档 gold 扩样本（2026-12-08 晚，发现 43 条数值错，待排查）
       fixtures/cover_multi_gold.json：5 个存档（地图 7/15/78/151/170）× 当前装备
       共 118 条，ok 75 / diff 38 / skip 5（MULTI_DIFF_MAX = 38 守着，只许减不许增）
       这批的价值：coverage_scan 只证明「能跑出数」，这批才证明「数对不对」
       差异分布：
         · motaSave1（第一章，装备 [2,1]）  eid 7  damage 273 vs 247、turncount 22 vs 20
         · motaSave60（装备 [12,7]）        回血差 1~2（-90 vs -89、-184 vs -183）
         · motaSave120（[14,21,15]）        damage 819 vs 491、turncount 22 vs 14
       已修：mrecover2 漏了 Ruby 的 `return value.to_i`（5552905:1888），
             导致 47.617*1.8 算成 85.71 而不是 47*1.8=84.6 —— 一次修掉 5 条
       已排除：got_damage 的 maxhp//10 取整（已用整数除法）、mrecover 的 int() 截断

    ✅ **跨存档 gold 全部对齐（2026-12-08 晚）—— 43 → 38 → 27 → 0**
       三个根因，都是「游戏里有一步 Python 没做」：
       ① `mrecover2` 漏了 Ruby 的 `return value.to_i`（5552905:1888）—— 修掉 5 条
       ② 缺 `EnemyReady.refresh` 的变量重置（68781466:36-65）——
          游戏每帧刷新伤害显示都会把 163（亡灵协同）等瞬时变量清零，
          存档里存的是战斗结束后的残留值（163=4），直接用会算错 ehp
          → `EnemyProperty` 新增 `apply_enemy_ready_refresh()` —— 修掉 11 条
       ③ `enemy_overrides` 的 `set` 行长度检查太严（`< 6` 应为 `< 5`）：
          `set(id,hp,atk,pdef,atkspeed,armor=0,...)` 后三个有默认值，
          5 元素的行合法（eid 174 就是），被跳过后 maxhp/atk/pdef 停在
          Data 原始值（50000/0/0）—— 修掉 15 条
       现在：跨存档 118 条 = 113 一致 / 0 差异 / 5 跳过（MULTI_DIFF_MAX = 0）
    ⚪ 历史记录：曾以为 marshal_reader 有解析错位（@data[163] Ruby=0 / Python=4），
       实际两边解析都对，是 Ruby 侧的 refresh_replica 主动把 163 重置成了 0
    ⚠️ gold 对不上的真相（不是工具错）：dsh_world.bin 是 map148/L14，
       而 calc_resp 那 9 条是 map179/L16 + 连招 k0_242 算的；
       calc_cache 里 9 条 gold 的签名全是 V4|179|L16，全库没有一条 V4|148
       → 要交叉验证，需要「与 gold 同一时刻」的快照（旧快照已被覆盖，没备份）
    ✅ 顺带修 calc_server2 的 reload bug：主循环先更新 last_world 再 load_world，
       后者 CRC 不匹配会 return false → 一次抖动就永久停在旧世界
       （日志里留着 WORLD CRC MISMATCH 为证）
       已重建计算副本：539,731 字节 / CALC 26,548 / entries=185，备份 calc-Scripts-20261208-105713.rxdata
       注意：无主游戏时 RGSS 的 Graphics.update 会阻塞，计算副本只在游戏运行时跑帧
M3  ✅ 充能与回复（2026-12-08）
    mota/core/charging.py + test_charging.py（44 项）
    $game_variables[181] 的语义：-1=装备主动效果开启，>0=充能点数
      · 169/55 仙灵之心系（上限 500/999）、186/67 神镜盾/巫师之刃系、185 魔法芒果
      · 合成时按描述「充能N」累加点数（★物品合成:1211-1227）
      · 战斗消耗与击杀积累（战斗结算:425-461）
      · 技能施放前的点数门槛（怪物技能:704-716、主角技能:468/1099/1185/1829）
    实测纠正：185 芒果加的是 hprecover 不是 magicpower，且吃 smhf 乘区（42 = 7×5×1.2）
M4  ✅ 单怪最优（2026-12-08）
    mota/core/optimizer.py + test_optimizer.py（19 项）
    目标：无伤优先 → 净蓝耗最小（无伤 = 绿 damage<=0 或 青 havedamage==False）
    枚举：当前装备 + 单格替换，非白名单不许凑重复 → 当前装备下 55 组
    实测：203 当前掉 1574 血 → 换 42 勇气勋章后 -60；210 当前已无伤 → 换 59 蓝耗更低
M5  ✅ CLI（2026-12-08）
    mota/core/cli.py + test_cli.py（9 项）
    python -m mota.core.cli --save <存档>  /  --world <快照>
    按地图自动选章节池（1~57/58~124/125~163），164+ 无池时降级成「只算当前装备」
    输出「怪物 / 当前 / 推荐 / 无伤(绿青否) / 净蓝耗 / 推荐配装」
```

### M2 的复刻次序（按这个逐段对齐）

```
1 静态属性   battle_init 后：@ea/@ed/@ehp/@emaxhp/@emiss/@edex/@eshield/@enomagic...
             起点在 ★战斗属性初始化.rb:182-221（$data_enemies 的基础值），
             之后是几百个 if @mequip.include?(N) / have_skill(q,N) 特判
2 单回合伤害 mturn_damage / mrealdam / emagicdam
3 怪物打你   @edamage 的累加与 edamage= 的结算
4 回合循环   cal_enemy 的 while，产出 got_damage / got_spcost / have_damage
```

注意：`ea` 不是 `Data/Enemies` 的 `atk`（eid 225 的 atk=0，但 ea=6200）——
怪物攻防是「基础值 + 怪物技能 + 装备 + 光环」叠出来的，不能跳步。

### M1 挖到的、M2 要用的东西

```
Enemy_property 被 7 个脚本重复打开（不是 1 个类）：
  战斗流程定义 4786 行 · ★战斗属性初始化 3824 行 · 怪物技能 7327 行
  怪物地图技能 3258 · 猎手怪处理 1295 · 怪物技能预处理 2052
  伤害显示 1594 · 怪物受伤处理 814 · 主角BUFF处理 451 · 装备属性拓展 132
  战斗结算 1534 · 怪物非永久被动 1045 · 怪物属性面板处理 711
  → 合计 28,823 行（TODO 早期写的「9 个约 11,088 行」口径偏窄）

输出契约（伤害显示.rb:214-222 定的，M2 必须逐值复刻）：
  got_damage    净伤害（负=回血）
  got_nowin     0 可伤害 / 1 显示 ???? / 2 显示 ?????
  got_spcost    净蓝耗（负=回蓝）
  have_damage   ⭐ false = 青色（全程没打进去）；true 且 damage<=0 = 绿色
  got_hprate    怪物剩余血量 %
  got_libra     仅开关 287

现成协议（内核不支持 have_damage/nowin/hprate）：
  请求 eid|equipids|slots|evid  →  响应 eid|evid|equipids|damage|spcost|tag

契约细节见 handoff/战斗核心契约.md
```

---

# 战斗助手 · TODO

> 更新：2026-12-06
> 旧版归档：`mota/_archive/TODO-2026-11-23-full.md`

---

## 今日已完成（2026-12-07）

```
· ✅ 缓存自愈阈值 4MB → 16MB、保留行数 2 万 → 6 万；并把 .bak 合并回当前缓存（76,817 行 / 4.87MB）
· ✅ 去掉每只怪冗余的「当前装备」求值：刷新 11.1s → 6.0s（后补：base 是哨兵时仍补算一次）
· ✅ 审查发现 base 可能是哨兵 9999999999999 → 面板出现 -9999999981705 的荒唐差值，改用 _eval_ok 判无效
· ✅ 候选上限 120 回退到 200（顺序问题会切掉「当前装备的单格替换」）
· ✅ 装备数量导出 wcount：双持判断从「身上穿着 ≥2 件」升级为「拥有 ≥2 件」
· ✅ dsh_build.rb 补 BUILD_TAG 替换；计算端缓存裁剪同步 16MB / 6 万行
· ✅ 新装备：妖精长枪(150) C75:BA7，已穿第一格
· ✅ 修 UTF-8 BOM 事故：PowerShell Set-Content 给 calc_server2.rb.txt 写进 BOM，Ruby 1.8 不容忍，
  计算副本启动即退出（0xB70001），面板连续「计算失败（无结果）」。已按字节剥掉并重建
· ✅ 支援技能研究：$supskill 是被动修正、不占回合；快照新增 data[:supskill]，计算端 load_world 还原
· ✅ 小队作战(64)：容器怪在 Enemy_property 初始化时展开成多个成员，计算副本走同一段代码，无需额外处理
· ✅ 回归集 4 → 12 条（补图172 的 8 只）
· ✅ 第三章装备池定稿（out/chapter_pools.json）：125~163，slots=6，14 件
  8/12/15/18/21/22/42/57/59/139/140/145/147/150
  按用户规则剔除纯材料/低阶合成件（配方表已核对）：精灵布带47、铁树枝干44、贤者面罩36、能量之球37；凝魂之露23(→抗魔斗篷57)；重伤刺刃41(→勇气勋章42)
  章节边界：164「前庭回廊·中」起是第四章（暗影殿堂击杀恶魔骑士梅罗 → 回中央走廊触发事件跳转）
· ✅ 第二章池子保持原样（14 件）：8/11/12/14/15/18/19/21/22/23/24/59/139/140
  用户判断：这些件被动不多，且第二章过程中使用量大，剔除反而会漏掉实际在用的组合
· 第四章暂不设池：新装备未知，设池会把刚合成的新件挡在候选外；护腕12/不死者大盾15 在第四章起主被动失效，等第四章结束定稿时一并剔除
· ✅ 图179 同 eid 多刷新点：改成按「该 eid 自身 hunt 参数是否有差异」决定能否复用，225 无记录→复用、222 有两条不同→仍严格匹配
· ✅ 击杀记录：alias Game_Event#delete，记 时间/地图/evid/eid/名字/最大生命/累计伤害/等级/装备/攻击/防御/三维 → helper/io/dsh_kills.jsonl；面板 S 行显示「上次击杀 HH:MM」
  下步：用它做模型校准（实际打死 = 累计伤害 ≥ 最大生命），Boss 战报也能自动采集
· ⛔ 猎手/领域混合怪（如 222 贝基拉冈，事件猎手组合 [222,225]）不再尝试精确求值：
  显伤的 hunt 参数在我们求值上下文里拿不到（依赖 $190/$375，随时变），
  复刻也复刻不出；改为由「可信度闸」自动丢弃，面板显示「仅近处计算」，不给假推荐。
  保留的成果：floor_damage（227/228/229/230/224 与游戏一分不差）、evid 路由、闸门本身。
· ✅ 击杀记录已跑通：改用「事件消失 / 395 被清空」判定（Game_Event#delete 实测不触发），
  记录 时间/地图/evid/eid/名字/最大生命/累计伤害/等级/装备/攻击/防御/三维，面板显示「上次击杀 HH:MM」
  攻击防御取不到时回退 str/dex（Game_Actor#atk 因 atk_plus 缺失会抛异常）
  已确认重生：事件 38 击杀后 10 秒重新 APPEAR
· ✅ 伤害飘修复：gear_watch 原来每秒对 9 只怪各求值一次，求值端点被塞满导致超时/回落；
  改成「装备/等级/攻击/防御/位置变化才重算」
· ✅ 事件名 bug：$game_map.events[id].name 在 Game_Event 上不存在（要用 .event.name），
  这行异常让 mob_dmg 整段被 rescue 吞掉 → mobdmg 一直是空的（现未修好，但不影响面板）
· ⚠️ 遗留：mobdmg 仍为空（$event_enemy/$event_damage 取不到）；击杀记录的「累计伤害」因此为 0
· 📌 12-07 收尾：17 个提交已推送；进度 179 爱丽丝的城堡1F / 等级 16；缓存 98,988 行（77 种怪 / 58 张地图 / 6.00 MB）
  晚上待办：① 在有支援怪的图验证 supskill 是否让模型更接近游戏值；② 查破法者模型 37056 vs 游戏 ~47752 的 22% 差距；③ 第四章池定稿（届时剔除 12/15）
· ✅ 新增 smoke.py：改完 mota/ 后一键跑「源码 BOM → 注入产物 → 计算副本起得来 → 实跑一轮刷新」
  起因是 BOM 事故（ruby -c 通过但计算副本起不来）。以后提交前必须跑：
  `python smoke.py`（需带 numpy 的运行时 Python；--quick 只查静态部分）
```
## 今日已完成（2026-12-06）

```
· ✅ 光环怪的「最优」也走游戏裁决（B 方案）：注入端求值端点支持技能标签 k<slot>_<id>
  - 注入：请求第 2 字段改为 tags（; 分隔，与 cands 等长）；job 里临时把技能塞进
    $game_variables[183] 再求值，ensure 用保存的引用还原；异常写 dsh_opt_err.txt 并回 err
  - ingame.py：eval_once 支持 tags；加串行锁；不再删 dsh_resp（按 jid 匹配）
  - gear_calc：_ig7 对「当前」「候选」分两次调用（带技能候选也送）；dsh_gear 第 7 列写 'g'
  - live：第 7 列为 'g' 时不再套用「降幅 >70% 不可信」，也不再提示「未含光环」
  实测：石像鬼 48492 → 45371、熔岩兽人 4743 → 1346、精锐贝基拉玛 1874 → 143
· ✅ 修 IPC 竞态（求值卡在 job 0/1 的根因）：游戏端原用 mtime（秒级）判新请求，连续两次求值同秒 → 第二次被丢；面板又会删掉对方响应。
  改为内容判重 + 响应先写 .tmp 再替换 + 面板按 jid 匹配且串行化。
· ✅ 允许同名装备占多格：只对「当前已穿 ≥2 件」的装备放开（唯一能确定拥有多件的情形）
  实测两件加速手套(8) 被搜到并由游戏裁决确认更优（-1764 → -2204）；代价：图165 一轮 16.7 秒
· ✅ 求值覆盖 3 → 5 只：新常量 NEAR_MAX（默认 5，DSH_NEAR 可覆盖），5 只全量刷新 5.6 秒
· ✅ 同种怪多刷新点复用结果：只有 dsh_hunt.txt 非空（有按事件变化的参数）时才严格要求 evid 一致，
  否则三只同种怪会只剩一只显示推荐
· ✅ 求值 job 超 10 秒自动作废（切图/进菜单时 Scene_Map 不更新，会堵死后续请求）

· ✅ 光环怪「当前伤害」改用地图红字本体（注入端 mob_dmg）：石像鬼 25282 → 48492
· ⛔ 下面两条已被「B 方案」取代（见上）：原先光环怪不显示差值、且最优是模型值

· ⚡ 帧率定为 72fps（显示器后来调到了 144Hz）
  过程：40fps → 更卡（144÷40 不整除）；60fps → 好一些但 144÷60=2.4，帧间隔 2/3 交替仍顿；72fps → 顺
  144 ÷ 72 = 2，每帧正好两次刷新；RMXP 逻辑按帧计数，72fps 下游戏速度约为原版 40fps 的 1.8 倍（用户接受）
  世界快照每 30 → 60 帧、状态导出每 15 → 30 帧（保留，抵消一部分高频开销）
  实测：主游戏空闲 CPU 55%（60fps 时）→ 72fps 下走动约 9 成单核，但机器 16 线程，不影响其它程序
  已重新注入并部署（Data/Scripts.rxdata 185 条）

· 📌 今日收尾（12-06）：共 22 个提交已推送到 origin/main（8b380dc → d5d29e1）。
  进度：地图 168 庇护所塔楼4F，等级 15，生命 66254/74000，魔 256/300，
        攻击 4718 / 防御 3582 / 攻速 205% / 护甲 27 / 闪避 0.226%，金钱 26745，6 格
  装备：当前 [42,147,140,139,22,21]；持有 8 件武器、0 件护甲；白名单可双持 8 / 84
  数据：缓存 75,743 行（66 种怪 / 44 张图），train.jsonl 8.0 MB，存档 263 份
  面板：最近 3 只做完整求值（含光环，游戏裁决），其余只显示当前伤害
  遗留项见 P1（237/285 导出、rubymarshal）与 P3（装备池、Boss 校准、嗜血术/小队、范围光环）
· ✅ 修复 10 分钟上下文短路：签名补 switches / vsel 白名单(130,163,181,192,193,226,227,231,232,237,284,292,301) / v181 / sp / states；
  另补 near（真正被枚举的最近 3 只）与 dsh_hunt.txt 内容摘要；持锁方刷新当前伤害可 bypass
  说明：x/y 不进签名——位置的影响已经由 near 与 hunt 摘要体现（猎手/光环参数确实会进计算实例），
  直接放坐标只会让「走两步就重算 9.5 秒」
· ✅ 修复判负时丢弃有限换装候选；回血(<=0)不再被「低于 30%」偏差规则误删；哨兵剔除
· ✅ 修复 dsh_next.txt 非原子写（写 .tmp 后 os.replace）
· ✅ 修复 gear_history 合并逻辑（按 eid 去重后 append，异常不再吞掉整个循环）
· ✅ 修复刷新失败仍更新 last_sig（改为只有 rows 非空才更新）
· ✅ 修复三阶段失败后的保底解析（响应按 ≥6 列解析，tag 取第 6 列）
· ✅ 修复 slot_advice 技能 tag 取错列（parts[4]→parts[5]）
· ✅ 修复计算端响应耗蓝列恒为空（first_flag 补 sp2=sp0，每组合重置）
· ✅ 修复世界快照写死绝对路径（改为 helper/io/ 相对路径）
· ✅ 修复一键部署装错计算脚本（改装 install_calc_server2 / calc_server2）
· ✅ 修复普攻判负时回血被排出有效集（有限伤害含回血；负哨兵不进 min）
· ✅ 低风险收尾：_emit_current 说明挪回 docstring；历史合并补 KeyError；没怪 8 秒冷却；缓存落盘只写伤害整数

· ✅ 部署（2026-12-06 02:00）：世界快照相对路径 + CALC 耗蓝修复已进游戏
  方式：Ruby 原生 Marshal 构建（mota/_backup/dsh_build.rb），没走 inject_state5.py
  原因：inject_state5.py 每次从 .bak 重建，而 .bak 是 2026-07-12 的原版，会覆盖之后所有脚本改动
  校验：game 185 条 / calc 185 条，zlib 全部可解，99990001 与 99990002 各就位，calc 已移除状态导出
  回滚备份：mota/_backup/game-Scripts-20261206-015240.rxdata（calc 同名）

· ✅ 真机验证：verify.py = OK/gear results refreshed，health.py = OK，gear rows=2
  缓存命中 46s → 0.01s：原「刷新当前伤害」每次白跑 46 秒（每只怪各做 3s+6s 游戏内求值）
  技能耗蓝 k0_229 返回 30（修复前该列恒为空串，Python 当成 0 → 技能全被当不耗蓝）

· ⚠️ 已知：verify.py 的「杀旧进程」在本机不可靠（powershell + CIM 查询超时），
  重启后台需手动 Stop-Process 再起 helper_host；否则会继续跑旧代码
· ⚠️ 已知：缓存命中时不再重写 dsh_gear.txt，改为 os.utime 刷新 mtime（verify/live 自愈靠它判断）
· ⚠️ 待实测：距离阈值类光环（退化/猎手参战）跨阈值而 hunt 文件字节不变时，旧裁决可能被复用

· ✅ 修复 A 阶段裸攻防否决：有破防/固伤/已装备主动技能时 per×2、上限放宽到 2×MAX_ROUNDS
  复检抓到首版用 st['skills']（已学会列表，永远非空）等于无条件放宽，已改成 armorbreak/skilldam/combo
· ✅ helper_host 退出时调用 stop_calc()，helper\calc\Game.exe 不再残留后台
· ✅ gear_watch 防抖 / refresh / cross_exact 前后各 beat()，避免 watchdog 误杀（阈值 120 → 300 秒）
· ✅ live.read_state 失败重试 0.1s 并回退上次成功状态；st 为 None 时不覆盖已有 dsh_next.txt
· ✅ overlay.read_lines 读失败返回 None，_tick 保留上一帧不再整窗空白
· ✅ cmd.py 与令牌文件改为 .tmp + os.replace 原子写；os.replace 失败重试 6 次（游戏侧可能正持有文件）
· ✅ 技能耗蓝缓存升 v2 前缀（"v2|<level>|<maxsp>"），旧 {"229":0,...} 整体失效强制重测
  真机第一次没生效：ensure_skill_costs 先判蓝量、后校验版本，低蓝时直接早退，v2 逻辑根本走不到
  已把「版本/上下文校验」提到最前面，蓝量门槛保留在后面
  实测：_probe_skill_sp 对 229 返回 30、226/227 返回 0（后两个是被动技能）
· ⚠️ 已知限制：蓝量 < maxsp*0.5 时本轮不测耗蓝（防止技能没放出来被误测成 0），
  此时 active_skills 的蓝量过滤不生效；蓝量恢复后下一次刷新会补测
· ✅ gear_bases 加 120 秒时效；保留已有 nowin/sp，判负的怪不再被抹成普通伤害
· ✅ overlay --off 提到抢互斥体之前：先 TerminateProcess 结束窗口再删 pid，窗口能真的关掉
· ✅ read_state 返回深拷贝，调用方修改不再污染失败回退缓存（从未读到过仍返回 None）
· ✅ watchdog 阈值 120 → 300 秒（一轮刷新 20~50s，三阶段单阶段上限 180s）

· ✅ 修复游戏内求值丢掉回血：`0 <= v < 1e8` → `-1e8 < v < 1e8`，只排「无法战胜」与错误哨兵

· ✅ dsh_gear.txt 固定 6 列（eid|base|ids|dmg|tag|evid）：同一张图同一种怪的多个刷新点不再串值
  三处写入点（_three_phase / 快速路径 / 回退路径）统一补 evid；tag 为空也占位，旧 4/5 列文件仍可读
· ✅ helper_host 锁改 O_EXCL 原子抢锁；旧锁只有主人已退出才清理，release 只删自己 pid 的锁
· ✅ helper_host 孤儿进程校验：映像须为 pythonw.exe 且命令行含 live.py / gear_watch.py / overlay.py
· ✅ helper_host stop_children 后等最多 3 秒；启动只补不存活的子进程（关 overlay 不再重启 live/gear_watch）
```

---

## 状态摘要

```
游戏：C:\Users\wsc\Desktop\MagicTower
计算实例：MagicTower\helper\calc
数据目录：MagicTower\helper\io
装备格：6 格（第三章池 10 件 → 849 组全枚举）
完整计算：冷启动 20~25 秒（含游戏内求值裁决），缓存命中 0.01 秒
后台：helper_host.py → live.py / gear_watch.py / overlay.py
看门狗：计划任务 RebirthHelperWatchdog（每 5 分钟）
```

---

## 已完成（核心能力）

```
战斗计算
  ✅ 装备 × 技能联合最优（A~G 阶段）
  ✅ 4 格全枚举（组合数 ≤1500 时精确枚举，共 563 组）
  ✅ 12 个技能槽位建议（槽1~槽12），双技能组合 c 标签
  ✅ 技能耗蓝实测 + 按当前蓝量过滤
  ✅ 计算协议支持被动 0/1（开关 69/206）

面板
  ✅ 最近 2 只怪：伤害 / 判定 / 被动 / 最优 / 技能槽
  ✅ 当前伤害每秒独立刷新；结果未出时显示「预估」
  ✅ 锁第一格（Ctrl+Alt+F9）
  ✅ 状态超 30 秒未更新显示「[暂停]」
  ✅ 普攻失效但有技能方案时显示「技能可解」
  ✅ 负伤害（回血）正常显示，不再误判「当前已最优」

稳定性
  ✅ 原子写入、死锁清理、超时黑名单、缓存 V4 签名
  ✅ 缓存损坏自愈 + SQLite 镜像（cache_db.py）
  ✅ 状态导出：内容不变只刷新时间戳（File.utime），不误判过期
  ✅ dump_world 每 30 帧；世界快照 15 秒兜底 + 关键变量触发
  ✅ 监听心跳 + watchdog + verify.py 更新后自检
  ✅ 计算日志自动裁剪（>512KB）

工具
  ✅ health.py / regression.py / compat_check.py / equip_browser.py
  ✅ collect.py 离线采样；surrogate.py 装备权重代理模型
  ✅ deploy.py 换版本部署；backup.py + restore.py 备份
```

---

## 待办（按优先级，2026-12-06 重排）

### P0 · 下一轮就做（影响数值 / 稳定性）

```
✅ 技能槽实验（2026-12-06）：槽位确实影响伤害，且因怪而异
   eid 191：k0~k2 = 1698，k3 = 2277，k4 = 3241，k5 = 4204（2.5 倍差）
   eid 187：k0~k2 = 49694，k3/k4 = 49471（0.45% 差）
   两只怪的最优都在 k0~k2，所以现在写死 k0 恰好没吃亏，但不是保证
   → 改成 k<slot>_<id> 真搜索；代价约 6 倍技能请求，刷新 +1~2 秒
✅ A 阶段别再裸攻防否决：有破防/技能时 per×2、上限 2×MAX_ROUNDS（无破防行为不变）
✅ 按蓝量过滤技能：耗蓝缓存升 v2 后旧的 0 值会整体失效重测（重测需游戏在跑）
✅ helper_host 退出时 stop_calc()，计算器不再残留后台
✅ gear_watch 防抖/refresh/cross_exact 前后各 beat()，watchdog 阈值同时放宽到 300 秒
✅ 状态文件读失败：read_state 重试一次并回退上次成功状态，且返回深拷贝；st=None 不覆盖面板
✅ 命令通道与令牌文件改原子写（.tmp + os.replace，替换失败重试 6 次）
✅ 旧值覆盖：gear_bases 加 120 秒时效，保留已有 nowin/sp（判负不再被抹成普通伤害）
✅ 半行渲染：overlay 读失败保留上一帧；live.py 已原子写，不再需要丢末行处理
✅ overlay --off 挪到抢互斥体之前，按 pid 结束进程（原来永远走不到）

· ✅ 技能槽真搜索：标签从 k0_ 改成 k<slot>_，按槽位优先、48 上限、计算端 10 槽封顶
  实测全量刷新 4.50 秒（A 0.55 / A2 1.36 / B 0.24 / D 0.19 / E 0.54），槽位数没有拖慢
· ✅ 耗蓝探测仍用 k0_：实测 k0~k5 的 sp 都是 30，耗蓝与槽位无关，不需要改
· ⚠️ 观察（待确认）：dsh_gear.txt 给 191 的最优是 1698（k0_229），但面板 G 行显示
  「最优: 当前已最优」。疑似 live.py 走的是 st['bestgear']（游戏自带导出）分支，
  与我们的 gear 行不一致；不影响计算，但会让人以为没得换

· ✅ 面板跟随前台：overlay 只在「面板自己」或「主游戏」在前台时显示，
  切到其它程序/其它桌面 400ms 内自动隐藏；拖动面板时不会自己消失
  实现：ctypes 取前台窗口 → pid → QueryFullProcessImageNameW，排除 helper\calc 的计算副本
  同时把 overlay 里写死的游戏路径换成 paths.game_dir()

· ✅ 统一「近处事件」选择：live 写 near.json 时带上 events（面板按寻路距离选的 evid），
  gear_calc 用 events_for() 以面板选择为准（其余怪仍走 monster_events）
  原因：同种怪有多个刷新点时，面板按寻路、计算端按曼哈顿，选到不同事件 → evid 对不上 → 一直「仅近处计算」
  实测：图158 精锐贝基拉玛 从「仅近处计算」变成 -274（回血 274/回合）；该图全量刷新 8.71 秒

· ✅ 修复三处「Get-CimInstance 直接管进 Stop-Process」的类型不匹配（verify / watchdog / helper_host）
  Win32_Process 的 CimInstance 不是 System.Diagnostics.Process，Stop-Process 会报错，
  而 -ErrorAction SilentlyContinue 把错误吞了 → 杀进程一直静默失败：
  verify.py 永远杀不掉旧后台（所以之前改了代码重启还是老行为）、watchdog 也从没真杀过卡住的 watcher
  修法：`ForEach-Object { Stop-Process -Id $_.ProcessId -Force }`
  实测：verify 前后 pid 由 19568/2544/1452/21912 变为 5808/4848/14572/21436
· ✅ 游戏内求值接受负数（回血）：新增 _eval_ok(v)（排除 -1 失败码 / >=1e8 / <=-1e8）
  _emit_current 两处与 _ig7 裁决路径统一用它；回血配置不再被显示成承伤
· ✅ dsh_gear.txt 固定 6 列（eid|base|ids|dmg|tag|evid），tag 为空也占位；
  live 侧原本就预留了「第 6 列 = 事件 id」的比对，现在真正生效
  实测：evid 匹配 → 正常推荐；不匹配 → 显示「仅近处计算」，不再把两只同种怪串成一行
· ✅ helper_host 抢锁改为 os.O_CREAT|O_EXCL，release 只在锁内容是自己 pid 时删除；
  实测第二个 host 输出「another host running, exit」
· ✅ helper_host 杀子进程前校验映像名与命令行（NtQueryInformationProcess 取命令行），
  stop_children 后最多等 3 秒，且只补「已死掉」的子进程，不再全杀全起
· ✅ 组合爆炸时先按优先级拼接再截断：当前 → 未知权重装备试穿 → 缓存种子及单格邻域 →
  全部单格替换 → 加权前 200（原来按追加顺序切，后两类永远进不去）
· ✅ build_combos 额外返回过滤后的 items，G 阶段复用（不再用全背包绕过章节池与流派过滤）
· ✅ near.json 按 dict 解析（pos/map 匹配才采用，list 保持兼容），不再因格式不符静默退回曼哈顿
  实测全量刷新 4.93 秒；熔岩兽人最优从 1698 变成 1598（G 阶段找到幽冥披巾那套）
```

### P1 · 便携与部署（换设备前必须解决）

```
✅ inject_state5.py 改为以当前 Data/Scripts.rxdata 为底重建，.bak 只在不存在时创建
   （.bak 仍是 2026-07-12 的原件，作为一次性回滚点保留）
✅ rebuild_calc_scripts.py 路径按 __file__ + DSH_GAME_DIR/DSH_CALC_DIR 推导；
   插入 CALC 前同时删除 99990001 与 99990002
✅ setup_device.py 遇到已有 config.json 只更新四个路径键、保留其它键、写前备份 .bak
✅ setup_device.py 生成的 bat 改为 set "VAR=值"、% 转义成 %%、pythonw 按同目录查找、
   GBK 无法编码时报错中止（不再静默写成 ?）
⬜ 变量 237 / 285 导出不全（vsel 只导整数或 ≤20 长度数组），签名里恒为 None
⬜ rubymarshal 没装在环境里、pypi 不通 → 换机器部署前要先解决
```

### P2 · 性能与工程卫生

```
⬜ 6 格一次全刷新 25 秒 → 目标压到 10 秒内（预筛 / 降采样 / 缓存）
⬜ verify.py 的杀进程在本机不可靠（powershell + CIM 查询超时），重启后台要手动
⬜ helper_children.json / helper_host.lock / overlay.pid 被 git 跟踪，
   每次跑后台工作区就脏 → .gitignore + git rm --cached
⬜ 当前 9 个改动未 commit
```

### P3 · 数据与研究（等实机样本，不急）

```
⬜ 继续攒数值样本：python panel\regression.py add <eid> <游戏值>
   当前回归集 4 只（玛荷拖拉祭祀 / 腐朽行者 / 教团教士 / 教团主教）
✅ 第三章装备池定稿（125~163，14 件；见上）
⬜ Boss 战报校准（生命上限 / 攻击 / 防御 / 攻速 / 魔抗 / 护甲 / 回合 / 实际伤害）
⬜ 嗜血术占不占回合、小队加成 —— 至今未建模
⬜ 范围光环出现后，重看「距离阈值跨过但 hunt 文件字节不变」这条
⬜ 6 格代理模型与 1500 阈值复验
⬜ 装备权重加入「装备对」交互项；缓存键纳入「进阶」（曾试过，命中率下降已回退）
⬜ 命名管道替换文件轮询（等组合爆炸再上，见 RESEARCH.md）
```

### P4 · 明确不做的

```
❌ 内存直读（每版游戏都要逆向，风险大）
❌ mkxp / 纯 Ruby 替换（见下「实验结论」）
❌ 安装包 RebirthHelper-Setup.exe（无限期最后）
```

### P5 · 已降级为「留档待评估」（优先挖战斗逻辑）

```
🕐 公式层粗排
   当初：验证不达标（组内 top3 约 58%，目标 85%）
   现状：core 战斗数值已和 ruby 100% 一致，参照答案可信了；
         最新复测 top30 覆盖 96.8%、top50 覆盖 98.4%
   若要重启：改成「top30 粗排 + 精确收尾」，验收 top1 >= 85%、刷新 <= 10 秒

🕐 并行计算实例
   当初：试过失败，故障转移复杂
   简化版：只用 multiprocessing.Pool 跑批处理，不碰协议、不做分布式健康检查
   收益：4 核 4x；工作量约半天
```

### ✅ 已完成的「换被动推荐」（2026-12-11 晚）

```
原来放弃的理由：「RPGMaker 模板问题」，且只对比 226/227 两套 Lv1。

实际结论：var284 就是「当前选中的被动技能 id」，可选值有 6 个：
  226 冰海之潮Lv1 / 253 冰海之潮Lv2
  227 冰海之川Lv1 / 254 冰海之川Lv2（254 会让 Ruby 自身 ZeroDivisionError，排除）
  328 川潮悲歌Lv2 / 331 川潮悲歌Lv3

实测（279 eid=279 evid=5，core 与 ruby 完全一致）：
  227 川Lv1     -> damage 12576  ← 当前最优
  226 潮Lv1     -> 14362
  253 潮Lv2     -> 14362
  328 川潮悲歌V2 -> 14362
  331 川潮悲歌V3 -> 14362

改动：
· gear_calc.py：从「只对比两套」改成「遍历 5 个可用被动」
  （PASSIVES = 226/227/253/328/331，254 排除；DSH_PASSIVE_ADV=1 才开）
· live.py：提示从「建议切换」改成「建议切到 <被动名>（受伤 N）」
```

---

## 已知边界

```
1. 计算始终 1 对 1：猎手天赋等「参战机制」不在模型内
   打猎手群时实际受伤会高于面板
2. 光环按事件 id 计入，「退化光环」一类动态联动未逐类验证
3. 结果行按「怪物 + 事件」匹配；同图多刷新点不会串值，但挪位置后需等一次刷新
4. 极端组合首次可能卡 20~50 秒，之后进黑名单
5. 世界快照兜底 15 秒：极端情况下计算可能用旧 1~2 个状态点
6. 距离阈值类光环（退化光环 / 猎手参战）：跨阈值时 dsh_hunt.txt 字节可能不变，
   缓存会复用旧裁决；这类动态联动未逐类验证
7. 变量 237 / 285 导出不全（vsel 只导整数或 ≤20 长度数组），上下文签名里恒为 None
```

---

## 常用命令

```powershell
python panel\health.py          # 健康检查
python panel\verify.py          # 改动后：重启 → 刷新 → 自检（必须 rows>0）
python panel\regression.py run  # 回归对比
python panel\compat_check.py    # 换版本巡检
python panel\equip_browser.py 护腕
python panel\admin.py refresh / clear-cache / clear-blacklist / lock-first on|off
python panel\deploy.py          # 换版本一键部署
```

---

## 实验结论（保留记录，勿重复踩坑）

```
纯 Ruby 战斗原型（mota/_tools）
  能做到 1.4ms/场，但角色属性表、事件运行时状态复刻不全
  → 数值对不上，暂停；详见 PROTOTYPE_RUBY.md

mkxp-z（mota/_tools/mkxp）
  能跑游戏脚本、CALC 协议可响应（约 40ms）
  → 需 Ruby3 兼容补丁，窗口仍需真实 GL，收益不明显

战斗公式移植（FORMULA_FEASIBILITY.md）
  公式仅 159 行，但依赖约 2700 处战斗状态赋值
  → 单独移植不可行

代理模型
  受伤最小为目标：recall@100 92.8% / recall@200 97.1%，top5 仅 23%
  → 只用于大搜索预筛，不用于终选
```

---

## 最近完成（2026-11-23）

```
· 4 格全枚举（阈值 1500，563 组合）
· 计算协议支持被动 0/1（开关 69/206），实测 1015 vs 1070
· 修复状态时间戳冻结 → 恢复计算；内容不变只刷新 mtime
· 修复负伤害被 70% 保护规则误判「当前已最优」
· 定位「10 倍数值」= 旧上下文（状态过期），非公式错误
· 结果行带事件 id，按「怪物 + 事件」匹配
· 代理模型方向修正 + SQLite 镜像 + 大搜索权重组合
· gear_calc.py 误改事故：已从备份恢复并重打补丁
```

- ✅ 双技能组合去重（不再出现同一技能摆两个槽）
- 🧪 充能装备：协议已支持按变量181切换开/关；但同一组合两次评估差异大（465 vs 2869），提示默认关闭（DSH_CHARGE_ADV=1 可开），待校准
- 🧹 漏怪/蓝块统计脚本在 mota/_tools（missed_mobs.rb、blue_left.rb）
- 📊 公式层复测（4 格 4 万条，95 训练 / 42 测试组）：
  线性 top1 16.7% / top3 31% / top10 52% / top50 88% / top100 95%
  加装备对交互反而更差（top50 78.6%）
  结论：仍不能替代模拟；只适合 >1500 组合时做预筛（top100 保 95%）
  ⚠ 之前「recall 92.8%」是排「最差」的指标，方向写错了，已纠正
- ✅ 面板接入「被动切换建议」：R 键两套被动对比，切到差的那套时会提示切回（实测 498 vs 519）
- 📌 已知边界：卡牌给的临时技能（如闪电卡牌 buff 41 → 联合闪电 α/β 264/265）不在技能池，
  计算器放了也不生效（实测 242 不变）；用户决定暂不支持
- 🔎 被动研究：变量284=当前被动(226潮/227川)；只改284时川=1832与游戏一致，潮=1956 vs 游戏2081(差6%)；
  开关206是总开关且牵动其他系统，不能简单翻转；被动切换提示仍默认关闭(DSH_PASSIVE_ADV=1 可实验)
- 📈 公式层复测（最新 4 格数据：142 训练 / 62 测试组，14 件装备）：
  top1 38.7% / top3 54.8% / top5 59.7% / top10 74.2% / top30 96.8% / top50 98.4%
  随机基线 1.4% / 4.2% / 7% / 14% / 40.5% / 58.8%
  结论：top30 预筛可用（覆盖 96.8%），top3 仍不足以直接定最优
- ⚡ 提速：技能槽位枚举压缩（同一技能不同槽位结果相同）B 48→4、E 144→12、F 160→4，省约 1.5s
  剩余瓶颈：A 阶段 400 次模拟 2.17s、8 次阶段往返约 1.5s；预筛 top50 可到 98.4% 覆盖（用户暂不做）
- 🧩 5 格适配：改为「锁定首格 + 60 组候选」，单轮 3.4s（全枚举 1587 组在慢怪上要 3 分钟，不可行）
  慢因：低伤组合要打满 260 回合（110ms/次）；6 格时计划锁 2 格 + 并行实例
- 🗂 已挖到「商店9阶段商品表」和「112条合成配方」（脚本145/152，工具：mota/_tools/shop_goods_dump.rb、recipes_dump3.rb）
  用途待定：可按阶段生成装备白名单（<10件）让 5/6 格全枚举；用户暂缓
- 📚 章节装备池已接入（out/chapter_pools.json，按当前地图自动生效）：
  第一章 map≤57：1,2,3,6,7,8,10,11,12,18,59（11件）
  第二章 58~124：8,11,12,14,15,18,19,21,22,23,24,59,139,140（14件）
  当前装备始终保留；其他地图不限
- 📚 章节池补充槽位限制：第一章 2 格（池 11 件）、第二章 4 格（池 14 件含阔剑）、之后不限；阈值 1500
  注意：lock_first.flag 存在时首格锁定，第一章只出 11 组
- 🧠 搜索改为「缓存种子 + 单格邻域」：第二章 4 格从 1471 组降到 84 组；首格锁定开关对所有格数生效
- ⚡ 加速（不改精度参数）：计算器响应加 DONE 完成标记（每阶段不再轮询等待）+ A2 请求去重
  实测 4.6s → 2.8s（A 0.11 / A2 0.24 / B 0.31 / C 0.2 / D 0.36 / E 0.26 / G 1.34）
- 🛠 23:50 事故：G 阶段批量补丁误改到 C 阶段 → 从 20:49 快照整文件回滚后按序重放补丁，已恢复
  恢复后实测：A 2.08s(330) / A2 0.77s(111) / B 0.21 / C 0.22 / D 0.26 / E 0.41 / G 0.72，结果 2852 / 5894
- 🔧 代理模型改为拟合 ≤5 格样本（新增 5 格数据 746 条纳入），权重 17 件；健康检查 OK
- 🔒 安全加固：世界快照 CRC 校验、指令通道 TOKEN 前缀、计算请求上限（4MB/200组合/eid≤5000/slots≤12）
  新增 panel/SECURITY.md 记录风险与残余风险；cmd.py 统一带令牌发指令
  ⚠ 注入端改动（crc 写出、token 校验）需关游戏注入后生效，当前仅计算端生效
- ✅ 安全加固验证通过：CRC 校验正常、令牌通道生效（无令牌被忽略）、非法请求被过滤
  新装备：42 勇气勋章（BA5:D5，图纸合成）
- 🧠 深度修复「亡灵协同」：世界快照刷新签名加入变量163/292；计算端保留快照值；计算副本 new_enemy 计数改为用快照值
  结果：厄运剑髅 hp 6560、伤害 3251、5 回合，与游戏完全一致（之前 5600/923/3 回合）
  ⚠ 需保持 rebuild_calc_scripts.py 的 synergy 补丁，否则复算会退回旧值
- 🪟 纯外置面板：overlay.py（置顶半透明，读 dsh_next.txt），已纳入 helper_host 托管
  游戏内面板用 helper/io/panel_off.flag 关闭（注入改动已生效）
  卡顿缓解：计算实例优先级 IDLE + 换装防抖 1.2s + 关闭游戏内绘制
- 🪟 外置窗口排版定稿：块间一行空行（修正 R 行被过滤/多空行问题）、G 行「装备名 数值 (差值)」、窗口 480 宽、单实例互斥体
- 🐞 修复「只显示预估、不算装备」：监听签名缺少玩家坐标，走动后最近怪变了却不触发重算；已把 x/y 加入签名
- 🐞 修复最近怪错位：计算端改为自己按距离取前 2 只（不再依赖可能滞后的 near.json）；面板无精确结果时显示「计算中…」而不是误导性预估
- 🐞 修复最近怪选错：面板用寻路距离、计算端用直线距离；near.json 改为带坐标，坐标一致才采用（不匹配则回退本地距离）
- 🎮 纯游玩模式：helper/io/play_only.flag 存在时，后台只保留 host（空转），不启动 live/watch/overlay/计算
  游戏内仍导出状态与世界快照（用于之后分析）；需要恢复计算时删除该 flag
- ⛔ 装备互斥：out/equip_conflicts.json 定义互斥对（奥术指环146 vs 恐鳌之戒147/二阶158），build_combos/A2/G 全部过滤
- 📊 第三章装备使用统计（存档 map>124）：139魔童24次、140崎岖24、21相位20、42勇气17、22静谧13、15不死者大盾7、12护腕3、57抗魔3、41重伤2、8加速2
- 🧭 第三章流派池：out/equip_schools.json（magic 146/151/152，physical 147/158/181）；拥有核心件即锁定该流派候选，未婚件走中立池（排除两派专属件）
  面板标题显示 [法术流]/[物理流]/[通用]
- 🔢 6 格动态池：组合数按精确计数（sum C(nz,k)）；池子 ≤1500 组合时全枚举，超出则收敛到「在穿+4备选」
  当前第三章 10 件 → 849 组全枚举；A 3.9s / A2 2.5s / 合计约 9.5s（比采样慢些但精确）
- 🐞 修复 6 格不计算：A 阶段超时从 15s 恢复到 90s（全局 180s）；并禁止「空着格子」的推荐（装备够用时必须塞满）
- 🎯 伤害对不上的根因解决：游戏内装备求值（equip_apply 路径）才是真实值；面板此前用的是 dsh_mobcur 的旧缓存
  修复：刷新时对最近怪用游戏内求值取真实伤害 → 算系数 → 应用到推荐；面板改为「装备阶段结果」优先于 mobcur
  实测：地狱食人魔 557 与游戏一致；涅尔玟 88530
- ✅ 面板当前伤害改为「游戏内求值（带猎手/光环参数）」→ 与地图红字一致（熔岩兽人 29070）
  光环例：黑曜石像鬼「绝望光环」扣护甲 70%、魔抗 30%，是地图数值偏高的来源
## 今日收尾（11-26）
- ✅ 当前伤害：面板读取游戏内求值（带猎手/光环），与地图红字一致
- ✅ 计算失败修复：A 阶段超时 90s、禁用空格推荐、调试日志只在调试请求里记
- ⛔ 已撤掉所有「校正系数」：装备/光环一变比例就失效，反而误导
- ⚠️ 已知限制：光环怪/小队怪的「最优推荐」仍是模型值（偏低）；嗜血术占回合与小队加成未建模
- 📌 下一步候选：让计算窗口拿到完整战斗上下文（光环/小队/支援），需要新的数据通道

- ✅ 多设备支持：路径配置化（paths.py + config.json），7 处写死路径已改
- ✅ setup_device.py 一键部署（写配置/注入/建计算实例/生成启动脚本）
- ✅ export_data.py 数据打包（手动回传 zip，默认约 0.2MB）
- ✅ 文档：PORTABLE.md

- ✅ export_data.py 支持 --to；setup_device 生成「导出数据.bat」（纯游戏也能回传）

- ✅ 最优只算最近 3 只：面板详细显示也改为 3 只，远处标「仅近处计算」（不再是无限「计算中」）
- ✅ near.json eids 去重；最近怪集合与面板详细列表对齐
- ✅ 双光环（绝望+退化）当前伤害对齐：mobcur 改回游戏内求值（超时 6s），实测 33684 / 4701 / 93703 与地图红字一致
- ⚠️ 最优推荐仍是模型值（不含光环），双光环下会偏保守；游戏在后台时当前伤害退回模型值
- ⚠️ 带技能的最优值仍偏低（实测 3146 vs 推荐 1552），已在面板标「最优（估）」；纯装备候选由游戏内求值裁决
