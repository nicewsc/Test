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
      '- 技能建议加可信度过滤：伤害低于当前 30%（含负数）的结果不显示；受控测试确认「单个技能放不同槽位结果一致」，与游戏实测相符',
      '- 技能建议加可信度过滤：伤害低于当前 30%（含负数）的结果不显示；受控测试确认「单个技能放不同槽位结果一致」，与游戏实测相符\n'
      '- 该过滤改为对所有推荐生效（含纯装备推荐），面板层兜底，杜绝 -452 这类不可信数值')
