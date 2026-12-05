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
      '- 计算实例实验性补丁（仅 calc 副本，不影响主游戏）：',
      '- 计算实例实验补丁 v2（仅 calc 副本）：\n'
      '  · 117：@evlist 指向的事件不存在时跳过（修 rape? nil 崩溃）\n'
      '  · 115：仅当组合里有「主动 + scope 1 + power>0」技能时，普攻 0 也不判负\n'
      '  效果：攻速为负的怪可算出技能伤害（如 43），批量刷新稳定\n'
      '  还原：mota/_archive/rebuild_calc_scripts.py；当前实验版构建脚本 '
      'rebuild_calc_evfix.py')

patch('TODO.md',
      '- ⬜ 攻速为负/0 时模拟误判「无法战胜」（已做实验性计算端补丁，待游戏实测确认）：',
      '- ⬜ 攻速为负/0 时模拟误判「无法战胜」：\n'
      '  实验补丁 v2（事件缺失跳过 + 仅伤害技能续战）已上，批量稳定，待游戏实测对照')
