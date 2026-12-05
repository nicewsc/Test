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
      '- 跨图列表只显示「已走过」的图（不再展开相邻未走过的地图）；站在已清完的图会自动从缓存移除，也可用 `admin.py clear-map <id>` 手动清',
      '- 跨图列表只显示「已走过」的图；站在已清完的图会自动记录\n'
      '- 「走过」与「清完」拆开记录：`out/visited_maps.json` 与 `helper/io/cleared_maps.json`，'
      '清完的图不再出现在跨图/资源列表，但不会丢失走过记录；`admin.py clear-map <id>` 会同时标记清完')
