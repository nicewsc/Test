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
      '- ⬜ 公式层：同状态分组 top3 命中 58.3%，需继续特征工程后才有望 >85%',
      '- ⬜ 公式层评估（统一协议：留出新状态，不看同组）：\n'
      '  线性+eid 21.9%、GBDT 36.1%、GBDT+装备两两特征 16.7%（均未达 85% 目标）\n'
      '  → 结论：现特征不足以替代模拟，暂停公式层')
