# CALC 计算器脚本结构

> 源码：`mota/_archive/calc_server2.rb.txt`
> 安装：`install_calc_server2.py` 写入 `helper\calc\Data\Scripts.rxdata`（脚本 id 99990002）

---

## 一、运行方式

```
Game.exe 启动 → 加载 CALC → 进入常驻循环
每轮：
  1. 读 calc_req.txt（首行 SEQ 序号）
  2. 若序号与上次相同则跳过
  3. 处理请求（批量评估）
  4. 写 calc_resp.txt、dsh_mobexact.txt
  5. 更新心跳 calc_heartbeat.txt
  6. sleep 0.05 秒
```

请求期间 `GC.disable`，结束后恢复。

---

## 二、关键常量

| 常量 | 含义 |
|---|---|
| `CALC_HOME` | IO 目录（默认 `helper/io`） |
| `REQ` / `RESP` | 请求 / 响应文件 |
| `WORLD` | 世界快照 `dsh_world.bin` |
| `CACHE` | 缓存 `calc_cache.txt` |
| `LOG` | 运行日志 `calc_log.txt` |
| `BEAT` | 心跳文件 |
| `EXACT` | 当前组合精确结果 `dsh_mobexact.txt` |

---

## 三、`process_request(cache)`

### 3.1 准备

```
1. 从快照恢复角色（@pristine_actor；首次用 Marshal 深拷贝）
2. 读取当前技能组合 $game_variables[183] → saved_combo
3. 计算缓存签名 sig
4. 逐行解析请求
```

### 3.2 缓存签名

```ruby
sig = 'V4' | 地图 | L等级 | C职业 | S攻防等属性 | K技能列表
key = sig | 事件id | 装备组合 | 技能tag | P被动
```

签名不含「当前装备」，所以同一候选组合在不同配装下都能命中缓存。
（已验证：候选结果与当前装备无关。）

### 3.3 每行请求

```
eid | 装备组合列表 | 槽位数 | 事件id | 技能tag[ | 被动0/1][ | 地图id]
```

- `装备组合列表`：`1,6;0,0;3,59`，分号分组
- `槽位数`：≤0 时按 6 处理
- `被动`：0/1，切换开关 69/206；省略表示沿用当前
- `地图id`：可选；非当前地图时调用 `$game_map.setup(id)` 切上下文

### 3.4 技能 tag

| tag | 含义 |
|---|---|
| 空 | 用游戏当前组合 `saved_combo` |
| `n` | 清空组合 |
| `s<id>` | 只放该技能 |
| `k<槽>_<id>` | 指定槽位放技能，其余保留；同技能会清掉其它槽 |
| `c<12 个值>` | 直接指定整套组合；`-1` 保留当前槽；自动去重 |
| `p<ids>` | 测试用：先套一套初始装备 |

处理完 tag 后，每个组合依次：
1. 从 `base_actor` 重置角色
2. 套用候选装备
3. 若请求带被动字段，临时切换开关 69/206
4. 跑 `Enemy_property.new(eid, evid).got_damage`
5. 还原装备/被动、写缓存

### 3.5 输出

```
响应行：eid|事件id|装备组合|伤害|耗蓝|技能tag
EXACT ：eid|nowin|sp|dmg（每条请求第一个组合，用于当前伤害/耗蓝）
```

旧解析只读到第 4 列；新字段（耗蓝/tag）追加在尾部。

---

## 四、缓存与黑名单

```
load_cache：读 CACHE，按最后一个 | 拆 key/value
save_cache：整文件重写
轮转：Python 端 cache_server 的 _cache_guard 负责
  · 坏行 >10% 或文件 >4MB → 备份 .bak 并清理
  · 计算日志 >512KB → 保留后半段
```

黑名单不在这里维护：由 Python 端记录 `dsh_blacklist.txt`，
超时后重建请求时剔除对应组合。

---

## 五、异常处理

```
单条评估异常 → calc_log('ERR ...')，该组合记 -1
请求级异常 → calc_log('REQERR ...')，心跳仍更新
地图切换失败 → 忽略，继续用当前地图
```

---

## 六、修改后如何生效

```powershell
cd mota\_archive
$env:DSH_CALC_DIR="C:\Users\wsc\Desktop\MagicTower\helper\calc"
python install_calc_server2.py
python ..\panel\calc_server.py stop     # 停旧实例
# 下次计算会自动拉起新实例
```

替换脚本前建议先 `python ..\panel\backup.py`。
