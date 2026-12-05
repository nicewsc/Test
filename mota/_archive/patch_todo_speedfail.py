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


patch('TODO.md',
      '- ✅ 监听心跳 + watchdog.py（托管/监听卡死自动恢复）',
      '- ✅ 监听心跳 + watchdog.py（托管/监听卡死自动恢复）\n'
      '- ⬜ 攻速为负/0 时模拟误判「无法战胜」：\n'
      '  已试两种计算端补丁均失败（atkspeed 下限无效；允许技能续战后触发 '
      '`undefined method rape? for nil`，依赖地图事件上下文）。\n'
      '  需专门复刻战斗准备阶段的事件/光环上下文，工作量大，暂缓')
