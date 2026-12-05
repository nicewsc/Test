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
      '- 排查「教团教士 面板 56 / 游戏 1003」：确认是旧缓存残留，`admin.py clear-cache` 后与游戏一致；同名怪不同等级会分别列出（1003 / 404），属正常',
      '- 排查「教团教士 面板 56 / 游戏 1003」：确认是旧缓存残留，`admin.py clear-cache` 后与游戏一致；同名怪不同等级会分别列出（1003 / 404），属正常\n'
      '- 修复「面板不更新也不计算」：重复的 live/gear_watch 进程 + 残留 calc.lock；托管启动前会清理同名子进程')
