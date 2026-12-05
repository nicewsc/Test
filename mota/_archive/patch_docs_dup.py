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
      '- 采集脚本支持随机组合（每图约 1000+ 条样本，10 秒级）；线性公式验证不通过（top3 命中约 16%，后悔率中位 90%），暂不接入粗排',
      '- 采集脚本支持随机组合（每图约 1000+ 条样本，10 秒级）；线性公式验证不通过（top3 命中约 16%，后悔率中位 90%），暂不接入粗排\n'
      '- 修复装备枚举两个 bug：同一件装备允许装多格（如 14,14），'
      '输出阶段不再误删重复组合；组合数 ≤400 时直接全枚举，超过则坐标下降')

patch('TODO.md',
      '- ⬜ 公式层：线性模型验证不通过（top3 16%，后悔率高），需要乘区特征或树模型',
      '- ⬜ 公式层：线性模型验证不通过（top3 16%，后悔率高），需要乘区特征或树模型\n'
      '- ✅ 装备重复组合修复 + 小规模全枚举（2 格 67 组全算，冷跑约 2.3 秒）')
