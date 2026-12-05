p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()
for i, l in enumerate(s.splitlines(), 1):
    if 'resources_of' in l or ('"ss"' in l and 'get' in l):
        print(i, l.strip()[:120])
