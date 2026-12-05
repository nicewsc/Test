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
      '- 面板加宽 302 → 400：名字列 120 → 200、最优行 150 → 250，分隔线延长到 392，装备名不再截断',
      '- 面板加宽 302 → 400：名字列 120 → 200、最优行 150 → 250，分隔线延长到 392，装备名不再截断\n'
      '- 面板支持解析 c 格式技能 tag（多槽同时改），「技能:」行会列出具体槽位与技能名')
