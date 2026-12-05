import os
import re

A = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'

# 1) 注入脚本：导出 20→30 帧、面板 15→20 帧
p = os.path.join(A, 'inject_state5.py')
s = open(p, encoding='utf-8').read()
s2 = s.replace('@gr_tick % 10', '@gr_tick % 1')
# 找具体的 % 20 和 % 15 判断
patterns = [
    ('% 20) == 0', '% 30) == 0'),
    ('% 15) == 0', '% 20) == 0'),
]
changed = 0
for old, new in patterns:
    if old in s:
        s = s.replace(old, new, 1)
        changed += 1
open(p, 'w', encoding='utf-8').write(s)
print('injector intervals changed:', changed)

# 2) 托管：游戏启动时把它设为高于正常
p2 = os.path.join(P, 'helper_host.py')
t = open(p2, encoding='utf-8').read()
if 'set_game_priority' not in t:
    helper = '''
def set_game_priority():
    """把玩家游戏进程设为高于正常（每次检测到游戏时调用）。"""
    try:
        ps = ("Get-Process Game -ErrorAction SilentlyContinue | "
              "Where-Object { $_.Path -eq 'C:\\\\Users\\\\wsc\\\\Desktop\\\\MagicTower\\\\Game.exe' } | "
              "ForEach-Object { $_.PriorityClass = 'AboveNormal' }")
        subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       timeout=10, creationflags=0x08000000)
    except Exception:
        pass

'''
    anchor = 'def start_children():'
    t = t.replace(anchor, helper + '\n' + anchor, 1)
    old2 = """            if game_running():"""
    new2 = """            if game_running():
                set_game_priority()"""
    assert old2 in t
    t = t.replace(old2, new2, 1)
    open(p2, 'w', encoding='utf-8').write(t)
    print('host sets game priority')
