# 永不复苏 2.0 战斗助手 · 部署与维护手册

> 更新：2026-11-21（2026-12-25 加注：Ruby CALC / 第二个 Game.exe 那条路已删，
> 计算服务是纯 Python 的 `mota.core.calc_service`；下文涉及「计算副本」的内容为历史记录。）
> 用途：记录当前可用架构、部署步骤、验证方法与排障流程。

---

## 一、整体架构

```
┌──────────── 游戏进程（MagicTower） ────────────┐
│ 注入脚本 DSH State Export（Data/Scripts.rxdata 内）    │
│   · 每 20 帧写 dsh_state.json（玩家/怪物/自开关/资源） │
│   · 血量/装备/技能变化时写 dsh_world.bin（Marshal）    │
│   · 每 15 帧把 dsh_next.txt 画到游戏内面板            │
│ 游戏内不做任何战斗模拟                                 │
└────────────────────────────────────────────────────────┘
              │ dsh_state.json / dsh_world.bin
              ▼
┌──────────── panel/（Python，外部） ────────────────────┐
│ live.py        读状态 → 生成面板文字 dsh_next.txt      │
│ gear_calc.py   枚举装备/技能 → 调计算实例 → dsh_gear   │
│ gear_watch.py  监听状态变化，防抖后触发重算            │
│ calc_server.py 管理常驻计算实例（启动/健康/看门狗）    │
│ deploy.py      游戏版本更新后一键重新部署              │
└────────────────────────────────────────────────────────┘
              │ calc_req.txt / calc_resp.txt（ASCII 路径）
              ▼
┌──────── never-revive-calc（第二个游戏实例） ───────────┐
│ 与游戏同一套 Game.exe / DLL / Data / 脚本             │
│ 追加 CALC 脚本：常驻循环，读快照 → 批量算 → 写结果     │
│ 缓存 calc_cache.txt｜黑名单 dsh_blacklist.txt         │
└────────────────────────────────────────────────────────┘
```

**核心思路**：数值准确来自「跑游戏自己的战斗代码」；流畅来自「游戏内零模拟 + 外部批量计算 + 缓存」。

---

## 文档索引

| 文件 | 内容 |
|---|---|
| `GUIDE.md` | 玩家版使用说明 |
| `README.md` | 维护手册（架构/协议/部署/排障） |
| `TODO.md` | 当前待办、已知边界、实验结论 |
| `CHANGELOG.md` | 变更记录（顶部为当日摘要） |
| `CALC.md` | 计算器脚本结构与协议细节 |
| `RESEARCH.md` | 技术优化调研（IPC/叠加层/缓存等，带来源） |
| `FORMULA_FEASIBILITY.md` | 战斗公式移植可行性分析 |
| `PROTOTYPE_RUBY.md` | 纯 Ruby 原型实验记录 |
| `OPTIMIZE.md` | 历史性能方案（部分过时） |

---

## 二、目录与文件

### 2.1 `mota/panel/`

| 文件 | 作用 |
|---|---|
| `live.py` | 面板文字：本图怪物、伤害、判定、最优、技能槽位、资源、跨图估算 |
| `gear_calc.py` | 装备/技能枚举与合并，写 `dsh_gear.txt`、`out/gear_history.json` |
| `gear_watch.py` | 监听状态变化（含血量比例分档），防抖 0.5 秒后触发 |
| `calc_server.py` | 常驻计算实例管理：启动、隐藏窗口、心跳看门狗、重启 |
| `deploy.py` | 新版本一键部署（注入 + 重建实例 + 安装 CALC） |
| `gen_skill_types.py` | 由 `out/database.json` 生成 `out/skill_types.json` |
| `macro.py` / `plan.py` / `rules.py` | 地图读取、通行判定、公式兜底 |
| `out/` | 数据文件（见 2.2） |

### 2.2 `out/` 数据文件

| 文件 | 来源 | 说明 |
|---|---|---|
| `database.json` | `_archive/extract.py` | 怪物/装备/技能原始数据 |
| `maps/*.json` | `extract.py` | 地图图块与事件 |
| `tilesets.json` | `extract.py` | 图块通行表来源 |
| `gates.json` | `_archive/gates.py` | 传送门（跨图 BFS） |
| `priorities.json` | `_archive/priorities.py` | 图层优先级 |
| `passages.json` | `_archive/gen_passages.py` | 图块通行表（从 Tilesets.rxdata 生成） |
| `enemy_skills.json` / `skill_effects.json` | `_archive/skill_table.py` | 怪物技能表与效果 |
| `skill_types.json` | `gen_skill_types.py` | 技能类型（光环/主动/支援/被动） |
| `enemy_overrides.json` | `_archive/parse_overrides.py` | 怪物属性覆盖 |
| `gear_history.json` | `gear_calc.py` 运行时写 | 历史推荐，用于跨图同 id 复用 |

### 2.3 关键运行文件（游戏目录 / IO 目录）

```
游戏目录：
  dsh_state.json     状态（每 0.33 秒）
  dsh_next.txt       面板文字（live.py 写）
  dsh_gear.txt       最优结果（gear_calc 写）
  dsh_world.bin      世界快照（计算实例读）

IO 目录（必须纯英文，默认 C:\Users\wsc\Desktop\MagicTower\helper\io）：
  calc_req.txt / calc_resp.txt / calc_cache.txt
  calc_log.txt / calc_heartbeat.txt / calc_server.pid
  dsh_blacklist.txt  卡死组合黑名单
```

---

## 三、计算器协议

### 3.1 请求格式

```
第 1 行：SEQ <纳秒时间戳>
之后每行：eid|装备组合列表|槽位数|事件id|技能tag[|被动0/1][|地图id]
  装备组合列表：用 ; 分隔，每组用 , 分隔，如 1,6;0,0;3,59
  技能 tag：
    （空）  使用游戏当前技能组合
    n       清空技能组合
    s<id>   只放该技能
    k<槽>_<id>  指定第 N 槽（0 基）放该技能，其余保留
    c<12 个槽位>  直接指定整套组合，-1 表示保留当前值（自动去重）
    p<ids>  测试用：先套一套初始装备
  被动字段：0/1，切换开关 69/206；省略则沿用当前被动
  地图 id：可选；用于跨图计算，会让计算器切换到该地图上下文
```

### 3.2 响应格式

```
eid|事件id|装备组合|伤害|耗蓝|技能tag
  耗蓝为 -1 表示未取到
```

### 3.3 缓存与黑名单

```
缓存键：V4 + 地图 + 等级 + 职业 + 血量桶 + 攻防等属性 + 技能列表 + 候选装备 + 技能tag + 被动
  · 已验证：候选结果与「当前装备」无关
  · 换装后大量命中
  · V4 升级时旧键自动失效（实验版脏值不再复用）

黑名单：卡死的组合记录后跳过
  · 超时首次 20 秒、重试 30 秒
  · 超时后自动重建请求（只去掉问题组合）

镜像：cache_db.py 把 calc_cache.txt 增量导入 SQLite（供代理模型查）
  · 文本缓存仍是唯一真源
```

### 3.3.5 计算实例运行方式

```
calc_server 启动第二个 Game.exe（helper/calc）
  窗口设为分层窗口 + 全透明（SetLayeredWindowAttributes alpha=0）
  加 WS_EX_TOOLWINDOW：任务栏不出现第二个图标
  进程低优先级 + 固定最后一个 CPU 核心
  （曾试过隐藏桌面/去掉 Graphics.update，都会卡死，已回退）
```

### 3.4 计算流水线（gear_calc）

```
A  枚举装备（当前技能组合）        —— 全部怪（4 格 563 组；≤1500 组时全枚举）
B  当前装备下逐槽位试技能          —— 会受伤的怪
C  用最优技能再枚举装备            —— 最近 2 只
D  装备前 5 × 技能前 5 交叉        —— 最近 2 只
E  装备前 8 × 全部槽位标签         —— 最近 2 只
F  两个槽位同时换技能（c tag）      —— 最近 2 只，有 2 个以上主动技能时生效
G  单格邻域精修（两轮）             —— 最近 2 只，4 格全枚举

最终取 A~G 中伤害最低的组合；
三阶段整体失败时回退旧单阶段逻辑，保证面板不出空白。
快速路径已关闭（避免误判「当前已最优」）。
组合数 >1500 时：按权重取前 N 件做全组合，再按分数截断 200（权重低=更好）。
```

### 3.5 跨图精确

```
cross_exact.py：
  · 从 gates.json 找相邻地图
  · 读取地图事件名「怪物NNN」得到 eid/evid
  · 带地图 id 请求计算器，按当前装备精确计算
  · 结果写 helper/io/dsh_cross.txt，面板优先使用
  · 监听每 2 分钟或换图后刷新一次
```

### 3.4 GC 与看门狗

```
请求期间 GC.disable，结束恢复（省约 15%）
心跳文件每轮更新；超过 45 秒无心跳 → 重启实例
```

---

## 四、面板文字格式

```
H|标题（蓝）        M|怪物 伤害 判定 颜色 耗蓝
S|副标题（紫）       G|最优：装备 + 伤害
B|图名（亮蓝）       R|分隔线
P|整行分隔           I|其他
```

### 技能与资源

```
最优: 回复戒指  小圆盾     284
技能: 槽1 雪葬☆Lv1 → 284
（技能行始终显示，没收益时数值与最优相同）

蓝量：只显示回蓝 (+)；耗蓝和 0 不显示

本图其他 / 跨图列表：
  伤害 ≤0 或未破防的怪只显示名字，不显示 0 / 无伤

-- 已走过的图 剩余 9 张 --
图27（本图）
  血瓶:200×4 蓝宝石:1×3
```

---

## 五、部署 / 版本更新

### 5.0 随游戏启动（托管）

```
helper_host.py：
  · 登录时由「启动」文件夹里的 RebirthHelperHost.vbs 静默拉起
  · 每 3 秒检测 MagicTower\Game.exe 是否在运行
  · 游戏启动后拉起 live.py --loop 与 gear_watch.py
  · 游戏退出 30 秒后自动停止两个子进程，并停掉计算实例
  · 自身有 lock，避免重复启动

日志：panel\helper_host.log
（不是开机自启：登录后只是待机，游戏开了才启动助手）
```

```powershell
python deploy.py "D:\新版本游戏目录"
```

它会：

1. 备份并注入 `DSH State Export` 到新游戏脚本
2. 重建 `never-revive-calc`（exe/DLL/Data/Save/Info + 素材 junction）
3. 安装 CALC 脚本

更新数据文件（若数值有变化）：

```powershell
cd _archive
python extract.py        # database.json + maps/
python priorities.py     # priorities.json
python gates.py          # gates.json
python skill_table.py    # enemy_skills.json + skill_effects.json
python parse_overrides.py
cd ..\panel
python gen_skill_types.py
```

然后重启游戏、`live.py --loop`、`gear_watch.py`。

---

## 六、验证方法

### 6.1 计算器自检

```powershell
Set-Content C:\Users\wsc\Desktop\MagicTower\helper\io\calc_req.txt "SEQ 1`n49|7,10|2|49" -Encoding ASCII
& C:\Users\wsc\Desktop\MagicTower\helper\calc\Game.exe
Get-Content C:\Users\wsc\Desktop\MagicTower\helper\io\calc_resp.txt
```

期望：一行结果，日志 `OK n=1`。

### 6.2 缓存自检

同请求再跑一次：日志 `hit=1`，无 `EVAL` 行。

### 6.3 数值一致性

```
面板「当前伤害」应等于游戏实际伤害
推荐装备换上后，伤害应等于面板「最优」值
```

### 6.4 流水线回归

```powershell
python panel\test_pipeline.py
```

校验：结果非空、每行结构正确、伤害为整数、装备不超槽位、技能 tag 合法。

### 6.5 数据文件原子写入

```
dsh_gear.txt / dsh_mobcur.txt / dsh_cross.txt
先写 .tmp 再整体替换，面板不会读到半截内容
```

---

## 七、已知限制

1. **事件光环/领域**：按事件 id 计算，已包含地图光环；但怪物之间的动态联动可能仍有偏差
2. **跨图**：同 id 套用历史推荐，其余为公式估算（标题标注「估算」）
3. **死循环组合**：首次会卡 20~50 秒（超时+重启+黑名单），之后跳过
4. **技能槽位**：只对最近 2 只「会受伤」的怪计算
5. **进阶属性**：若只改进阶不改等级，缓存可能命中旧值
6. **参战机制**：计算始终 1 对 1；猎手天赋这类「友军被打就跑来帮忙」不建模
7. **被动切换**：协议支持被动 0/1，但面板不做「换被动」推荐（用户同意跳过）

---

## 八、排障

### 一键健康检查

```powershell
python panel\health.py        # 进程/文件/实例/体积/黑名单
python panel\data_check.py    # 地图、传送门、技能类型一致性
python panel\backup.py        # 备份 panel+out+注入/计算脚本（保留 10 份）
python panel\test_pipeline.py # 流水线回归
python panel\test_calc.py     # 计算器冒烟
python panel\spot_check.py    # 数值抽查对照表
python panel\admin.py refresh         # 强制重算
python panel\admin.py clear-blacklist # 清空黑名单
python panel\admin.py clear-cache     # 清空计算缓存
python panel\admin.py lock-first on   # 锁定第一格（Ctrl+Alt+F9 亦可切换）
```

输出：后台进程是否运行、三个关键文件的更新时间、计算实例心跳/状态、IO 体积、黑名单数量。

### 日志与缓存自动轮转

```
calc_log.txt  超过 5 MB → 只保留最后 500 KB
calc_cache.txt 超过 8 MB → 只保留最后 4 万条
```

### 面板显示「计算中...」

```
1. 等 5 秒；仍不变看 gear_watch.log
2. 若日志反复出现「另一计算进行中」→ calc.lock 残留
   现在会自动检测 pid 是否存活并清理；仍卡住就手动删：
   Remove-Item C:\Users\wsc\Desktop\MagicTower\helper\io\calc.lock
3. 若出现「实例心跳停止」→ 等自动重启（约 50 秒）
```

### 面板数字不更新

```
1. 确认游戏在地图上（菜单/对话中不导出状态）
2. 看 dsh_state.json 的修改时间是否在 2 秒内
3. 看 gear_watch.log 是否在「已更新 N 条」
```

### 计算实例窗口弹出

```
正常情况下应隐藏；若出现，看门狗重启时可能短暂可见
```

---

## 九、坏档 / 异常恢复

### 还原游戏脚本

```powershell
# 关闭游戏
Copy-Item "C:\...\Data\Scripts.rxdata.bak" "C:\...\Data\Scripts.rxdata" -Force
```

### 停止所有后台

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object { $_.CommandLine -like '*live.py*' -or $_.CommandLine -like '*gear_watch*' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

### 清理计算实例

```powershell
python panel\calc_server.py stop
Remove-Item C:\Users\wsc\Desktop\MagicTower\helper\io\calc.lock -ErrorAction SilentlyContinue
```

### 存档损坏

```
游戏目录\Save\ 下有存档；AutoSave\ 是自动存档
把 Save 里的文件改名为 .bak 可让游戏强制新建
（修改前务必先整份复制备份）
```
