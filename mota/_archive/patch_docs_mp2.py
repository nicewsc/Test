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
      '- 技能耗蓝改为「计算器实测」（out/skill_costs.json，如雪葬 25、风暴之拳 15、陨石 0），技能候选按当前蓝量过滤；B 阶段限定最近受伤怪、F 阶段每组最多 12 个、G 改单轮',
      '- 技能耗蓝改为「计算器实测」并缓存（out/skill_costs.json，当前 陨石 0 / 风暴之拳 15 / 雪葬 25）；'
      '技能候选按当前蓝量过滤（蓝不够直接不进搜索）；蓝量低于上限 50% 时不重新探测，避免把 0 当真实耗蓝')

patch('TODO.md',
      '- ✅ 锁定第一格开关（Ctrl+Alt+F9 全局热键 / admin.py lock-first），锁定后完整计算约 2.4 秒',
      '- ✅ 锁定第一格开关（Ctrl+Alt+F9 全局热键 / admin.py lock-first），锁定后完整计算约 2.4 秒\n'
      '- ✅ 技能耗蓝实测 + 当前蓝量过滤（out/skill_costs.json，上下文变化自动重测）\n'
      '- ✅ 多格装备坐标下降候选（4 格以上，限 40 组）\n'
      '- ✅ 计算实例空闲挂起 / 游戏进程 AboveNormal\n'
      '- ✅ 关闭「其他可达图」与「已走过资源」两段')
