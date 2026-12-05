p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\helper_host.py'
s = open(p, encoding='utf-8').read()

old = """        ps = ("Get-Process Game -ErrorAction SilentlyContinue | "
              "Where-Object { $_.Path -eq 'C:\\\\Users\\\\wsc\\\\Desktop\\\\MagicTower\\\\Game.exe' } | "
              "ForEach-Object { $_.PriorityClass = 'AboveNormal' }")"""
assert old in s, 'ps anchor'
new = """        _exe = os.path.join(GAME_DIR, 'Game.exe')
        ps = ("Get-Process Game -ErrorAction SilentlyContinue | "
              "Where-Object { $_.Path -eq '%s' } | "
              "ForEach-Object { $_.PriorityClass = 'AboveNormal' }" % _exe)"""
s = s.replace(old, new, 1)

# 路径统一走 paths（保留现有环境变量默认）
if 'import paths' not in s:
    old2 = "GAME_DIR = os.environ.get('DSH_GAME_DIR') or r'C:\\Users\\wsc\\Desktop\\MagicTower'"
    assert old2 in s, 'game dir anchor'
    s = s.replace(old2, "import paths\nGAME_DIR = paths.game_dir()", 1)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('helper_host paths patched')
