p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        calc_server.ensure()
        t0 = time.time()
        while time.time() - t0 < timeout:
            if os.path.exists(RESP):
                return
            time.sleep(0.05)"""
new = """        calc_server.ensure()
        t0 = time.time()
        while time.time() - t0 < timeout:
            if os.path.exists(RESP):
                break
            time.sleep(0.05)
        if not os.path.exists(RESP):
            return
        rows2 = []
        try:
            with open(RESP, encoding='utf-8', errors='replace') as f:
                for line in f:
                    parts = line.strip().split('|')
                    if len(parts) < 4:
                        continue
                    try:
                        eid = int(parts[0])
                        dmg = int(parts[3])
                    except ValueError:
                        continue
                    if dmg == -1:
                        continue
                    rows2.append((eid, dmg))
        except OSError:
            return
        with open(os.path.join(GAME, 'dsh_mobcur.txt'), 'w', encoding='utf-8') as f:
            f.write('\\n'.join('%d|0|-1|%d' % (e, d) for e, d in rows2))"""
assert old in s, 'emit wait block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('current damage file written')

p2 = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
t = open(p2, encoding='utf-8').read()
old2 = """    try:
        for _eid, _nw, _sp, _d in mob_exact():"""
new2 = """    try:
        for _eid, _nw, _sp, _d in mob_cur():
            if _d is not None and _d != -1:
                exact[_eid] = (_d, _nw, _sp)
    except Exception:
        pass
    try:
        for _eid, _nw, _sp, _d in mob_exact():"""
assert old2 in t, 'mob_exact loop missing'
t = t.replace(old2, new2, 1)
open(p2, 'w', encoding='utf-8').write(t)
print('panel prefers fast current damage')
