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
      '- taskkill/tasklist/powershell 调用统一加 CREATE_NO_WINDOW，避免黑框',
      '- taskkill/tasklist/powershell 调用统一加 CREATE_NO_WINDOW，避免黑框\n- 当前伤害独立刷新（每秒一次），不再等完整计算队列')

patch('TODO.md',
      '- ✅ 计算实例回退到稳定版（隐藏桌面/不渲染/工具窗口等实验改动已撤销，卡死问题解决）',
      '- ✅ 计算实例回退到稳定版（隐藏桌面/不渲染/工具窗口等实验改动已撤销，卡死问题解决）\n- ✅ 当前伤害每秒独立刷新，与完整最优计算解耦')
