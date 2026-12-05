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
      '- 阶段请求超时总预算 45 秒，超时走恢复并回退旧结果；阶段超时 15~20 秒',
      '- 阶段请求超时总预算 45 秒，超时走恢复并回退旧结果；阶段超时 15~20 秒\n- 状态变化时先立即刷新「当前伤害」（不等 0.5 秒防抖 + 整轮计算）')

patch('TODO.md',
      '- ✅ 计算实例窗口隐藏问题：结论是「启动即隐藏/移出屏幕」会让 RGSS 卡死，只能启动后再 SW_HIDE；闪窗只剩重启瞬间',
      '- ✅ 计算实例窗口隐藏问题：结论是「启动即隐藏/移出屏幕」会让 RGSS 卡死，只能启动后再 SW_HIDE；闪窗只剩重启瞬间\n- ✅ 状态变化时先刷新当前伤害（约 0.2 秒），再等完整最优计算')
