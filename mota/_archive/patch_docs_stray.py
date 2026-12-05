import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, old, new):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    if old not in s:
        print('skip', name)
        return
    open(p, 'w', encoding='utf-8').write(s.replace(old, new, 1))
    print('updated', name)


patch('CHANGELOG.md',
      '- 状态变化时先立即刷新「当前伤害」（不等 0.5 秒防抖 + 整轮计算）',
      '- 状态变化时先立即刷新「当前伤害」（不等 0.5 秒防抖 + 整轮计算）\n- 计算实例启动前清理 helper\\calc 下残留的 Game.exe（双开/测试残留会导致同尺寸窗口闪烁）')

patch('TODO.md',
      '- ✅ 状态变化时先刷新当前伤害（约 0.2 秒），再等完整最优计算',
      '- ✅ 状态变化时先刷新当前伤害（约 0.2 秒），再等完整最优计算\n- ✅ 闪窗根因：测试残留的第二个计算实例一直可见；启动前会清理残留实例')
