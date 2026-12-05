p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\OPTIMIZE.md'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')
banner = """# 性能优化方案（历史文档）

> ⚠️ 本文件写于 2026-11-21，部分数字已过时。
> 最新优化调研见 `RESEARCH.md`，当前状态见 `TODO.md`。
> 保留原因是里面记录了「评估次数决定耗时」的推理过程。
"""
if not s.startswith('# 性能优化方案（历史文档）'):
    s = s.replace('# 性能优化方案（当前架构）', banner, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('optimize doc marked historical')

p2 = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\README.md'
raw2 = open(p2, 'rb').read()
s2 = raw2.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')
anchor = "## 二、目录与文件"
index = """## 文档索引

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

"""
if '## 文档索引' not in s2:
    s2 = s2.replace(anchor, index + anchor, 1)
open(p2, 'wb').write(s2.encode('utf-8', 'surrogateescape'))
print('readme docs index added')
