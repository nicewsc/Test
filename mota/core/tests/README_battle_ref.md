# battle_ref —— 纯 Ruby 战斗参考计算器

不启动游戏、不启动 `Game.exe`，只把「游戏脚本 + 世界快照」加载进一个最小 RGSS 壳里，
然后调用游戏**自己的** `Enemy_property` 算出指定怪物的战斗结果。
它是 Python 复刻的参考答案生成器：同一份快照 + 同一份请求，Ruby 这边出什么数，Python 就该复刻什么数。

主程序：`mota/core/tests/battle_ref.rb`
骨架来源：`mota/_tools/battle_test.rb`（eval 脚本 → 载入快照 → 地图 → `Enemy_property`）
行为基准：`mota/_archive/calc_server2.rb.txt`（`load_world` / `process_request`，逐行对齐）

---

## 一、运行环境

```
Ruby：mota/_tools/ruby/rubyinstaller-3.3.6-1-x64/bin/ruby.exe   （3.3.6 便携版）
游戏：C:\Users\wsc\Desktop\MagicTower（目录写死在 mota/_tools/rgss_shim.rb 里，只读）
```

两个环境坑（都是实测踩到的）：

1. `rgss_shim.rb` 一 `require` 就会 `Dir.chdir` 到游戏目录，所以**命令行里的相对路径会失效**。
   本程序在 `require` 之前先记住 `Dir.pwd`，所有 `--world/--req/--out` 都按原工作目录解析成绝对路径。
2. 这台机器上 `ruby.exe` 子进程只能写仓库内路径，输出请落在仓库里（例如 `.tmp/`、`mota/core/tests/`），
   写系统 Temp 或用户家目录会 `EACCES`。

---

## 二、用法

```bash
RUBY="mota/_tools/ruby/rubyinstaller-3.3.6-1-x64/bin/ruby.exe"
WORLD="C:/Users/wsc/Desktop/MagicTower/helper/io/dsh_world.bin"
SAVE="C:/Users/wsc/Desktop/MagicTower/Save/AutoSave3-Easy.rxdata"

# 批量：请求文件每行 eid|equips|slots|evid（--world 省略时用默认快照）
"$RUBY" mota/core/tests/battle_ref.rb --world "$WORLD" --req req.txt --out out.json

# 从存档读（自包含，不受「快照被覆盖」影响；与 --world 二选一）
"$RUBY" mota/core/tests/battle_ref.rb --save "$SAVE" --eid 203 --evid 38 --equips 150,147,140,145,8,8

# 单条
"$RUBY" mota/core/tests/battle_ref.rb --eid 225 --evid 57 --equips 150,147,140,145,22,21

# 静态属性（只跑 battle_init，不进回合循环）
"$RUBY" mota/core/tests/battle_ref.rb --eid 225 --evid 57 --equips 150,147,140,145,22,21 --attrs
"$RUBY" mota/core/tests/battle_ref.rb --req req.txt --attrs --out attrs.json

# 角色派生属性（armorbreak / shield / miss / atkspeed ...）
"$RUBY" mota/core/tests/battle_ref.rb --actor-attrs
"$RUBY" mota/core/tests/battle_ref.rb --equips 150,147,140,145,22,21 --actor-attrs   # 先换装备再读

# 追踪某个实例变量在 battle_init 里的每次变化
"$RUBY" mota/core/tests/battle_ref.rb --eid 225 --evid 57 --equips 150,147,140,145,22,21 --trace @ea

# 跑 3 遍确认无随机（每遍重新加载输入）
"$RUBY" mota/core/tests/battle_ref.rb --req req.txt --repeat 3 --out out.json

# 排查用：多带 turncount / ea / ed
"$RUBY" mota/core/tests/battle_ref.rb --req req.txt --extra

# 快照里的地图和请求里的 evid 不是同一张图时，可以覆盖地图
"$RUBY" mota/core/tests/battle_ref.rb --req req.txt --map 179

# 快照里缺的瞬时变量，可以临时补
"$RUBY" mota/core/tests/battle_ref.rb --req req.txt --var 130=370 --var 163=1
```

| 选项 | 说明 |
|---|---|
| `--world PATH` | 世界快照，默认 `C:/Users/wsc/Desktop/MagicTower/helper/io/dsh_world.bin`；与 `--save` 二选一 |
| `--save PATH` | RMXP 存档（gzip + 14 段 zlib），与 `--world` 二选一 |
| `--req PATH` | 请求文件，每行 `eid\|equips\|slots\|evid`；空行和 `#` 开头忽略 |
| `--out PATH` | 输出 JSON（每行一个对象）；不给就写 stdout |
| `--attrs` | 只输出静态属性（`battlesw=false`，不跑回合循环），两种输入都能用 |
| `--actor-attrs` | 输出当前角色的派生属性（一行 JSON），两种输入都能用 |
| `--trace ATTR` | 追踪某个实例变量在 `battle_init` 里的每次变化（可重复，如 `--trace @ea`） |
| `--map N` | 覆盖快照/存档里的 `map_id`（`evid` 是「那张图」的事件 id） |
| `--var IDX=VAL` | 覆盖 `$game_variables[IDX]`，可重复；数字/true/false 会自动转类型 |
| `--repeat N` | 同一批请求跑 N 遍，每遍重新加载输入，比对 5 个输出值是否完全一致 |
| `--extra` | 输出里额外带 `turncount`（`got_turncount`）、`ea`、`ed`（`got_ea`/`got_ed`） |
| `--strict` | 不打环境补丁（`Table#[]=` 除外），用于对照原始 shim 行为 |
| `--verbose` | 加载/计算过程打到 stderr |

输出（默认 8 个键，与需求一致）：

```json
{"eid":225,"evid":57,"equips":[150,147,140,145,22,21],"damage":1525304,"spcost":-24,"nowin":0,"havedamage":true,"hprate":100}
```

`damage = got_damage`、`spcost = got_spcost`、`nowin = got_nowin`、`havedamage = have_damage`、`hprate = got_hprate`。
计算抛异常的那条会多一个 `error` 字段，进程退出码为 3。

---

## 三、它做了什么（和 `calc_server2.rb.txt` 的对应关系）

| 步骤 | `calc_server2.rb.txt` | `battle_ref.rb` |
|---|---|---|
| NilClass 安全默认值（影子/分身） | 3–20 行 | `patch_nilclass` |
| eval 游戏脚本（跳过 8 个图形/灯光脚本） | 由游戏运行时完成 | `load_scripts`（`SKIP_SCRIPTS` 同 `battle_test.rb`，183/185 ok） |
| 从快照恢复 `$game_actors/$game_party/$game_variables/$game_switches/$supskill/$game_self_switches/$new_map` | `load_world` 186–213 | `load_world` 同顺序，逐项 rescue |
| `Game_System/Game_Temp/Game_Screen/Game_Player.new` | 215–219 | 同 |
| `$data_*` 懒加载 | 222–236 | 同（`rgss_shim` 已预加载，走 `\|\|=`） |
| `$game_map = Game_Map.new` + 记下 `$dsh_syn = [v163, v292]` | 245–250 | 同 |
| `$game_map.setup(map_id)` 后把 v163/v292 还原成快照值 | 261–268 | 同（`--map` 只改 setup 的 id） |
| `$game_player.moveto(0,0)` | 278 | 同 |
| `Monster.Load` / `Monster.equipLoad` / `EnemyReady.refresh` | 282–295 | 同（refresh 失败只告警，不中断） |
| `@pristine_actor = Marshal.dump($game_actors[1])` | 297 | 同 |
| 每条请求：装备替换（`equip_apply`/`equip_restore`，含 `$game_party.@weapons` 快照还原） | 821–869 | 同 |
| 算之前把 v163/v292 再还原成 `$dsh_syn` | 720–723 | 同 |
| `mk_prop` → `Enemy_property.new(eid, evid)`，取 `got_damage`/`got_nowin`/`got_spcost` | 728–732 | 同（没实现 `$dsh_hunt`，见「已知限制」） |

`--repeat` 每轮重新 `load_world`，是因为 `process_request` 里那句 `$game_actors[1] = Marshal.load(pristine)`
**在实机里也是失败的**：`Game_Actors` 只定义了 `[]`、没有 `[]=`（`017_Game_Actors.rb`），
`calc_server2` 用 `begin/rescue` 吞掉了这个 `NoMethodError`。所以同一个 actor 对象会被逐条请求原地复用。
为了验证「无随机」而不是「复用脏状态」，每轮重置成快照初始值更干净。

### 3.1 `--save`：从存档读（自包含输入）

存档比快照稳：`dsh_world.bin` 每次都被脚本 183 覆盖，存档是用户自己存的、不会被后台改写。
结构（对齐 `mota/_tools/battle_test.rb:24-72`）：

```
gzip 解压
 └─ 外层 5 段 Marshal：Bitmap / Array / Integer / Array / 14 个 zlib 字符串
      └─ 末段逐个 Zlib::Inflate + Marshal.load →
         [0] $game_system      [1] $game_variables   [2] $game_self_switches
         [3] $game_switches    [4] $game_troop       [5] saved_map(Game_Map)
         [6] $game_player      [7] $game_screen      [8] $game_actors
         [9] $game_party       [10] $floorenemies    [11] $fledam
         [12] $movedevents     [13] $new_map
$game_temp = Game_Temp.new
Monster.Load
复刻 EnemyReady.refresh 的全局初始化（battle_test.rb:73-109 那张表）
$game_map = Game_Map.new; $game_map.setup(saved_map.map_id)
```

两点和 `--world` 不同，写在这里免得踩：

- **初始化用的是「复刻表」而不是真正调 `EnemyReady.refresh`**。`battle_test.rb` 就是这么过的，
  验收值 `damage=-120` 也是这么来的；换成真 refresh 会把 `$floorenemies`/`$supskill` 也重新算一遍，
  数值可能变。要严格对齐 `battle_test.rb` 就用复刻表。
- `$dsh_syn` 为空（存档模式没有 calc 的 v163/v292 还原）。

存档里的 `Game_Map` 会带 `Light_Surface` / `Light_DSource`（灯光脚本被跳过），
加载时用 `Marshal` stub 兜住，不影响战斗计算。

### 3.2 `--attrs`：静态属性（`battlesw=false`）

内部就是：

```ruby
pr = Enemy_property.new(eid, evid, [], false)   # 只跑 battle_init，不进回合循环
```

输出每个 eid 一行 JSON，字段逐个对应 `Enemy_property` 的实例变量（取数组下标 0）：

| JSON 键 | 实例变量 | 说明 |
|---|---|---|
| `ea` / `ed` | `@ea[0]` / `@ed[0]` | 怪物攻击 / 防御（和 `--extra` 里的一致） |
| `emaxhp` / `ehp` | `@emaxhp[0]` / `@ehp[0]` | 最大 HP / 当前 HP（battle_init 后） |
| `emiss` / `edex` | `@emiss[0]` / `@edex[0]` | 命中 / 敏捷 |
| `eshield` / `enomagic` | `@eshield[0]` / `@enomagic[0]` | 物理减伤 / 魔法减伤 |
| `ecombo` / `espcomp` | `@ecombo[0]` / `@espcomp[0]` | 连击 / 施法补偿 |
| `kind` / `bkb` | `@kind[0]` / `@ebkb[0]` | 怪物类型 / 霸体 |
| `turncount` | `@turncount` | 静态模式下是 0（回合循环没跑） |
| `elist` / `evlist` | `@elist` / `@evlist` | 参战怪 / 事件 id 数组，原样输出 |

拿不到的字段给 `null`，不会因为一只怪崩整批（异常时多一个 `error` 字段）。
`@edex` 在整个脚本里**只读不写**（只有 `got_dex` 读它），所以这一项永远是 `null`，不是 bug。

### 3.3 `--trace ATTR`：追踪实例变量的每一次变化

用 `TracePoint` 在 `Enemy_property#battle_init` 执行期间盯着指定实例变量，变了就记一行：

```
script_113_★战斗属性初始化:184  @ea = [6200]   (前一值 [])
```

- 只跟 `Enemy_property` 的实例，且只跟 `battle_init` 期间（`--trace` 内部用
  `Enemy_property.new(eid, evid, [], false)` 构造，根本不进回合循环，所以也快）。
- `--trace` 可以重复给多次（同时追多个属性），每个属性一段。
- 输出走 stdout 或 `--out`。

**行号口径**（很重要，照着改 Python 时按这个查）：

1. 游戏脚本是 `eval("class Object\n#{src}\nend", ..., "script_113_★战斗属性初始化")`，
   源码前面多了一行 `class Object`，所以 `TracePoint#lineno` 要 **−1** 才是原脚本行号。
2. `:line` 事件是在**执行这一行之前**触发的，所以「这一行造成的改动」要到下一行的事件里才看得见。
   本工具把改动记到 `@last`（上一条执行过的行）上，这样 184 行写的 `@ea[i]=...` 就记成 184，不会飘到 185。
3. 脚本名就是 eval 用的 `script_<序号>_<名字>`。序号对应 `Data/Scripts.rxdata` 里的下标，
   例如 `script_113_*` = 第 114 个脚本（从 0 数），文件名 `113_96098059_★战斗属性初始化.rb`。

输出示例（`--eid 225 --evid 57`，追 `@ea`）：

```
# ===== trace @ea  eid=225 evid=57  (battle_init only) =====
# initial @ea = nil   (battle_init 入口 script_113_★战斗属性初始化:5)
script_113_★战斗属性初始化:146  @ea = []   (前一值 nil)
script_113_★战斗属性初始化:184  @ea = [6200]   (前一值 [])
# final @ea = [6200]   (共 2 次变化)
```

`#` 开头的是注释，其余每行都是「路径:行号  属性 = 新值  (前一值 旧值)」。

### 3.4 `--actor-attrs`：当前角色的派生属性

```bash
ruby battle_ref.rb --world "$WORLD" --actor-attrs
ruby battle_ref.rb --save  "$SAVE"  --actor-attrs
ruby battle_ref.rb --world "$WORLD" --equips 150,147,140,145,22,21 --actor-attrs   # 先换装备再读
```

输出一行 JSON，字段都是 `Game_Actor` 的**方法**（不是实例变量），逐项 rescue，拿不到的给 `null`：

| 字段 | 来源 | 字段 | 来源 |
|---|---|---|---|
| `name/level/hp/sp` | `attr_reader` | `armorbreak` | `014:1072` |
| `maxhp/maxsp` | `014:1286` / `014:1363` | `atkspeed` | `014:1736` |
| `str/dex` | `014:1408` / `014:1476` | `hprecover/sprecover` | `014:459` / `014:618` |
| `agi/int` | `010:100` / `010:111` | `vampire/magicvp` | `014:966` / `014:1022` |
| `shield` | `014:1834` | `hitrate/miss` | `014:1154` / `014:725` |
| `defence/magicdef` | `014:1926` / `014:1985` | `skilldam` | `014:793` |
| `eva/hit` | `010:212` / `010:172` | `sprecover2/magicpower` | `014:687` / `014:1215` |

另外附带 `equip_id` / `skills` / `states` / `states_turn` / `actor_id` / `class_id`。
注意 `states_turn` 没有 accessor（`010:16` 只有 `attr_reader :states`），这里退回读 `@states_turn`；
它的真实类型是 **Hash**（`{}`，state_id => 剩余回合），不是数组。

`--equips` 给了就先 `equip_apply` 再读（不还原，算完就退出），所以能对比「换装前/换装后」。

---

## 四、验收：9 条 gold vs 实测（`--world` = 现在这份 `dsh_world.bin`）

请求（与需求给的一致）：

```
225|150,147,140,145,22,21|6|57
222|150,147,140,145,22,21|6|38
226|150,147,140,145,22,21|6|59
223|150,147,140,145,22,21|6|11
229|150,147,140,145,22,21|6|31
228|150,147,140,145,22,21|6|73
230|150,147,140,145,22,21|6|42
224|150,147,140,145,22,21|6|23
227|150,147,140,145,22,21|6|24
```

实测命令：

```bash
"$RUBY" mota/core/tests/battle_ref.rb --world "$WORLD" --req req.txt --out out.json --extra
```

| eid | evid | gold damage | 实测 damage | gold spcost | 实测 spcost | 结果 |
|---|---|---|---|---|---|---|
| 225 | 57 | 20136 | 1525304 | -5 | -24 | ✗ |
| 222 | 38 | -486 | 1430283 | 0 | -24 | ✗ |
| 226 | 59 | 283900 | 875309 | -20 | -24 | ✗ |
| 223 | 11 | 10833 | 9999999999999 | -5 | 0 | ✗ |
| 229 | 31 | 375179 | -5600 | -33 | -24 | ✗ |
| 228 | 73 | -486 | 2096405 | 0 | -24 | ✗ |
| 230 | 42 | 14983 | 369851 | -7 | -11 | ✗ |
| 224 | 23 | 71349 | 5593490 | -8 | -24 | ✗ |
| 227 | 24 | 193573 | 113535 | -10 | 0 | ✗ |

**0 / 9。** 差距不是舍入或个别项，而是量级：实测的战斗回合数（`turncount`）是
41 / 119 / 259 / 316 / 650 / 745 / 881 / 1510，而 gold 那版显然几回合就结束了
（同样的怪、同样的装备，累计伤害差几十倍 —— 累计伤害 ≈ 每回合伤害 × 回合数）。

### 结论：这份 `dsh_world.bin` 复现不了这 9 条 gold —— 它不是产生 gold 的那份状态

证据链在下一节。简单说：**快照比 gold 晚了一个小时**，中间玩家换了地图/存档；
gold 那次的签名是 **`map=179 / L16 / 连招 242 / H38`**，当前快照是 **`map=148 / L14 / 连招全 0 / H32`**。
把脚本换成一模一样的计算副本 Data、把地图换成 179、把等级/连招补上，都只能改变百分之几十，
补不出这几十倍的差距 —— 缺的是快照里根本没有的那部分瞬时状态（见第五节 7）。

### 4.1 `--save` 验收：AutoSave3-Easy（这条过了 ✅）

先确认基线（`battle_test.rb`，需求里给的期望）：

```
$ ruby mota/_tools/battle_test.rb "Save/AutoSave3-Easy.rxdata"
scripts: 183/185 ok
map 169 events=57
eid=203 evid=38 damage=-120
```

再用 `--save` 跑同一条（装备用存档里角色当前的 `150,147,140,145,8,8`）：

```
$ ruby battle_ref.rb --save ".../Save/AutoSave3-Easy.rxdata" \
    --eid 203 --evid 38 --equips 150,147,140,145,8,8 --extra
{"eid":203,"evid":38,"equips":[150,147,140,145,8,8],"damage":-120,"spcost":0,
 "nowin":0,"havedamage":false,"hprate":100,"turncount":2,"ea":4100,"ed":2700}
```

`damage=-120` 与基线**完全一致** ✅。`--save ... --repeat 2` 也打印「2 遍结果完全一致」。

### 4.2 `--attrs` 验收（这条过了 ✅）

```
$ ruby battle_ref.rb --world "$WORLD" --eid 225 --evid 57 --equips 150,147,140,145,22,21 --attrs
{"eid":225,"evid":57,"ea":6200,"ed":4800,"emaxhp":38000,"ehp":38000.0,"emiss":1,
 "edex":null,"eshield":0.6024096385542169,"enomagic":0.65,"ecombo":1.224744871391589,
 "espcomp":0,"turncount":0,"elist":[225],"evlist":[57],"kind":4,"bkb":0}

$ ruby battle_ref.rb --world "$WORLD" --eid 226 --evid 59 --equips 150,147,140,145,22,21 --attrs
{"eid":226,"evid":59,"ea":6600,"ed":5500,"emaxhp":21000,"ehp":21000.0,"emiss":1,
 "edex":null,"eshield":0.5263157894736843,"enomagic":1.0,"ecombo":2.121320343559643,
 "espcomp":0,"turncount":0,"elist":[226],"evlist":[59],"kind":2,"bkb":0}
```

`ea/ed` = **6200/4800** 和 **6600/5500**，与 `--extra` 里完全一致 ✅。
`--attrs` 也支持 `--save`（例：AutoSave3 的 203/204 都能出静态属性）和 `--req` 批量，都是每个 eid 一行。

### 4.3 `--trace` 验收（5 条全过 ✅）

对 `--world dsh_world.bin --eid 225 --evid 57 --equips 150,147,140,145,22,21`：

```
$ ruby battle_ref.rb ... --trace @ea
# ===== trace @ea  eid=225 evid=57  (battle_init only) =====
# initial @ea = nil   (battle_init 入口 script_113_★战斗属性初始化:5)
script_113_★战斗属性初始化:146  @ea = []   (前一值 nil)
script_113_★战斗属性初始化:184  @ea = [6200]   (前一值 [])
# final @ea = [6200]   (共 2 次变化)

$ ruby battle_ref.rb ... --trace @emaxhp
# ===== trace @emaxhp  eid=225 evid=57  (battle_init only) =====
# initial @emaxhp = nil   (battle_init 入口 script_113_★战斗属性初始化:5)
script_113_★战斗属性初始化:151  @emaxhp = []   (前一值 nil)
script_113_★战斗属性初始化:239  @emaxhp = [38000]   (前一值 [])
# final @emaxhp = [38000]   (共 2 次变化)

$ ruby battle_ref.rb ... --trace @ed
# ===== trace @ed  eid=225 evid=57  (battle_init only) =====
# initial @ed = nil   (battle_init 入口 script_113_★战斗属性初始化:5)
script_113_★战斗属性初始化:149  @ed = []   (前一值 nil)
script_113_★战斗属性初始化:187  @ed = [4800]   (前一值 [])
# final @ed = [4800]   (共 2 次变化)
```

对 `--save AutoSave3-Easy.rxdata --eid 203 --evid 38 --equips 150,147,140,145,8,8`：

```
$ ruby battle_ref.rb ... --trace @ea
script_113_★战斗属性初始化:146  @ea = []   (前一值 nil)
script_113_★战斗属性初始化:184  @ea = [4100]   (前一值 [])
# final @ea = [4100]   (共 2 次变化)

$ ruby battle_ref.rb ... --trace @ed
script_113_★战斗属性初始化:149  @ed = []   (前一值 nil)
script_113_★战斗属性初始化:187  @ed = [2700]   (前一值 [])
# final @ed = [2700]   (共 2 次变化)
```

行号已逐条回读 `113_96098059_★战斗属性初始化.rb` 核对：

```
146:     @ea=[]
149:     @ed=[]
151:     @emaxhp=[]
184:       @ea[i]=$data_enemies[@elist[i]].atk#怪攻
187:       @ed[i]=$data_enemies[@elist[i]].pdef#怪防
239:       @emaxhp[i]=@ehp[i]#怪生命
```

五份完整轨迹同时存到了 `.tmp/trace_ea_225.txt`、`.tmp/trace_emaxhp_225.txt`、
`.tmp/trace_ed_225.txt`、`.tmp/trace_ea_203.txt`、`.tmp/trace_ed_203.txt`（都只有 5 行，没有截断）。

### 4.4 `--actor-attrs` 与 `armorbreak` 的真实值

**`--world`（map 148 / L14 / 当前装备）**

```json
{"name":"提拉米苏","level":14,"hp":36425,"sp":26,"maxhp":56000,"maxsp":240,
 "str":2938,"dex":1862,"agi":999,"int":0,"armorbreak":5,"atkspeed":195,
 "hprecover":63.599999999999994,"sprecover":0.1,"vampire":0,"magicvp":0,"shield":25.0,
 "hitrate":1,"miss":0.22599999999999998,"defence":0,"magicdef":[0,1.0],"skilldam":1,
 "eva":0,"hit":100,"sprecover2":0,"magicpower":0,
 "equip_id":[42,147,140,139,22,21],"skills":[229,226,227],"states":[],
 "states_turn":{},"actor_id":1,"class_id":1}
```

**同一个角色换成请求装备 `150,147,140,145,22,21`**

```json
{"name":"提拉米苏","level":14,"hp":36425,"sp":26,"maxhp":56000,"maxsp":240,
 "str":2518,"dex":1862,"agi":999,"int":0,"armorbreak":7,"atkspeed":270,
 "hprecover":63.599999999999994,"sprecover":0.1,"vampire":0,"magicvp":0,"shield":20.0,
 "hitrate":1,"miss":0.34209999999999996,"defence":0,"magicdef":[300.0,0.75],"skilldam":1,
 "eva":0,"hit":100,"sprecover2":0,"magicpower":0,
 "equip_id":[150,147,140,145,22,21],"skills":[229,226,227],"states":[],
 "states_turn":{},"actor_id":1,"class_id":1}
```

**`--save AutoSave3-Easy`（map 169 / L16）**

```json
{"name":"提拉米苏","level":16,"hp":22834,"sp":5,"maxhp":110000,"maxsp":330,
 "str":5409,"dex":4206,"agi":999,"int":0,"armorbreak":12,"atkspeed":470,
 "hprecover":60.0,"sprecover":0.16500000000000004,"vampire":0,"magicvp":0,"shield":27.0,
 "hitrate":1,"miss":0.15000000000000002,"defence":0,"magicdef":[300.0,0.7424999999999999],
 "skilldam":1,"eva":0,"hit":100,"sprecover2":0,"magicpower":0,
 "equip_id":[150,147,140,145,8,8],"skills":[242,226,227],"states":[],
 "states_turn":{},"actor_id":1,"class_id":1}
```

#### `armorbreak` 到底是不是 7？

**两个都对，取决于看哪个上下文：**

- 快照里角色**身上那套装备**是 `[42,147,140,139,22,21]`，武器 42 = `勇气勋章:BA5` → **`armorbreak = 5`**。
- 战斗里算怪之前会 `equip_apply` 换成请求装备，武器 150 = `妖精长枪:C75:BA7` → **`armorbreak = 7`**。
  Python 侧算 `eshield` 用的是战斗上下文，所以 **7 是对的**。

公式（`014:1072-1152`，逐项核对过）：

```ruby
def armorbreak
  n = 0
  n += power1/10                         # 本角色 power1 = 0 → 0
  n *= 0.5 if level>=21 && !$sw[259] && !$sw[168]   # L14，不触发
  for i in @equip_id                     # 只认装备名里的 "BA<n>" 段
    for j in $data_weapons[i].name.split(':')
      n += j[2, j.size-2].to_i if j[0,2] == "BA"
    end
  end
  # 后面还有 164/170/180/229/124/125/137/115/紫罗兰/夜魔祭品/星界 等修正，本角色都不命中
end
```

实测拆解（`.tmp/m2ref/probe_armorbreak.rb`）：

```
当前装备 42   勇气勋章:BA5:D5            BA tokens=["BA5"]   → armorbreak=5
请求装备 150  妖精长枪:C75:BA7           BA tokens=["BA7"]   → armorbreak=7
其余 147/140/139/145/22/21               BA tokens=[]        → +0
power1 = 0 → power1/10 = 0
```

`eshield` 那一步也对上了（`113:236-237`）：

```ruby
@oldeshield[i] -= @actor.armorbreak
@eshield[i] = @actor.rshield(@oldeshield[i])
```

所以你反推的 `oldeshield = eva - armorbreak`（armorbreak=7）是对的，`eshield=0.6024` 也是用 7 算出来的。
只有一点要留意：`--actor-attrs` 不带 `--equips` 时读的是「角色现在身上这套」，那是 5；
要在战斗上下文里核对请带上 `--equips 150,147,140,145,22,21`。

### 4.5 `--attrs` eid 227（第三只对照）

```json
{"eid":227,"evid":24,"ea":7200,"ed":5200,"emaxhp":32000,"ehp":32000.0,"emiss":1,
 "edex":null,"eshield":0.704225352112676,"enomagic":1.0,"ecombo":1.9493588689617927,
 "espcomp":0,"turncount":0,"elist":[227],"evlist":[24],"kind":2,"bkb":0}
```

---

## 五、排查过程与证据

### 1) 部署的计算副本脚本 = `calc_server2.rb.txt`（逐字节相同）

`helper/calc/Data/Scripts.rxdata` 里 id `99990002`（名字 `CALC`）解压出来 25,617 字节，
与 `mota/_archive/calc_server2.rb.txt`（25,617 字节）**完全一致**。
所以「按 archive 的行为来」没有歧义，不存在「线上版本和文档版本不一样」这个坑。

另外把 `helper/calc/Data/*.rxdata` 换给 shim 跑，结果一模一样（222 都是 1430283），
**排除了「主游戏 Data 和计算副本 Data 不同」这条**。

### 2) gold 的 evid 是 map 179 的事件 id，不是快照里的 map 148

请求里的 evid 是 `57, 38, 59, 11, 31, 73, 42, 23, 24`。
用 `--map 179` 载入 `Map179.rxdata`，事件名逐个对上：

```
ev 57 = 怪物225   ev 38 = 怪物222   ev 59 = 怪物226   ev 11 = 怪物223
ev 31 = 怪物229   ev 73 = 怪物228   ev 42 = 怪物230   ev 23 = 怪物224   ev 24 = 怪物227
```

而当前快照 `:map_id = 148`，`$game_map.events` 只有 **5** 个事件（`:events` 里也只有 1–5），
这 9 个 evid 在 map 148 上**根本不存在**（`$game_map.events[57]` 是 nil，只能靠 `NilClass` 补丁兜底）。

只把地图换成 179（`--map 179`）实测：

| eid | gold | 实测(map 179) |
|---|---|---|
| 225 | 20136 | 1528774 |
| 222 | -486 | 1432213 |
| 226 | 283900 | 875311 |
| 223 | 10833 | 9999999999999 |
| 229 | 375179 | -5600 |
| 228 | -486 | 2114391 |
| 230 | 14983 | 373012 |
| 224 | 71349 | 5636736 |
| 227 | 193573 | 113539 |

换地图只改了百分之几，**不是 70 倍差距的原因**，但证实了 gold 用的是另一张图。

### 3) 快照本身就是「gold 之后」的状态

`dsh_world.bin` 由主游戏脚本 `183 (DSH State Export)` 写出（`script_183:1795` `data[:map_id] = $game_map.map_id`）。
现在这份文件的实测内容：

```
map_id = 148
$game_actors[1]: level=14  hp=36425  maxhp=56000  sp=26  maxsp=240
                 @skills=[229, 226, 227]   @equip_id=[42,147,140,139,22,21]
$game_variables: v163=0(亡灵协同)  v292=0  v183=[0]*12  v226=0  v284=227  v130=195
$switches: 64 个 true
$supskill = []
```

而同一台机器上 `helper/io/last_full.json`（22:53:50）记的是：

```
map=179  level=16  skills=[242, 226, 227]  equips=[150,147,140,145,22,21]
vs=130:370,163:1,...,284:227,...
ev=222:8,223:11,224:23,225:57,226:59,227:24,228:73,229:31,230:42
near=222,224  hunt=6dde9c1bf3f58181  hp=38
```

`ev=` 那一串和请求里的 evid 一一对应；`level=16`、`skills` 里的 **242**、`v163=1`、`v130=370`
都跟当前快照不一样。这就是「gold 用的是 22:53 那份状态」的直接证据。

### 4) 计算副本自己的缓存里留着 gold 的签名（最硬的证据）

`helper/io/calc_cache.txt` 的 key 是 `V4|<map>|L<等级>|C<章节>|H<hp比例>|<eid>|<evid>|<equips>|<tag>|...`。
搜索 gold 的这套装备，能直接搜到 gold 的数值：

```
V4|179|L16|C1|H38|225|66|150,147,140,145,22,21|k0_242|P-|G-|H|R0|20136
V4|179|L16|C1|H32|226|29|150,147,140,145,22,21|k0_242|P-|G-|H|R0|283900
V4|179|L16|C1|H42|227|24|150,147,140,145,22,21|k0_242|P-|G-|H|R0|187999
```

- `225 → 20136`、`226 → 283900` 与 gold **一模一样**；
- 签名是 `map=179 / L16 / 连招 k0_242`；
- 而 `calc_cache.txt` 里 **`V4|148|...` 一条都没有**，说明计算副本从没在 map 148 上算过任何东西。

`helper/io/dsh_mobcur.txt`（22:54:30，游戏内算的）也对上了 9 条里的 7 条：

```
225|0|0|20136   226|0|0|283900   227|0|0|193573   223|0|0|10833
229|0|0|375179  224|0|0|71349    230|0|0|14983
（另两条 222/228 是 85408 / 59976，gold 里是 -486 / -486，见「没解释完的点」）
```

### 5) 为什么计算副本会一直用旧世界：`load_world` 的 reload 有一个 bug

`calc_server2.rb.txt` 主循环 890–895：

```ruby
if File.exist?(WORLD) && File.mtime(WORLD).to_f != last_world
  last_world = File.mtime(WORLD).to_f     # ← 先更新了
  load_world                              # ← CRC 校验失败会 return false，世界没换
  ...
end
```

`load_world` 在 `dsh_world.bin.crc` 对不上时会直接 `return false`（160–179 行）。
但主循环**已经把 `last_world` 改成新 mtime 了**，于是这一版世界永远不会再被重试加载 ——
计算副本就带着上一版世界一直跑下去。`calc_log.txt` 里确实留着这行：

```
WORLD CRC MISMATCH (skip this reload)
```

这解释了「23:52 写了新快照，但 23:52:46 的计算结果仍然是旧世界的 map 179 / L16」。
也解释了 `calc_resp.txt` 在 10:40 被重算后数值和 gold 完全不同（那次是拿 map 148 的新世界跑的）。

### 6) 排除了哪些可能

| 猜测 | 结论 |
|---|---|
| 脚本 eval 少 / 顺序不对 | 不只是脚本：换成计算副本自己的 `Scripts.rxdata` + `Data/`，结果一字不差 |
| `EnemyReady.refresh` 没跑 | 现在会跑完（`--verbose` 打 `EnemyReady.refresh OK`）。缺 `Game_Map#effect_surface`（在跳过的灯光脚本里）会让 refresh 半路抛 `NoMethodError`，已补 |
| 地图不对 | 是「gold 用 map 179、快照是 map 148」，但换图只差个位数百分比，不是量级原因 |
| `$game_variables[163]`（亡灵协同） | `--var 163=1` 对这三条没影响；`--var 130=370`（22:53 的值）也一样 |
| 等级 / 连招 | 手动把 `@level=16`、`@skills=[242,226,227]`、`$game_variables[183]=[242,0,...]` 拼了一遍：225 仍是 1528774（缓存里同签名是 20136），只差个位数，**不是主因** |
| `$supskill` 没生成 | refresh 跑完后 `$supskill=[[33,"35-2-17"],[33,"35-2-17"]]`，仍然差几十倍 |
| 装备替换没生效 | `--extra` 里 `mequip=[150,147,140,145,22,21]`，生效了 |
| 有随机数 | `--repeat 3` 三遍 5 个输出值完全一致；战斗脚本里没有 `rand` |
| 引擎系统性算错 | 用缓存里 **L14 时代**的三条历史记录反测（`--map` + 同装备 + 同 hp 比例）：`184\|33@159` 缓存 12950 / 实测 28703（2.2 倍）；`184\|38@156` 缓存 71500 / 实测 52271（0.73 倍）；`195\|32@157` 缓存 10800 / 实测 nowin=1。**量级对得上**（那两个倍数更像装备/技能代差），说明引擎不是整体性放大几十倍 |

### 7) 没解释完的点（如实写）

- 我**没能**把 gold 那版状态完整重建出来。手动拼 `map=179 + level=16 + 连招 k0_242 + hp≈H38`
  之后，225 还是 1528774（缓存里同签名是 20136）。也就是说除了签名里能看到的 `map/等级/连招/hp比例`，
  gold 那次还有**签名里看不到**的东西不一样（最可能是 `$supskill` 的实际内容、`$game_variables[181]`、
  场上几只怪的 `hunt`、以及群体光环状态）。缓存签名只覆盖 `map/等级/章节/hp比例/eid/evid/装备/tag`，
  这几项之外的差异它自己也区分不了。
- 所以「拿到 gold 那版快照就一定能 9/9」只是**推断**（缓存里 225=20136、226=283900 直接对上），**没有实测**。
  这一点必须写清楚，不能算已复现。
- gold 里 `222` 和 `228` 都是 `-486`，而 `dsh_mobcur.txt` 里是 `85408` / `59976`。
  `-486` 看起来像「这只怪当时已经不在这张图上 / 被清掉」之后的兜底值，但我没有确证。
- 如果谁手上还有 22:53 前后的 `dsh_world.bin`（`map_id=179`、`level=16`），
  直接 `--world` 指过去重跑这 9 条，就能把这件事一次钉死。

### 8) 给下游的两个建议

1. **拿一份「当前状态」的新快照**：现在的 `dsh_world.bin` 是 map 148 / L14，
   而 gold 是 map 179 / L16。要做回归基准，得先确认快照和 gold 是同一时刻的。
   （脚本 `183` 每次都在 `helper/io/dsh_world.bin` 覆盖，旧版没备份。）
2. **修 `calc_server2` 的 reload bug**：`last_world = File.mtime(WORLD)` 要在 `load_world` 成功后再赋值，
   否则一次 CRC 不匹配就会让计算副本永久停在旧世界（这就是这次 gold 和快照对不上的直接原因）。

---

## 六、已知限制

1. **跳过了 8 个图形/灯光脚本**（`灯光`、`VA?光`、`动画和特殊攻击`、`弹出文字`、`Main`、
   `▲Window_SaveBitmap`、`左侧状态面板`、`存档图片错位修复`），另有 2 个脚本 eval 失败
   （`142 伤害显示`、`160 自动拾取`，跟 `battle_test.rb` 一样，183/185 ok）。
2. **灯光状态是假的**：`Game_Map#effect_surface` / `lantern` 由本程序补，`alpha` 固定 0（= 不黑）。
   战斗脚本里 `effect_surface.alpha > 50` 会给 +40% 基础攻/敏，如果当时地图是黑天，本工具会少算这块。
3. **快照里没有的瞬时状态一律没有**：`Game_Event#hunt`（猎手已造成的伤害）、
   `$game_variables[395]` 的累计伤害、`$game_variables[181]` 的蓄力层数、战斗 BUFF、
   `$dsh_hunt`（`calc_server2.mk_prop` 的怪组合覆盖，本工具没实现，等价于空表）。
   这些都不在 `dsh_world.bin` 里，`calc_server2` 也是靠同进程内存拿的。
4. **`$game_actors[1] = Marshal.load(pristine)` 在这套脚本里本来就失败**（`Game_Actors` 没有 `[]=`），
   同一批请求里 actor 是被原地复用的。`--repeat` 会重新加载快照来规避，单次运行内的行序仍可能影响状态。
5. **`EnemyReady.refresh` 的 debuff 断言**：`script_118:6-9` 有个 `p i; exit` 的调试断言
   （debuff 计时器走到 0 后没被移除就会 `-1`）。实机不触发，但在这套 shim 里会触发，
   本程序把 0 钳成 1 绕过（`--strict` 关掉）。这个补丁只影响「怪物技能预处理」里猎手那几只怪，不影响被算的 9 只。
6. **`Table#[]=`**：`rgss_shim.rb` 里写死 4 个参数，RGSS 实际支持 `table[x]=v` / `[x,y]=v` / `[x,y,z]=v`。
   本程序重写了这个方法（读 `$data_enemies` 的 `element_ranks` 时会用到），`--strict` 下也保留，否则 refresh 必崩。
7. **路径写死**：游戏目录来自 `mota/_tools/rgss_shim.rb` 的 `Dir.chdir`，换机器要改那个文件（本程序不改它）。
8. `hprate` 依赖 `$game_variables[395]`，快照里是 `0`（Integer）不是 Hash，
   所以现在恒等于 100；这跟 `calc_server2` 在同样输入下的行为一致。
9. `--repeat` 重载快照时，`$data_enemies` 是内存里的同一批对象，
   `EnemyReady.refresh` 对 `eid=144`（倒影）的改写会累积（名字/属性/元素抗性）。
   实测这 9 条不受影响（3 遍完全一致），但如果请求里出现 144，多轮重载需要留意。
10. **两种输入的初始化路径不一样**：`--world` 调真正的 `EnemyReady.refresh`；
    `--save` 按 `battle_test.rb` 用「复刻表」初始化（这样才和 `damage=-120` 的基线一致）。
    同一个怪用两种输入跑，数值不保证相同 —— 它们是两个不同的输入源，不要混着比。
11. `--attrs` 的 `turncount` 恒为 0（`battlesw=false`，回合循环没跑；`--attrs` 下 `--extra` 不生效）。
    要完整回合数请单独跑一次不带 `--attrs` 的 `--extra`。
    `edex` 恒为 `null`：`@edex` 在全部脚本里只被读、从未被赋值。
12. 存档里可能带被跳过脚本的类（如 `Light_Surface` / `Light_DSource`），
    用 `Marshal` 动态 stub 兜住，只保证能加载，不保证这些对象可用（战斗计算用不到）。
13. **`--trace` 只覆盖 `battle_init`**，回合循环里的变化不记（这是刻意的：它是给逐段复刻当路线图的）。
    比较用的是 `.dup`（浅拷贝），如果某个属性是「数组里再套数组」并且内层被原地改，可能漏记；
    这批怪都是数值数组，实测没漏。
    `--trace` 与 `--repeat` 一起给时 repeat 会被强制成 1，且不要拿它跑批量（每行都开 TracePoint 很慢）。
14. **`--actor-attrs` 读的是「加载完就是什么样」**：给了 `--equips` 才会换装再读。
    所以不带 `--equips` 时 `armorbreak` 是角色当前武器（42 → BA5 → 5），
    战斗上下文（150 → BA7 → 7）要带 `--equips` 才能复现。
    它也不看请求文件：给了 `--req` 也只输出一行角色属性。

---

## 七、复现命令清单

```bash
RUBY="mota/_tools/ruby/rubyinstaller-3.3.6-1-x64/bin/ruby.exe"
WORLD="C:/Users/wsc/Desktop/MagicTower/helper/io/dsh_world.bin"
SAVE="C:/Users/wsc/Desktop/MagicTower/Save/AutoSave3-Easy.rxdata"

# 1) 9 条 gold 请求（当前快照）
"$RUBY" mota/core/tests/battle_ref.rb --world "$WORLD" --req .tmp/m2ref/req_gold.txt --out .tmp/m2ref/out_default.json --extra

# 2) 换到 gold 用的地图再看
"$RUBY" mota/core/tests/battle_ref.rb --world "$WORLD" --req .tmp/m2ref/req_gold.txt --map 179 --out .tmp/m2ref/out_map179.json --extra

# 3) 稳定性
"$RUBY" mota/core/tests/battle_ref.rb --world "$WORLD" --req .tmp/m2ref/req_gold.txt --repeat 3 --out .tmp/m2ref/out_r3.json

# 4) 单条
"$RUBY" mota/core/tests/battle_ref.rb --eid 224 --evid 23 --equips 150,147,140,145,22,21 --extra

# 5) 存档模式（验收：damage 应为 -120）
"$RUBY" mota/core/tests/battle_ref.rb --save "$SAVE" --eid 203 --evid 38 --equips 150,147,140,145,8,8 --extra

# 6) 静态属性（验收：ea/ed 应为 6200/4800 和 6600/5500）
"$RUBY" mota/core/tests/battle_ref.rb --world "$WORLD" --eid 225 --evid 57 --equips 150,147,140,145,22,21 --attrs
"$RUBY" mota/core/tests/battle_ref.rb --world "$WORLD" --eid 226 --evid 59 --equips 150,147,140,145,22,21 --attrs

# 7) 属性变化轨迹（可重复给 --trace）
"$RUBY" mota/core/tests/battle_ref.rb --world "$WORLD" --eid 225 --evid 57 --equips 150,147,140,145,22,21 --trace @ea
"$RUBY" mota/core/tests/battle_ref.rb --save "$SAVE" --eid 203 --evid 38 --equips 150,147,140,145,8,8 --trace @ed
"$RUBY" mota/core/tests/battle_ref.rb --world "$WORLD" --eid 225 --evid 57 --equips 150,147,140,145,22,21 \
    --trace @ea --trace @ed --trace @emaxhp --out .tmp/trace_all.txt
```
