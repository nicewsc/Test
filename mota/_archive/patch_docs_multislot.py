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
      '- 修复技能池误把「支援/被动」当可放技能（奋勇反击被推荐到槽位）；候选恢复为仅「主动」技能',
      '- 修复技能池误把「支援/被动」当可放技能（奋勇反击被推荐到槽位）；候选恢复为仅「主动」技能\n'
      '- 多格装备：4 格以上启用「当前 + 单格替换」坐标下降候选（限 40 组），避免组合爆炸；'
      '3 格维持原策略\n'
      '- 计算实例空闲 30 秒自动挂起（NtSuspendProcess），下次请求自动唤醒；'
      '游戏进程设为 AboveNormal 优先级（托管自动设置）')
