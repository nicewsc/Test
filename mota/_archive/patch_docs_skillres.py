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
      '- 面板支持解析 c 格式技能 tag（多槽同时改），「技能:」行会列出具体槽位与技能名',
      '- 面板支持解析 c 格式技能 tag（多槽同时改），「技能:」行会列出具体槽位与技能名\n'
      '- 技能建议加可信度过滤：伤害低于当前 30%（含负数）的结果不显示；'
      '受控测试确认「单个技能放不同槽位结果一致」，与游戏实测相符')

patch('TODO.md',
      '- ✅ 锁定第一格开关（Ctrl+Alt+F9 全局热键 / admin.py lock-first），锁定后完整计算约 2.4 秒',
      '- ✅ 锁定第一格开关（Ctrl+Alt+F9 全局热键 / admin.py lock-first），锁定后完整计算约 2.4 秒\n'
      '- ✅ 技能语义研究：单个技能放任意槽位伤害一致；极端组合的异常低值用「降幅 >70% 丢弃」过滤')
