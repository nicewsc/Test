p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """                with open(RESP, encoding='utf-8', errors='replace') as f:
                    for line in f:
                        parts = line.strip().split('|')"""
assert old in s, 'read anchor'

new = """                _done = False
                with open(RESP, encoding='utf-8', errors='replace') as f:
                    for line in f:
                        if line.startswith('DONE|'):
                            _done = True
                            continue
                        parts = line.strip().split('|')"""
s = s.replace(old, new, 1)

old2 = """                if len(out) >= len(lines):
                    break"""
assert old2 in s, 'break anchor'
new2 = """                if _done and out:
                    break
                if len(out) >= len(lines):
                    break"""
s = s.replace(old2, new2, 1)

# 轮询间隔调小，配合完成标记
s = s.replace("                _last_size = _sz\n                time.sleep(0.15)",
              "                _last_size = _sz\n                time.sleep(0.05)", 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('ask uses DONE marker')
