p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\verify.py'
s = open(p, encoding='utf-8').read()

old = """    print('4) result:')
    if updated:"""
new = """    rows = 0
    try:
        with open(os.path.join(IO, 'dsh_gear.txt'), encoding='utf-8') as f:
            rows = sum(1 for ln in f if ln.strip())
    except OSError:
        rows = 0

    print('4) result:')
    if updated and rows == 0:
        print('   FAIL: refreshed but produced 0 rows (calculation broken)')
        return 1
    if updated:"""
assert old in s, 'verify result block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('verify requires non-empty rows')
