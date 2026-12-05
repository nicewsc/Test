p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

old = """def start():
    stop()"""
new = """def _kill_stray():
    \"\"\"杀掉 helper\\\\calc 下没有被记录的 Game.exe（测试残留 / 双开）。\"\"\"
    try:
        ps = ('Get-Process Game -ErrorAction SilentlyContinue | '
              'Where-Object { $_.Path -like \\'*helper\\\\calc*\\' } | '
              'Stop-Process -Force -ErrorAction SilentlyContinue')
        subprocess.run(['powershell', '-NoProfile', '-Command', ps],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
    except Exception:
        pass


def start():
    stop()
    _kill_stray()"""
assert old in s, 'start def missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('stray instance cleanup added')
