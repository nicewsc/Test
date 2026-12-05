import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, pairs):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    for old, new in pairs:
        if old not in s:
            print('skip', name, old[:30])
            continue
        s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('updated', name)


patch('CHANGELOG.md', [
    ('- 计算实例启动前清理 helper\\calc 下残留的 Game.exe（双开/测试残留会导致同尺寸窗口闪烁）',
     '- 计算实例启动前清理 helper\\calc 下残留的 Game.exe（双开/测试残留会导致同尺寸窗口闪烁）\n'
     '- 计算实例改为运行在独立隐藏 Windows 桌面（CreateDesktop），窗口不再出现在用户桌面；'
     '主循环不再调用 Graphics.update；进程低优先级 + 固定核心'),
])

patch('TODO.md', [
    ('- ✅ 闪窗根因：测试残留的第二个计算实例一直可见；启动前会清理残留实例',
     '- ✅ 闪窗处理：计算实例改跑独立隐藏桌面 + 不渲染 + 低优先级；频率大幅下降，偶发闪仍存在\n'
     '- 备选：若无法接受，可切「手动模式」（去掉 gear_watch，按需 python panel\\admin.py refresh）'),
])

patch('README.md', [
    ('### 3.4 计算流水线（gear_calc）',
     '### 3.3.5 计算实例运行方式\n\n'
     '```\n'
     'calc_server 启动时创建独立隐藏桌面 DSHCalcDesk\n'
     'Game.exe 以 lpDesktop 方式启动到该桌面\n'
     '  → 窗口不会出现在用户桌面，也不抢焦点\n'
     '主循环用 sleep 替代 Graphics.update（不渲染）\n'
     '进程低优先级 + 固定最后一个 CPU 核心\n'
     '```\n\n'
     '### 3.4 计算流水线（gear_calc）'),
])
