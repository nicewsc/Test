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
      '- 地图快照改为「签名变化或每 5 秒」强制刷新',
      '- 地图快照改为「签名变化或每 5 秒」强制刷新\n'
      '- 看门狗升级为 watchdog.py：托管不在则拉起；监听心跳（watch_beat.txt）超过 120 秒'
      '则杀掉监听让托管重启\n'
      '- 面板侧自愈：结果文件超过 90 秒未更新时写 force_refresh.flag 触发重算')

patch('TODO.md',
      '- ✅ 地图快照每 5 秒强制刷新（修复新刷怪无法计算）',
      '- ✅ 地图快照每 5 秒强制刷新（修复新刷怪无法计算）\n'
      '- ✅ 监听心跳 + watchdog.py（托管/监听卡死自动恢复）')
