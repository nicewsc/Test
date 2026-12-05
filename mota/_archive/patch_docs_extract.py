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
      '- 新增离线采集 collect.py（批量枚举组合写 out/train.jsonl，供公式层拟合）',
      '- 新增离线采集 collect.py（批量枚举组合写 out/train.jsonl，供公式层拟合）\n'
      '- 新增装备效果提取：out/equip_effects.json（130 个装备 id、759 条条件片段）\n'
      '  与 out/equip_coeffs.json（92 件装备、406 条数值系数）')

patch('TODO.md',
      '- ⬜ 公式层：样本采集已通（collect.py / train.jsonl），线性拟合效果差，待特征工程',
      '- ✅ 装备效果提取：equip_effects.json / equip_coeffs.json\n'
      '- ⬜ 公式层：样本采集已通（collect.py / train.jsonl），线性拟合效果差，'
      '下一步用 equip_coeffs 做乘区特征')
