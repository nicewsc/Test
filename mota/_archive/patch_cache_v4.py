import os

A = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'

# 1) CALC 签名前缀 V3 -> V4
p = os.path.join(A, 'calc_server2.rb.txt')
s = open(p, encoding='utf-8').read()
assert "sig = 'V3|'" in s
s = s.replace("sig = 'V3|'", "sig = 'V4|'", 1)
open(p, 'w', encoding='utf-8').write(s)
print('calc sig -> V4')

# 2) 缓存守卫 schema 同步
p2 = os.path.join(P, 'calc_server.py')
t = open(p2, encoding='utf-8').read()
assert "CACHE_SCHEMA = 'V3'" in t
t = t.replace("CACHE_SCHEMA = 'V3'", "CACHE_SCHEMA = 'V4'", 1)
open(p2, 'w', encoding='utf-8').write(t)
print('cache schema -> V4')
