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
      '- 面板「集火合计」改为条件显示',
      '- 面板「集火合计」改为条件显示\n'
      '- 地图快照改为「签名变化或每 5 秒」强制刷新，修复新刷出的怪不在快照里、'
      '导致「无法计算」的问题\n'
      '- 计算和面板统一使用 out/near.json 的最近怪物，不再各自按不同距离计算')

patch('TODO.md',
      '- ✅ 看门狗计划任务（每 5 分钟拉起托管），解决「进程被杀后面板不更新」',
      '- ✅ 看门狗计划任务（每 5 分钟拉起托管），解决「进程被杀后面板不更新」\n'
      '- ✅ 地图快照每 5 秒强制刷新（修复新刷怪无法计算）\n'
      '- ✅ near 列表统一（计算与面板同一批怪）')
