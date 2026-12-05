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
      '- 面板新增「集火合计」：本图所有可见怪伤害求和（上一行显示）',
      '- 面板新增「集火合计」：本图所有可见怪伤害求和（上一行显示）\n'
      '- 新增看门狗计划任务 RebirthHelperWatchdog：每 5 分钟检查托管，'
      '缺失则自动拉起（托管有单例锁，重复启动会自动退出）')

patch('TODO.md',
      '- ⬜ 公式层：3 格 1480 条新样本后均值 R² 0.51，排名仍不可靠，暂不接入',
      '- ⬜ 公式层：3 格 1480 条新样本后均值 R² 0.51，排名仍不可靠，暂不接入\n'
      '- ✅ 看门狗计划任务（每 5 分钟拉起托管），解决「进程被杀后面板不更新」')
