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
      '- 修复装备枚举：非零装备不允许重复（游戏实际不能穿两件同名，仅允许空格 0），',
      '- 修复装备枚举：非零装备不允许重复（游戏实际不能穿两件同名，仅允许空格 0），禁用重复组合；\n'
      '- 缓存签名升级 V3：包含玩家攻防等属性与技能列表，属性变化自动失效\n'
      '- 面板新增「集火合计」：本图所有可见怪伤害求和（上一行显示）\n'
      '- 面板结果超过 180 秒未更新时标注「（旧）」')

patch('TODO.md',
      '- ⬜ 偶发「某只怪没有结果行」：怀疑批次响应未写完就读取，待加完整性重试',
      '- ✅ 批次响应完整性重试（条数不足等待重读）\n'
      '- ✅ 计算与面板共用同一 near 列表（out/near.json），不再出现「无法计算」\n'
      '- ✅ 缓存签名 V3（含属性/技能）、面板旧值标注、集火合计\n'
      '- ⬜ 公式层：3 格 1480 条新样本后均值 R² 0.51，排名仍不可靠，暂不接入')
