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


patch('TODO.md',
      """⬜ 攻速为负/0 时误判「无法战胜」（已三次尝试，均回滚）
   试过：atkspeed 下限（无效）、有技能续战（批量不稳）、
        仅伤害技能续战 + 事件缺失跳过（第二次刷新无结果）
   结论：需要复刻战斗准备阶段的事件/光环上下文，属大工程，暂缓""",
      """✅ 攻速为负/0 的怪：根因是世界快照变量过期
   脚本补偿 `@oldmcombo += 0.15*(敌人agi - max(var130,0))`
   变量同步后，加速手套组合算出 896，与游戏完全一致
   （之前三次补丁方向错误，已全部回滚）""")

patch('CHANGELOG.md',
      '- 缓存升到 V4',
      """- 攻速为负的怪数值偏差根因：世界快照的 `$game_variables[130]` 过期，
  导致攻速补偿算错（848/882 vs 游戏 896）；快照每 5 秒刷新后一致
- 缓存升到 V4""")
