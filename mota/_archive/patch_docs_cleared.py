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
      '- 跨图列表只展开「相邻一跳 + 已走过」的地图（深度 8→4），未探索章节不再出现；已走过的图即使当前不可达也会列出怪物名，方便查漏怪',
      '- 跨图列表只显示「已走过」的图（不再展开相邻未走过的地图）；'
      '站在已清完的图会自动从缓存移除，也可用 `admin.py clear-map <id>` 手动清')

patch('README.md',
      ('python panel\\admin.py lock-first on   # 锁定第一格（Ctrl+Alt+F9 亦可切换）',
       'python panel\\admin.py lock-first on   # 锁定第一格（Ctrl+Alt+F9 亦可切换）\n'
       'python panel\\admin.py clear-map 14    # 把已清完的图从跨图列表移除'))
