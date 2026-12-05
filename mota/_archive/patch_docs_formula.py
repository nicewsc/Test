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
      '- 新增装备效果提取：out/equip_effects.json（130 个装备 id、759 条条件片段）',
      '- 新增装备效果提取：out/equip_effects.json（130 个装备 id、759 条条件片段）\n'
      '- 采集脚本支持随机组合（每图约 1000+ 条样本，10 秒级）；'
      '线性公式验证不通过（top3 命中约 16%，后悔率中位 90%），暂不接入粗排')

patch('TODO.md',
      '- ⬜ 公式层：样本采集已通（collect.py / train.jsonl），线性拟合效果差，下一步用 equip_coeffs 做乘区特征',
      '- ⬜ 公式层：线性模型验证不通过（top3 16%，后悔率高），需要乘区特征或树模型\n'
      '- ⬜ 采集脚本已支持随机组合，单图 1000+ 条 / 10 秒')
