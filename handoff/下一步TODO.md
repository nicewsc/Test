# 下一步 TODO（2026-12-11 睡前 · core 会话输出）

> 完整历史背景见 `mota/panel/TODO.md`。
> 本文只回答「接下来做什么、从哪一行开始」。

---

## 一、今天做完的（2026-12-11，按时间顺序）

```
① 279（暗影沃瑞尔）完全修复
   switch206 双分支 + enemy_end_debuff 242 + Ruby 1.8 整除

② 263（王牌冰封夜魇）damage 修复
   mrecover2 漏了 322（回血归零）和 29（淬毒攻击取反）

③ 292（暗影赛特）完全修复
   1212556 里 set() 之后还有 3 处单独改 mdef（360/292/291）

④ 284 从 IndexError 到可算
   is_bkb 的 ebkb[len+10]=1 要手动扩展（Ruby 数组会自动扩）

⑤ 技能 85/122（爆破人形V1）实现
   my_skill 挂 mdebuff + mcleardebuff 逐回合判定 + player_end_debuff 引爆

⑥ 换被动推荐突破「RPGMaker 模板问题」
   var284 是当前选中的被动技能 id（226/227/253/328/331，254 会让 Ruby 崩）
   gear_calc.py 从「只对比两套」改成「遍历 5 个可用被动」
   live.py 提示改成「建议切到 <被动名>（受伤 N）」

⑦ Monster.special_set 实现（归亡/闪烁/绝望之塔的动态怪属性）
   按地图名前缀触发，按玩家等级生成 217/218/219/220/221/238/239
   编码陷阱：Ruby 的 mapname 是 ASCII-8BIT，name[0,6] 取 6 字节

⑧ special_set 的 actor() 修正（地图 177 从 0/17 到 17/17）
   State.actor 是方法不是属性，拿成 bound method → level/exp 全 None

⑨ 技能 251（剧毒魔爪）实现

⑩ 嗜血本能(4) 的 hprate 修正（motaSave42 差异 2→0）
   @actor.hprate 要用战斗时的 hp/maxhp，不是存档残留值

⑪ 全部 305 个存档扫完（5561 只怪）
   一致 5466 / 差异 95，存档级一致率 293/305
```

**关键数字**：
```
gold 覆盖度      172 / 174（2 skipped 是 Ruby 自身崩）
gold 跨存档      342 / 342
live 地图 225     36 / 36
全存档「能算」    5561 / 5561（raise 归零，首次）
全存档「算得对」  5466 / 5561（98.3%）
```

---

## 二、剩余 95 条差异：按「值得先做」排序

### 🔴 P1. 装备 147（恐鳌之戒:A15:D5）—— 影响面最直接

```
现象：motaSave297（地图 225）的 279
      core=21601 vs ruby=26042，差 4441
      turncount 33 和 spcost -9 都一致，只有 damage 差
原因：装备第 5 格是 147（dsh_world.bin 是 39），
      core 里**没有** mequip_has(147) 的分支

下一步：
  1. grep ruby 全部脚本里的 `147`（重点 5552905 / 65115778 / 37263335）
  2. 找到 147 的所有分支（可能有多个：普攻加成 / 法球 / 回合伤害）
  3. 在 core 对应位置实现

为什么先做这个：地图 225 是当前 live 主战场，
              279 本来以为全修好了，换装备就露出来 —— 说明 147 是活缺口
```

### 🔴 P2. `@efight` 填充逻辑（96098059:1907 之后）

```
现象：eid=128（地图 103，中空盔甲:3）  core=-405 vs ruby=1137（符号相反）
      eid=193 / eid=188（地图 156）也是符号相反
已查：enemy_skills=[36]，36 是 scope=1（突进），走了 zdskill 分支
      但 efight 还是 [[0]] —— 「先手技能」没被转成 efight
影响：所有带 scope=1 技能（突进/冲锋类）的怪伤害都不对

下一步：
  1. 看 96098059:1907 之后 @efight 怎么从 zdskill 构建
  2. 对照 core 的 1003-1250 段
  3. 重点：scope<=2 的技能要同时进 zdskill 和 efight？
```

### 🟡 P3. 地图 118 那一组（偏差数倍到 15 倍）

```
eid=139 修罗幻影:50:1-100-100（技能 6）   321 vs 5082   ← 差 15 倍
eid=140 恶魔侵蚀者:8-50-100（技能空）     4722 vs 9387
eid=138 古代食人魔:25-3-9（技能 31/42）   330 vs 2130
eid=131 隔断之瞳（技能空）                292 vs 854

偏差这么大，很可能是**同一个机制缺失**（一次修多条）。
下一步：先看 eid=139（差 15 倍最极端），查它跟 ruby 的 etd/eatimes
```

### 🟡 P4. 回血链路 mrecover / mrecover2 / _add_edamage

```
现象：eid=73（地图 65，强哥布林:1.5，技能 4）  -258 vs -253   差 5
已确认：hprate(0.5974) / eskill[4](60) / ecombo(1.3784) 全部一致
       core 的回血序列：mrecover(5.0)×多次、mrecover2(124.6)→124、add(-223.2)

下一步：给 ruby 加 mrecover / mrecover2 / @edamage 的序列 trace，
       逐条对齐（这轮已经做过类似的事，工具现成）
```

### 🟢 P5. manareply 调用次数（老问题）

```
现象：eid=123（地图 102）spcost 25 vs 40、eid=130 spcost 75 vs 65
原因：ruby 有 6 处 manareply 调用，core 只实现了 4 处
      缺 5552905:443 的 += 分支（have_skill(q,245) 且 q==0）
      和 38956398:63 的独立狂战士循环

下一步：先实现 245（心控）挡刀逻辑，再看次数是否对上
```

### ⚪ P6. 其余零散差异（12 条）

```
eid=68  玛荷托拉祭司（22/23）      1251 vs 1214   差 37
eid=74  萨满祭司（8/10/26）         618 vs 363    差 255
eid=42  夜魇战兵（13）             1485 vs 1328
eid=146 恐怖利刃（378）            9533 vs 9543   差 10
eid=195 燃烧小恶魔（17/53）         5714 vs 5991
eid=177 厄运剑宗（3/31/38）        -63/30 vs -63/80  ← spcost 差 50
eid=173 灼热战斗法师（26）          1454 vs 1517
eid=183 食人魔小队（63）            8508 vs 8140
eid=194 涅尔玟（68）               26117 vs 25901
eid=190 双生地狱蝠（4/6/17）        1947 vs 5921   ← 差 3 倍
eid=191 熔岩兽人（11）             18725 vs 18133
eid=181 地狱食人魔（空）            -139 vs -126
eid=186 精锐贝基拉玛              4061 vs 4186
eid=236 死亡人形（空）             67631 vs 67270
eid=234 背叛人形（空）             17778 vs 17527
```

---

## 三、可复用的工具（今天新写的，都在 .tmp，建议搬进 mota/core/tools）

```
.tmp/scan_saves.py   批量扫存档（core vs ruby 逐值对比）
                     用法：python .tmp/scan_saves.py <起始> <数量>
                     ⚠️ 这是今天最有用的工具，应正式收进 core/tools

.tmp/analyze_save.py 单存档差异详情
                     用法：python .tmp/analyze_save.py <存档号>

.tmp/group_diffs.py  按 (eid, 技能组合) 归类所有差异

.tmp/cmp289.py       单存档全怪对比（和 analyze_save 类似）
```

**建议**：把 `scan_saves.py` 重命名为 `mota/core/tools/scan_saves.py` 并加 argparse，
这样以后每次改完都能一条命令回归全部 305 个存档。

---

## 四、调试技巧沉淀（今天踩过的坑）

```
① 属性 vs 方法
   State.actor 是方法（def actor(self)），写成 self.actor 拿到 bound method，
   _attr 读 level/exp 全是 None。凡是 `self.xxx` 看起来返回怪对象，先 callable() 检查。

② eval 行号 +1
   battle_ref 用 eval("class Object\n#{src}\nend", ...) 加载脚本，
   Ruby 的 caller / TracePoint 报的行号 = 文件行号 + 1。
   报 script_N_名字:M 时，实际是文件 M-1 行。

③ Ruby 的字节串
   Marshal 出来的 String 是 ASCII-8BIT，`name[0,6]` 取 6 个**字节**。
   Python 的 str 是字符，要自己换算（「归亡」= 2 字符 = 6 字节）。

④ prepend 的时机
   在 apply_var_overrides 处 prepend 已经太晚（load_save 早跑完了）。
   要 hook load_save 里的调用，得在 load_save 函数开头注入。

⑤ TracePoint(:call) 抓不到 module_function
   Monster.special_set 是 module_function，TracePoint(:call) 不触发，
   要在 singleton_class 上 prepend 或者 alias_method。

⑥ 存档值 ≠ 战斗值
   @actor.hprate 这类「战斗前会被重算」的属性，不能直接读存档。
   排查方法：给 ruby 加 dump，对比两边同一时刻的值。

⑦ 系统化的 sed 式追踪
   sys.settrace + frame.f_locals 可以精确定位「某个变量在哪一行被改」。
   比 TracePoint(:line) 更准，因为能读任意局部变量。
```

---

## 五、我建议的下一步顺序

```
1. P1 装备 147（最快见效，且影响当前 live 地图）
2. P2 @efight 填充（一次修好几条「符号相反」的）
3. P3 地图 118 那一组（差 15 倍，大概率是同一个机制）
4. P4 回血链路（差 5 这种小偏差，需要细致对齐）
5. P5 manareply（要先实现 245 心控）

另外：把 scan_saves.py 收进 tools（10 分钟，之后每次改完能一条命令回归）
```

---

## 六、当前 gold / live 状态（收尾时确认过）

```
python mota/core/tests/test_cover.py
  覆盖度：total=174 ok=172 diff=0 skipped=2
  跨存档：total=342 ok=342 diff=0

python -m mota.core.tools.pair_live
  总计 36 条：一致 36 / 差异 0 / core 未实现 0

python -m mota.core.tools.coverage_scan --limit 2000 --quiet
  总计 5561 次计算：ok 5561（100.0%） / raise 0（0.0%）
```

三个命令都绿，可以放心收工。
