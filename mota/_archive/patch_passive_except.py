p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')
lines = s.split('\n')

i = next(k for k, l in enumerate(lines) if "dsh_passive.txt" in l)
# 该行属于被动 try 的 try 体，后面补一个 except
assert lines[i].strip().startswith('_atomic_write'), lines[i]
lines[i + 1:i + 1] = ['        except Exception:', '            pass']

open(p, 'wb').write('\n'.join(lines).encode('utf-8', 'surrogateescape'))
print('passive try/except balanced')
