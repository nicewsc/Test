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
    ('- ✅ 修复空闲实例被误判心跳超时（40 秒 → 600 秒），避免整轮空跑',
     '- ✅ 修复空闲实例被误判心跳超时（40 秒 → 600 秒），避免整轮空跑\n- ✅ 计算实例空闲回收 90 秒 → 30 分钟，并延长隐藏窗口重试（避免每隔一会弹一次窗）'),
])

patch('CHANGELOG.md', [
    ('- 空闲实例心跳阈值 40 秒 → 600 秒，避免误判卡死',
     '- 空闲实例心跳阈值 40 秒 → 600 秒，避免误判卡死\n- 实例空闲回收 90 秒 → 30 分钟；隐藏窗口重试 3 → 60 次（消除周期性弹窗）'),
])
