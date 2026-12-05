p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_watch.py'
s = open(p, encoding='utf-8').read()

old = """    while True:
        try:
            if state_age() < 30:"""
new = """    while True:
        beat()
        try:
            if state_age() < 30:"""
assert old in s, 'loop anchor missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('beat() inserted into loop')
