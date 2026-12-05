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


patch('CHANGELOG.md', [
    ('- 实例空闲回收 90 秒 → 30 分钟；隐藏窗口重试 3 → 60 次（消除周期性弹窗）',
     '- 实例空闲回收 90 秒 → 30 分钟；隐藏窗口重试 3 → 60 次（消除周期性弹窗）\n- 托管自动隐藏输入法状态窗（QQPinyinStatusWndTSF 等），避免透明小框闪烁'),
])

patch('TODO.md', [
    ('- ✅ 计算实例空闲回收 90 秒 → 30 分钟，并延长隐藏窗口重试（避免每隔一会弹一次窗）',
     '- ✅ 计算实例空闲回收 90 秒 → 30 分钟，并延长隐藏窗口重试（避免每隔一会弹一次窗）\n- ✅ 托管自动隐藏输入法状态窗（透明小框 = QQPinyinStatusWndTSF），并清理重复子进程'),
])
