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
      '- 计算实例实验补丁 v2（仅 calc 副本）：',
      '- 重要修复：响应协议加 sp 字段后，tag 解析位置错位，导致技能建议一直丢失；'
      '现已按 eid|evid|arr|dmg|sp|tag 正确解析\n'
      '- 面板在地图状态超过 30 秒未更新时显示「[暂停]」，避免误以为卡住\n'
      '- 计算实例实验补丁 v2（仅 calc 副本）：')

patch('TODO.md',
      '- ⬜ 攻速为负/0 时模拟误判「无法战胜」：',
      '- ✅ 技能建议丢失的根因已修（响应 tag 解析错位）\n'
      '- ⬜ 攻速为负/0 时模拟误判「无法战胜」：')
