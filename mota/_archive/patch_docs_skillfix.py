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
      '- 看门狗升级为 watchdog.py',
      '- 看门狗升级为 watchdog.py\n'
      '- 计算实例实验性补丁（仅 calc 副本，不影响主游戏）：\n'
      '  玩家组合里有技能时，即使普攻伤害为 0 也继续战斗而不是直接判「无法战胜」；\n'
      '  同时给 `rape?` 调用加 nil 保护。攻速为负的怪现在能算出技能伤害（如 28）。\n'
      '  还原方式：mota/_archive/rebuild_calc_scripts.py')

patch('TODO.md',
      '- ⬜ 攻速为负/0 时模拟误判「无法战胜」：',
      '- ⬜ 攻速为负/0 时模拟误判「无法战胜」（已做实验性计算端补丁，待游戏实测确认）：')
