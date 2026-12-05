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
      '- 计算实例改为运行在独立隐藏 Windows 桌面（CreateDesktop），窗口不再出现在用户桌面；主循环不再调用 Graphics.update；进程低优先级 + 固定核心',
      '- 计算实例改为运行在独立隐藏 Windows 桌面（CreateDesktop），窗口不再出现在用户桌面；主循环不再调用 Graphics.update；进程低优先级 + 固定核心\n- 计算实例窗口设 WS_EX_TOOLWINDOW 并隐藏，任务栏不再出现第二个游戏图标')

patch('TODO.md',
      '- 备选：若无法接受，可切「手动模式」（去掉 gear_watch，按需 python panel\\admin.py refresh）',
      '- ✅ 计算实例窗口设为工具窗口并隐藏，任务栏只剩游戏一个图标\n- 备选：若仍无法接受偶发闪，可切「手动模式」（去掉 gear_watch，按需 python panel\\admin.py refresh）')
