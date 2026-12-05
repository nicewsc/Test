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
      '- ✅ 装备重复组合修复 + 小规模全枚举（2 格 67 组全算，冷跑约 2.3 秒）',
      '- ✅ 非零装备不允许重复（按游戏实际）；两格全枚举 57 组，2.3 秒\n'
      '- ⬜ 偶发「某只怪没有结果行」：怀疑批次响应未写完就读取，待加完整性重试')
