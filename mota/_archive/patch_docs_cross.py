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
      '- 计算实例窗口设 WS_EX_TOOLWINDOW 并隐藏，任务栏不再出现第二个游戏图标',
      '- 计算实例窗口设 WS_EX_TOOLWINDOW 并隐藏，任务栏不再出现第二个游戏图标\n'
      '- 跨图列表只展开「相邻一跳 + 已走过」的地图（深度 8→4），未探索章节不再出现；'
      '已走过的图即使当前不可达也会列出怪物名，方便查漏怪')

patch('TODO.md',
      '- 备选：若仍无法接受偶发闪，可切「手动模式」（去掉 gear_watch，按需 python panel\\admin.py refresh）',
      '- ✅ 跨图列表修正：只展开相邻一跳 + 已走过的图；已走过的图列出怪物名查漏怪\n'
      '- 备选：若仍无法接受偶发闪，可切「手动模式」（去掉 gear_watch，按需 python panel\\admin.py refresh）')
