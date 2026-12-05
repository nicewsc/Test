import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
GAME = r'C:\Users\wsc\Desktop\MagicTower'
CALC = r'C:\Users\wsc\Desktop\MagicTower\helper\calc'
IO = r'C:\Users\wsc\Desktop\MagicTower\helper\io'

REPL = [
    (r'C:\Users\wsc\Desktop\永不复苏2.0正式版', GAME),
    (r'C:\Users\wsc\Desktop\never-revive-calc', CALC),
    (r'C:\Users\wsc\Desktop\rebirth-calc-io', IO),
]

files = ['live.py', 'gear_calc.py', 'gear_watch.py', 'calc_server.py',
         'deploy.py', 'health.py', 'test_calc.py', 'backup.py',
         'data_check.py', 'gen_skill_types.py']

for f in files:
    path = os.path.join(P, f)
    if not os.path.exists(path):
        continue
    s = open(path, encoding='utf-8').read()
    orig = s
    for a, b in REPL:
        s = s.replace(a, b)
    if s != orig:
        open(path, 'w', encoding='utf-8').write(s)
        print('patched', f)
