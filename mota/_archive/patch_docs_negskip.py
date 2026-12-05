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
      '- 该过滤改为对所有推荐生效（含纯装备推荐），面板层兜底，杜绝 -452 这类不可信数值',
      '- 该过滤改为对所有推荐生效（含纯装备推荐），面板层兜底，杜绝 -452 这类不可信数值\n'
      '- 装备阶段已算出 ≤0 的怪（回血/无伤），不再进入技能相关阶段（C/D/E/F/G）；面板只显示当前已最优')
