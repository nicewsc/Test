p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
for i, l in enumerate(open(p, encoding='utf-8').read().splitlines(), 1):
    if "'c'" in l or '"c"' in l or "c%d" in l or "'c' +" in l:
        print(i, l.strip()[:130])
