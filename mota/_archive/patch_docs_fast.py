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
      '- 性能：技能槽只有 2 个（槽位枚举 10→2）、G 精修每轮最多 8 件候选；单次模拟仍约 18~25ms，冷跑 7~8 秒、热跑约 0.5 秒',
      '- 性能：技能槽只有 2 个（槽位枚举 10→2）、G 精修每轮最多 8 件候选\n'
      '- 性能大修：只计算最近 2 只怪（面板只显示这两只）；'
      '透明窗口按 pid 缓存，不再每次请求重扫\n'
      '- 冷跑从 7.5 秒降到 2.8 秒，热跑约 0.5 秒\n'
      '- 新增离线采集 collect.py（批量枚举组合写 out/train.jsonl，供公式层拟合）')

patch('TODO.md',
      '- ⬜ 提速方向：公式层粗排（P3）仍未做，冷跑 7~8 秒',
      '- ✅ 冷跑 7.5s → 2.8s（只算最近 2 只 + 透明窗口缓存）\n'
      '- ⬜ 公式层：样本采集已通（collect.py / train.jsonl），线性拟合效果差，待特征工程')
