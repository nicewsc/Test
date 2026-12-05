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
      '- 修复双技能组合把技能放到「槽9」的 bug（游戏只有 2 个技能槽），这类非法组合会给出错误推荐（如 1094）',
      '- 技能槽数量修正为 12（游戏实际 12 个组合槽）；双技能组合数组长度同步改为 12\n'
      '- 「夜魇战兵 雪葬放槽9 → 1094」已游戏实测对上\n'
      '- 修复双技能组合槽位数组长度，避免越界/错位')

patch('TODO.md',
      '- ✅ 修复技能组合槽位越界（F 阶段只在真实槽位内配对）',
      '- ✅ 技能槽按游戏实际 12 个枚举；1094（雪葬槽9）实测正确')
