import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, pairs):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    for old, new in pairs:
        if old not in s:
            print('skip', name, old[:30])
            continue
        s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('updated', name)


patch('CHANGELOG.md', [
    ('- 跨图列表只展开「相邻一跳 + 已走过」的地图（深度 8→4），未探索章节不再出现；已走过的图即使当前不可达也会列出怪物名，方便查漏怪',
     '- 跨图列表只展开「相邻一跳 + 已走过」的地图（深度 8→4），未探索章节不再出现；已走过的图即使当前不可达也会列出怪物名，方便查漏怪\n'
     '- 计算实例回退到稳定版本：正常启动 + SW_HIDE 隐藏、保留 Graphics.update、去掉隐藏桌面/工具窗口/优先级/清理 stray 等实验改动\n'
     '- taskkill/tasklist/powershell 调用统一加 CREATE_NO_WINDOW，避免黑框'),
])

patch('TODO.md', [
    ('- 备选：若仍无法接受偶发闪，可切「手动模式」（去掉 gear_watch，按需 python panel\\admin.py refresh）',
     '- ✅ 计算实例回退到稳定版（隐藏桌面/不渲染/工具窗口等实验改动已撤销，卡死问题解决）\n'
     '- 备选：若仍无法接受偶发闪，可切「手动模式」（去掉 gear_watch，按需 python panel\\admin.py refresh）'),
])
