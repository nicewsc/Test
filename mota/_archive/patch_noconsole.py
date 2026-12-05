p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

reps = [
    ("out = subprocess.check_output(['tasklist', '/FI', 'PID eq %d' % pid],\n                       stderr=subprocess.DEVNULL)",
     "out = subprocess.check_output(['tasklist', '/FI', 'PID eq %d' % pid],\n                       stderr=subprocess.DEVNULL, creationflags=0x08000000)"),
    ("subprocess.run(['powershell', '-NoProfile', '-Command', ps],\n                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)",
     "subprocess.run(['powershell', '-NoProfile', '-Command', ps],\n                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20,\n                       creationflags=0x08000000)"),
    ("subprocess.run(['taskkill', '/PID', str(p), '/F'],\n                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)",
     "subprocess.run(['taskkill', '/PID', str(p), '/F'],\n                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,\n                           creationflags=0x08000000)"),
]

for old, new in reps:
    if old not in s:
        print('miss:', old.split('\n')[0][:50])
        continue
    s = s.replace(old, new, 1)

open(p, 'w', encoding='utf-8').write(s)
print('subprocess consoles hidden')
