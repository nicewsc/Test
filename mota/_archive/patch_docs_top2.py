import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, pairs):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    for old, new in pairs:
        assert old in s, (name, old[:40])
        s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('updated', name)


patch('TODO.md', [
    ('- ⬜ 交叉阶段缩到 2 只 / E 候选减半：预计还能省 0.5~1 秒（收益已不大）',
     '- ✅ 交叉/精修阶段缩到最近 2 只；面板也只显示 2 只（实测完整 3.0 秒 / 复用 0.52 秒）'),
    ('- ✅ 修复 `_wait_world` 空等 3 秒：单轮 5.46s → 3.41s',
     '- ✅ 修复 `_wait_world` 空等 3 秒：单轮 5.46s → 3.41s\n- ✅ 修复空闲实例被误判心跳超时（40 秒 → 600 秒），避免整轮空跑'),
])

patch('CHANGELOG.md', [
    ('- 实测阶段耗时：A 0.30s / E 0.40s / G 0.30s×2',
     '- 实测阶段耗时：A 0.30s / E 0.40s / G 0.30s×2\n- 交叉/精修与面板改为最近 2 只：完整 3.0s / 复用 0.52s\n- 空闲实例心跳阈值 40 秒 → 600 秒，避免误判卡死'),
])

patch('GUIDE.md', [
    ('右侧从上到下通常有：',
     '右侧顶部会显示最近 2 只怪；再往下是本图其他/跨图列表。\n\n右侧从上到下通常有：'),
])

patch('OPTIMIZE.md', [
    ('实测：完整 3.4 秒 → 复用 0.58 秒',
     '实测：完整 3.0 秒 → 复用 0.52 秒（近怪/面板已缩到 2 只）'),
])
