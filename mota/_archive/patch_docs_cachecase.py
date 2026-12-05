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
      '- 装备阶段已算出 ≤0 的怪（回血/无伤），不再进入技能相关阶段（C/D/E/F/G）；面板只显示当前已最优',
      '- 装备阶段已算出 ≤0 的怪（回血/无伤），不再进入技能相关阶段（C/D/E/F/G）；面板只显示当前已最优\n'
      '- 排查「教团教士 面板 56 / 游戏 1003」：确认是旧缓存残留，`admin.py clear-cache` 后与游戏一致；'
      '同名怪不同等级会分别列出（1003 / 404），属正常')
