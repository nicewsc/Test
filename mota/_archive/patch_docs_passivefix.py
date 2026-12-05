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
      '- 修复「面板不更新也不计算」：重复的 live/gear_watch 进程 + 残留 calc.lock；托管启动前会清理同名子进程',
      '- 修复「面板不更新也不计算」：重复的 live/gear_watch 进程 + 残留 calc.lock；托管启动前会清理同名子进程\n'
      '- 修复技能池误把「支援/被动」当可放技能（奋勇反击被推荐到槽位）；候选恢复为仅「主动」技能')
