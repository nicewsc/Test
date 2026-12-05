import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\TODO.md'
s = open(p, encoding='utf-8').read()

anchor = "### P2 · 功能"
assert anchor in s

block = """### P1-2 · 缓存健壮性（来自外部建议，待做）

- ⬜ 缓存加 schema 版本号：计算器缓存键前缀加版本常量，格式变更自动失效
- ⬜ 地图/装备变化时主动清对应缓存键（现在只靠上下文指纹，旧键会残留）
- ⬜ 缓存文件损坏时的自愈（解析失败自动清空重建）

### P1-3 · 外部建议的结论（已评估，暂不做）

- ✅ 窗口彻底不闪：不可行（SW_HIDE / 离屏 / 独立桌面都试过，会闪或模拟异常）
- ✅ 精确模拟压到 1 秒：不现实（瓶颈在游戏自身战斗逻辑）
- ✅ NoDeactivate 防暂停：不适用（CALC 循环不依赖窗口焦点，隐藏时仍能算）
- ⬜ 并行多实例：试过失败，需要故障转移，暂缓

"""

s = s.replace(anchor, block + anchor, 1)
open(p, 'w', encoding='utf-8').write(s)
print('TODO updated')
