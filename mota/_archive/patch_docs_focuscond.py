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
      '- 面板新增「集火合计」：本图所有可见怪伤害求和（上一行显示）',
      '- 面板「集火合计」改为条件显示：只有本图存在带「集火」技能的怪时才出现（技能表里 id 239 即此类）')
