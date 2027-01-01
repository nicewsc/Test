# 面板侧日志（NOTES）


### 范围纠正（2026-12-26）

「8457/8457 一致」只是 **476 个存档的当前图**：189/634 张图、384/1201 个 eid。
540–638 的后段章节（真理之要塞上层、赤炼天盘、外层空间、远古殿堂、恶魔营地、丧钟之塔、
冰冻高地、晴雪城南门、圣光礼拜堂…）没有样本、没验证。A 线全绿 ≠ 全游戏。

﻿﻿﻿﻿## 2026-12-27 · 十三：阶段 3 收尾

- unknown code 25 种全部归类：演出/UI 20 种 + 控制流 5 种（112/113/118/119/413）
- 126 道具增减（门扣钥匙）入 walk；355/655 极简脚本：@a=$game_party.item_number(N) / @a=int
- 111[12, script] → eval_script（@a>=15 这类）
- 201 变量目的地 7 条 → transfer_var（gates.json 把它们错当 map=187 硬记）
- 传送 1992 = 1985 直接 + 7 变量目的地；unknown code 0；walk 未知 404×17 412×11（块解析边角）
- 门 demo：map4 evid11 黄门，items{1:15} → item-14 → 钥匙剩 1 → 公共事件 4
- 商店 302：10 处（map 18/27/64/85/143/147/148/271/292×2）

## 2026-12-27 · 十二：阶段 3 起步 —— 事件解释器 + 跨图扫

- `mota/core/event_interp.py`：页条件（switch1/2, variable, self_switch）/ 活跃页 /
  111 条件分支（0 开关 1 变量 2 自身开关；脚本类 → None=判不了）/ 121-123 / 201 传送 /
  117 公共事件（递归）/ 115,116 / 102 选项；`symbolic=True` 时未知条件两支都走
- `mota/core/tools/event_scan.py`：扫 634 张图 → 命令 code 覆盖 + 传送图 + 可达性
  - 67 种 code / 245927 条：handled 16 种、ignored 26 种、unknown 25 种（都是未解释：318/103/235/322/354/202/203/129…）
  - 传送 201：1985 条（带条件 481）；gates.json 1992/1547 对不上 7 条（102 选项块边角）
  - 可达（图 1 出发，全边走）：606/634；未达 28 = 128、363–386、617、619、620
  - 只走无条件边：165
- 还没做：门/钥匙/开关的「状态转移模拟」、剧情/商店语义、搜索

## 2026-12-26 · 十一：章节边界纠正 → chapter_pools 4–7 + 物理流总表

- 用户纠正：刚开始的是第七章，地图界限从 领主王座(map 358) 起；480 新档 map358 装备 [169,190,155,170,164]
- 重划：ch6 363–471 (map 292–357)、ch7 472–480 (358+)；ch5 314–362；ch4 249–313
- chapter_pools.json 增加 4–7：4=15件、5=8件、6=10件、7=5件(169仙灵之心/190梅肯斯姆/155微光披风/170金箍棒/164紫罗兰战刃)
- physical_equip_pool.json：1–7 章并集 40 个 id（物理流装备总表）
- 注：ch4=164–238、ch5=239–291、ch6=292–357 的地图区间是按存档推的（用户确认了 ch7 从 358 起）
- 用户口径：仙灵之心(半)160、金箍棒170、梅肯斯姆190 不是无用装备（第七章刚开始，统计还早）

## 2026-12-26 · 十：各章存档的装备使用统计（前 6 段）

- 按存档序号分段（与 chapter_pools 的 1-3 章、164 起第四章对得上）：
  1: 1-79 / 2: 80-187 / 3: 188-248 / 4: 249-313 / 5: 314-362 / 6: 363-479
- 段6 从 292（第七章 传奇岁月 开场）起，但内容含 位面战场/不朽山谷/中路战场（攻略叫第六章）——章节号待确认
- 统计写到 mota/panel/out/equip_usage_by_chapter.json
- 低使用候选：段4 的 36/37(各1)、8(4)、84(7)、39(12)、141(13)；段5 的 160(6)；段6 的 42(3)、174(4)、170(5)、188(6)、190(6)

## 2026-12-26 · 九：B 线试点（panel 的 chapter_pools 当候选宇宙）

- chapter_pools：ch1 55 组(slots2) / ch2 1001 组(slots4) / ch3 3003 组(slots6)（equip_conflicts 过滤后）
- 257 个 ch1–3 存档 × 全部池组合 × 当前图怪 → 5,908,881 次 evaluate，**0 raise**（7041 秒）
- 193 档随机 30 组 × 31 只怪 与 ruby 对拍 → 930/930 一致
- 缺口：ch4+ 无池；school 过滤未用于 sweep；技能栏/buff/充能/形态未 fuzz

## 2026-12-26 · 八：82 → 0，全量 8457/8457 全绿（A 线完成）

- 444 eid1：switch206 → AOE 分支只做了 242，补上 335/357、273、336（oldecombo/espcomp/edebuff/estatus273）
- 444 eid447：enemy_lose_pass(153) 里 `sv(a,1)` 又传了 list → 减 0 → estatus309 还在 → 多回血 800；
  改 `ruby_to_i(a[1])`
- 460 eid448：counterskill2 原本直接调 counterskill（多算了 18548）；ruby 的 counterskill2 只做
  82/128/221/290 + Untouchable，重写
- 全量 `scan_saves --quiet`：8457 只 一致 8457 / 差 0；单测 117 OK / 1 skipped


## 2026-12-26 · 七：570 → 82（全是数值差）

- 法球 153/364/295 + 月之祝福；被动 157/155/66/228；enemy_lose_pass 一批；夜魔祭品 var231 四段；160 无敌斩
- 160 漏乘 c(ecritvalue) → 差 1135246（固定 ×3 的那种差）；修后 476 全绿
- 42 个差异档重扫：833 只 → 一致 751 / 差 82（0 raise，全 numeric）
- emirror 越界（152）修复 → 440–445 的 IndexError 清零


## 2026-12-26 · 六：全量 476 档扫完

- 全量 8457 只：一致 7887 / 差 570（42 档，427–476）；1–426 复验仍全绿
- 差分类（534 raise + 36 numeric）：404 法球153、51 被动157、25 lose_pass(153)、12 被动155、
  10 夜魔祭品var231、9 lose_pass(31)、7 被动66、4 lose_pass(72)、3 lose_pass(6)、3 被动228、
  2 lose_pass(54)、2 lose_pass(18)、2 怪物主动160；numeric: eid1×13/449×10/521×7/475×3/454×2/277×1
- scan_saves 每档只打前 20 条 difference → 放开到 100000（之前 570 只看到 333 条）


## 2026-12-26 · 五：构筑上限（挂起）+ 存档 CRC 事故

- 构筑系统 = CommonEvents 68/69/71/72/73「快捷换钱」：`385>=1300` 之后给强者积分 378 而不是金币
- 改 1300→2000（25 条件 + 1 赋值）+ 成就文本；461: var385 1063→2000、gold 22447→23384
- 事故：存档带 CRC 链（脚本132 protect savefile，SAVE_KEY=20240219，链式 crc32）→ 没重算 → 461 打不开
- 已重算 CRC 修好 461；CommonEvents/Scripts 还原回 1300。等有积分档（378 有值）再改


## 2026-12-26 · 四：TODO 重梳 + emirror 越界修复

- TODO.md 重梳：旧 1743 行流水 → TODO_ARCHIVE.md；新 TODO = 阶段表 / 阶段 0 两条线 / DoD / 下一步
- 445 档：440–445 扫出 IndexError（152 妖术 self.emirror[target] 越界，ruby 越界取是 nil）→ 修
  440–445：一致 32/58 → 56/34
- 427–439 仍 150 差；440–445 余 34 差（153 法球 16、enemy_lose_pass 6、numeric 12）


## 2026-12-26 · 三：妖术频率 / 188 否决挂饰 / 微光披风主动

- 152 妖术只 turn0 放一次（mturn=1==mfight.size 后不再 my_skill）
- 188: battle_init epassbreak(q,6/7)、player_miss ehit-=0.1；方法改名 _epassbreak
- 主动: 微光披风隐身 buff7 (94 SP) → 5300482；188 否决之力 buff21 (113 SP) + 换 188 → 5124486

## 2026-12-26 · 二：新档 427-439

- 玩家通用被动 150 神圣霜冻光环 / 301 我方恩赐解脱 / 330 灵动迅捷
- _bluehat_in_party 按对象身份（ruby include? 是 Object#==）→ shield 80 而非 85
- 玩家主动技能 152 妖术 + epassbreak；world var183=[152] 时 152 妖术只 turn0 放一次
- 427-439：210 只，205 → 150 差（153 法球 132 / 155 被动 2）
- 449 迷幻噩梦 @world350(HP6808058,妖术)：5710124；换 157 假腿 → 5568233（-59 蓝 122 回合）

## 2026-12-26 · 一：新档 401-426

- 85/122 爆破人形：mdebuff id 硬编码 85，名字读 skill 85
- Untouchable（counter → untouchable）、ecleardebuff 312、244 能量转移、var226[18] 协同克星、137 绝对净化 + mpurge + del_all_buff
- estatus273（erecover/erecover2）、enemy_end_debuff 273、雪葬 else 分支 per-sid（273 冰花LV2 等）
- battle_end 条件 `{{}}!=0`（空数组也算）、mdebuff 短条目长度守卫、actor_view._src 的 base 方法
- 401-426 537 只全绿


## 2026-12-25 · 八：新档 388-400

- eid 388 梦多古 → 神圣劝化 138（_expand_summon_teams，emirror 100-100-{a0}-{a1}-{a2}、elist+=var234[map_id]）
- 400 档 232 只全绿


## 2026-12-25 · 七：effect_surface.alpha（白天/黑夜）+ 143

- save_reader.effect_alpha + State.effect_alpha；battle_ref 搬 saved_map.@effect_surface.@a（alpha 方法返回 nil，读 @a）
- game_actor._effect_alpha()：198 银月之晶；enemy 86 暗夜猎影 night_time
- 86 分支漏 estatus[86]=a[3]；mturn=0 if nil（不是无条件）→ 1678 if mturn<0 的循环
- 143 致命链接 enemy_skill + ecleardebuff
- 387 档 111 只 / 全量见 TODO


## 2026-12-25 · 六：新档 367-381

- 72→0：var232 1293-1317、1110-1116、142 毒素烙印、270/147/195/145/285/140/141/146/148/267/139/289、
  147/145/285/148/146/140 逐回合/到期、影刃破隐（476-497 / 685-708）、对A法球 141/217
- **player_hidden**：存档 Game_Player @opacity 125（371）→ 之前硬编码 False → 差异。
  加了 save_reader.player_opacity → State.player_opacity → enemy_property player_hidden。
- 妖精之泉 switch166：hprecover+2000（14:492）、emaxhp/ehp*1.2（113:1801）、夜间删事件（110:604）
- 367-381 203/203 全绿


## 2026-12-25 · 五：新档 366 / live 295（164 紫罗兰战刃）

- `_calc_armorbreak` 的 `return int(n)` 截断 Float（armorbreak 30 vs 30.6667）→ 改 `return n`
- world 快照 self_switches 是 RubyHash（类同 5cce0e9）→ 归到 _page_conditions_met 的兼容
- 366 19/19、live 295 38/38 全绿


## 2026-12-25 · 四：新档 364（地图 291）

- 结阵作战 135 / 126 电磁脉冲 / 127 超震声波 / 390 魔法护盾 / 134 神龙摆尾 / 284 绝对防壁
- 20/20 全绿。


## 2026-12-25 · 三：新存档 349-363 的 74 条差异

- eid 329（14 条）：116 决斗的两块（mcleardebuff 278-284 / player_end_debuff 982-994）放反了，互换。
- 天赋 var226（60 条）：1095-1105（21/38）；1345-1370（23/15）；
  另外 10 处 `_skill_name(k)[:12] == "中文"` 改 startswith（Ruby 是字节切 -> 4 汉字）。
  → hprecover 的冰海之川加成恢复，1040.5 = 212.5 + 828。
- 357-359 全绿；363 存档全量见 TODO。


## 2026-12-25 · 二：彻底删 panel 运行时

- 用户确认：helper/calc 没用了、环境变量不需要了、面板内容可以直接去掉。
- 删 helper/calc（38.1MB）；清 DSH_CALC_ENGINE 用户环境变量；停残留 helper_host。
- 删 36 个 panel 运行件 + 旧文档（live/gear_calc/gear_watch/overlay/helper_host/
  calc_server/ingame/cross_exact/surrogate/cache_db/collect/regression/spot_check/
  admin/backup/restore/watchdog/cmd/verify/test_calc/test_pipeline/setup_device/
  health/smoke/export_data/*.md）。
- 留：plan.py / macro.py / rules.py / paths.py / deploy.py / compat_check.py /
  data_check.py / gen_skill_types.py / equip_browser.py / out/ / allow_dup_items.json /
  config.json / TODO.md / NOTES.md。
- 清 io 残留 27 个（8.24MB）、out 运行时件 11 个（21.6MB）。
- 验证：compat_check OK、unittest 117 OK、gold 172/0/2 + 342/342、dsh_world.bin 仍更新。


## 2026-12-25 · panel 侧交接 + 清理

- 接手 panel 侧（核心会话）。
- **删掉 Ruby CALC 那条路**（「第二个 Game.exe」）：
  - `calc_server.py` 重写为 core-only（`subprocess [python, -m, mota.core.calc_service]`），
    删掉 `_rgss_windows / _park_behind / _transparent / _hide_windows / _kill_stray /
    _toolwindow_hide / _nt / suspend / resume / _trim_log / _calc_engine / CALC_EXE`
  - `gear_watch.py` 不再调 `calc_server.suspend()`；`collect.py` 不再 `resume()`
  - `deploy.py` 去掉 `build_calc` / `CALC_DIR` / `link_or_copy`；`setup_device.py` 不再建
    `helper/calc`、不再设 DSH_CALC_DIR/EXE；`paths.py` 删 `calc_dir()/calc_exe()`
  - `gear_calc.py` 删未用的 `CALC` 常量；`health.py` 不再显示 suspended；`overlay.py`
    的 helper\calc 过滤去掉；`backup.py` 的 INCLUDE_FILES 只留 inject_state5.py
  - `smoke.py`：去掉 calc_server2.rb.txt 的 BOM 检查与「计算副本」校验 →
    改用 `mota.core.adapters.rxdata.read_rxdata` 纯 Python 验注入产物；
    `compat_check.py` 删 calculator copy 段，`load_scripts` 改 read_rxdata
    （原来走 inject_state5.load_raw → 依赖 rubymarshal，本机没装会 NoneType 报错）
  - 备注：游戏目录里的 `helper/calc`（40MB 副本）代码已无人引用，可删（这次没动游戏目录）
- **删掉的一次性诊断脚本**：monitor_events / monitor_fast / monitor_console /
  monitor_foreground / monitor_windows / monitor_calc_window / test_desktop / probe_eids
  （以及对应 window_watch.log 等 6 个日志）
- **删掉 0 引用的旧公式数据**（out/）：formula_items.json / formula_by_eid.json /
  item_weights.json / formula.json / dmg_calibration.json / eval_req.log
- 验证：smoke --quick 全过；compat_check OK；新 calc_server 在临时 IO 下能起
  core 服务（0.8s 内 healthy、心跳正常）；gold / unittest 163 等 core 测试未受影响


> 这个文件只记**面板 / 注入 / 游戏数据**这条线的事。
> `mota/panel/TODO.md` 已交给「战斗核心抽离」会话统一维护，这边不再改它。

## 2026-12-08

- 新装备 **141 动力假腿(一阶):MI20:D5**（atk/pdef/mdef +10、MI20、充能）
  - `panel/out/database.json` 已认识它，无需重建数据
  - 第四章暂不设池，所以它直接参与推荐
  - 它是充能装备：真实回复由 core 侧 M3（charging.py）建模，面板的蓝耗估计暂不含
- 新装备 **39 决斗家手套**（pdef +40、dex +600、充能、13500 金），已穿第 6 格；
  同批进背包的还有 **175 仙灵榴弹**（全属性 0、充能、price 0）与 **123 次级净化药水**
  （全属性 0、充能）——后两者是「当武器分类的消耗品」，第四章无池子时会被当成候选，
  效果等同空格；第四章定稿池子时一并剔除
- 过滤「零属性件」：DB 里所有数值为 0 且名字无后缀的装备（123 次级净化药水、
  175 仙灵榴弹 等 54 件）不再进候选；当前装备着的仍然保留
  - 只扫 Weapons 表：两张表 id 会撞车（Armors[8] 是空行），一起扫会误伤正常装备
  - `_ctx_sig` 末尾加 `cfg=zs1`：改了候选生成逻辑就 +1，否则旧签名命中缓存不生效
- 当前推荐里出现「铁树枝干 44」（合成材料、属性全 0）是第四章无池子的副作用，
  等第四章结束定稿池子时随材料一起剔除
- 交接文档已补齐：`handoff/交接清单.md`（仓库内 / 本地未入库 / 游戏目录三处分布）
- 二次审核模型改为 `zai-coding-cn / glm-5.3`，审查与修复验证退回 `deepseek-v4-pro`

## 2026-12-08 收尾

```
进度    地图 143 弧光城 · 等级 18（今天从 16 升到 18）
        生命 193194/348000 · 魔法 313/555
        攻击 14770 · 防御 9860 · 攻速 510% · 护甲 52 · 闪避 40%
        金币 12814
装备    150 妖精长枪 / 154 崎岖外衣(二阶) / 149 仙灵之心(残)
        155 微光披风 / 147 恐鳌之戒 / 157 动力假腿(二阶)
数据    缓存 93,915 行 / 5.86 MB
        击杀记录 667 条（字段完整：等级/装备/攻击/防御/三维）
```

今天新出现的装备（都已确认 database.json 认识）：

```
141  动力假腿(一阶)      atk/pdef/mdef +10、MI20、充能
157  动力假腿(二阶)      atk/pdef/mdef +15、MI20、充能        ← 141 的升级
154  崎岖外衣(二阶)      A50:D8:MD250、充能                    ← 140 的升级
149  仙灵之心(残)        SR0.2:MP500:BL0.1、力+800、攻/防/魔防+40
155  微光披风            MD750:MD%30:MI25、防+60、充能
39   决斗家手套          pdef +40、dex +600、充能
175  仙灵榴弹 / 123 次级净化药水   零属性消耗品（已被过滤掉）
```

面板侧今天的改动：

```
零属性件过滤     _zero_stat_ids()，只扫 Weapons 表（两表 id 会撞车）
候选版本号       _ctx_sig 末尾加 cfg=zs1，改候选逻辑时 +1 强制失效
MAX_IDLE         1800 → 120（Ruby 每轮写心跳，卡死 2 分钟就能重启）
引擎开关         DSH_CALC_ENGINE=ruby|core（默认 ruby，core 分支已实测可拉起）
-2 支持          _invalid(v) = -1/-2；全部伤害判断改用它，不再把 -2 当回血
文档             handoff/交接清单.md、handoff/双方状态.md（与 core 会话共用）
```

待办：

```
· 等 core 补 $supskill 效果（当前图带支援的怪会全部 -2）
· 第四章装备池定稿（届时剔除 12 护腕 / 15 不死者大盾、材料件）
· 击杀记录已攒 667 条，可以做「模型 vs 实际」的校准了
```

## 2026-12-27 晚：存档审验起点 → 500

- 用户：之后存档审验从 500 开始（501/502/503 也有新档）；先不扫存档
- 500 档（map388）：181[169] 46 → 500 补满（switch180 关 → 上限 500），重算 CRC ✓ 备份 .bak20261227

## 2026-12-29 · 复核 500–552（第七章两个小阶段）

- 53 档 956 只：一致 708 / 差 248（45 档），**全是 raise，0 numeric**
- 差类：怪物技能 172 行动列表分支 92、287 9；怪物主动 192 36、174 22、275 12、176 9；怪物被动 306 39、295 12；玩家主动 379 12；首发法球 119 4；破隐/否决 193 1
- 高发 eid: 558(61) 553(39) 603(36) 566(31) 567(22) 554(12) 568(9) 586(9) 589(8)

## 2026-12-29 深夜：500–552 复核清零 956/956

- 补了一大串：172/287 主switch + edebuff 172/275 + 119 首发/法球 + 175 + 306 养料 + 295 星蚀 + 379 治疗守卫 + 287 回合/回血 + 95 灵魂超度
- 174 的 hprate/sprate 要现算 hp/maxhp、sp/maxsp（actor_view 里是 0）；193 蝴蝶破隐一击
- 最终：53 档 956 只 一致 956 / 差 0；提交 20eb94a

## 2026-12-30：1–499 复验（改完 500–552 后）

- 499 档：8834 只 → 一致 8834 / 差 0；其中 50 个档无怪（城镇/剧情图）
- 500–552：956 只 → 全一致
- 合计 1–552：9790 只全绿

## 2027-01-01 · 第七章结束：553–594 复核

- 42 档 707 只：一致 604 / 差 103（全是 raise）
- 差类：二阶恐鳌之戒 20（5552905:2171-2172）；怪物主动 182 30、181 15、347 13；自然的呼唤 249 12（96098059:103-120）；腾焰斗篷 13（37263335:669-671）

## 2027-01-01 晚：553–594 复核 604→706/707

- 补：二阶恐鳌之戒/恐鳌之心公式、buff34+腾焰斗篷(两处 tail)、249 自然的呼唤(自身开关判活跃页)、181/182/347、183/186 + edebuff 183/186
- 249 thing 计数要用 st.self_switches 判 page。
- 剩 1 条：eid 620（182 牺牲 + 183 活血术）numeric 9787086 vs 10195890

## 2027-01-01 收尾：553–594 → 707/707，1–594 全绿

- eid 620 根因：ecleardebuff 把到期 end_debuff 放到循环后 → 同 turn 273(封回血) 清 0 晚一步，erecover 被 ×0；
  改成 ruby 那样同循环内 inline + 去掉 continue（case 落空也要走到 i[0]==0 检查）
- 复验：1–499 8834/8834、500–552 956/956、553–594 707/707 → 共 10497 只全一致
