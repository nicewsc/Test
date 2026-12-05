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
      '- 新增「锁定第一格」开关（Ctrl+Alt+F9，或 admin.py lock-first on/off）：锁定后只搜索第二格，完整计算约 2.4 秒；面板显示「最优（锁定）」',
      '- 新增「锁定第一格」开关（Ctrl+Alt+F9，或 admin.py lock-first on/off）：锁定后只搜索第二格，完整计算约 2.4 秒；面板显示「最优（锁定）」\n'
      '- 面板加宽 302 → 400：名字列 120 → 200、最优行 150 → 250，分隔线延长到 392，装备名不再截断')
