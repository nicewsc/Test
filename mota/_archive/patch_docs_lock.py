import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, pairs):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    for old, new in pairs:
        if old not in s:
            print('skip', name, old[:30])
            continue
        s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('updated', name)


patch('GUIDE.md', [
    ('## 三、怎么用「最优」',
     '## 三、锁定第一格（可选）\n\n'
     '```\n'
     '按 Ctrl+Alt+F9 切换「锁定第一格」\n'
     '  锁定：只搜索第二格 + 技能槽位（快，约 2.4 秒）\n'
     '  解锁：两格都搜索（慢，约 3.4 秒）\n'
     '面板显示「最优（锁定）」表示当前处于锁定状态\n'
     '```\n\n'
     '## 四、怎么用「最优」'),
    ('## 四、常见现象', '## 五、常见现象'),
    ('## 五、出问题怎么办', '## 六、出问题怎么办'),
    ('## 六、不要做的事', '## 七、不要做的事'),
])

patch('README.md', [
    ('python panel\\admin.py clear-cache     # 清空计算缓存',
     'python panel\\admin.py clear-cache     # 清空计算缓存\npython panel\\admin.py lock-first on   # 锁定第一格（Ctrl+Alt+F9 亦可切换）'),
])

patch('CHANGELOG.md', [
    ('- 当前伤害独立刷新（每秒一次），不再等完整计算队列',
     '- 当前伤害独立刷新（每秒一次），不再等完整计算队列\n'
     '- 新增「锁定第一格」开关（Ctrl+Alt+F9，或 admin.py lock-first on/off）：'
     '锁定后只搜索第二格，完整计算约 2.4 秒；面板显示「最优（锁定）」'),
])

patch('TODO.md', [
    ('- ✅ 当前伤害每秒独立刷新，与完整最优计算解耦',
     '- ✅ 当前伤害每秒独立刷新，与完整最优计算解耦\n'
     '- ✅ 锁定第一格开关（Ctrl+Alt+F9 全局热键 / admin.py lock-first），锁定后完整计算约 2.4 秒'),
])
