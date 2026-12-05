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
      '- 多格装备：4 格以上启用「当前 + 单格替换」坐标下降候选（限 40 组），避免组合爆炸；3 格维持原策略',
      '- 多格装备：4 格以上启用「当前 + 单格替换」坐标下降候选（限 40 组），避免组合爆炸；3 格维持原策略\n'
      '- 技能耗蓝改为「计算器实测」（out/skill_costs.json，如雪葬 25、风暴之拳 15、陨石 0），'
      '技能候选按当前蓝量过滤；B 阶段限定最近受伤怪、F 阶段每组最多 12 个、G 改单轮\n'
      '- 关闭「其他可达图」与「已走过图剩余资源」两段（开关 SHOW_CROSS / SHOW_RES）')
