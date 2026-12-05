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
      '- 技能耗蓝改为「计算器实测」并缓存',
      '- 技能耗蓝改为「计算器实测」并缓存\n'
      '- 性能：技能槽只有 2 个（槽位枚举 10→2）、G 精修每轮最多 8 件候选；'
      '单次模拟仍约 18~25ms，冷跑 7~8 秒、热跑约 0.5 秒\n'
      '- 修复 gear_watch 引用未定义 IO 导致监听报错停止的问题')

patch('TODO.md',
      '- ✅ 关闭「其他可达图」与「已走过资源」两段',
      '- ✅ 关闭「其他可达图」与「已走过资源」两段\n'
      '- ✅ 技能槽按实际 2 个枚举（原 10 个）；G 精修限 8 件候选\n'
      '- ⬜ 提速方向：公式层粗排（P3）仍未做，冷跑 7~8 秒')
