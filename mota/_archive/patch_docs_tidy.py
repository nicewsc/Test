# -*- coding: utf-8 -*-
p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\CHANGELOG.md'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

assert s.startswith('# 变更记录'), 'head'

summary = """

## 2026-11-23（摘要）

### 计算
- 4 格全枚举：阈值 400 → 1500，563 个组合精确枚举，A 阶段冷启动 3~4 秒
- 计算协议新增被动字段（第 6 字段 0/1，翻转开关 69/206），实测同组合 1015 vs 1070
- 结果行带事件 id，面板按「怪物 + 事件」匹配，避免同怪多刷新点串值
- 「10 倍数值」定位：状态文件时间戳冻结导致用旧上下文，非公式错误

### 面板
- 修复负伤害（回血）被 70% 保护规则误判「当前已最优」（条件加 d>0）
- 新增「预估」：精确结果未出时用代理模型给候选（超范围只给名字不给数字）
- 状态超 30 秒未更新显示「[暂停]」，暂停期间跳过计算

### 状态导出
- tick 的 dump_world：每帧 → 每 30 帧
- 状态导出：位置/血量/装备/技能/金币不变且 2 秒内跳过重建
- 内容不变时改用 File.utime 刷新时间戳（修复「面板误判过期不计算」）
- 世界快照：签名加入 var130/怪物表，兜底 5s → 15s

### 代理模型与缓存
- surrogate.py：用真实结果拟合每件装备权重（受伤最小为目标）
  留出验证 recall@100 92.8% / recall@200 97.1%；top5 仅 23% → 仅用于预筛
- 修正排序方向（分数越低越好），大搜索候选改为「权重前 N 全组合 + 截断 200」
- cache_db.py：calc_cache.txt 的 SQLite 增量镜像，代理模型改走数据库
- calc_log 超过 512KB 自动裁剪

### 实验（不采用）
- 纯 Ruby 战斗原型：1.4ms/场，但状态复刻不全，暂弃（PROTOTYPE_RUBY.md）
- mkxp-z：能跑脚本、协议可响应约 40ms，需 Ruby3 补丁且仍需 GL 窗口
- 公式移植：依赖约 2700 处状态赋值，不可行（FORMULA_FEASIBILITY.md）
- 按敌人防御分段拟合权重：数据摊薄后更差，继续用全局权重

### 事故与修复
- gear_calc.py 误改出重复代码块：已从当日 13:41 备份恢复并重打补丁
- ask() 内 `import calc_server` 造成局部变量遮蔽（UnboundLocalError）：已在函数头导入修复

---
"""

s = s.replace('# 变更记录', '# 变更记录\n' + summary, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('changelog summary inserted')
