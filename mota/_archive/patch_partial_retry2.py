p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = '''        out = []
        try:
            with open(RESP, encoding='utf-8', errors='replace') as f:
                for line in f:
                    parts = line.strip().split('|')
                    if len(parts) < 4:
                        continue
                    try:
                        eid = int(parts[0])
                        ids = [int(x) for x in parts[2].split(',') if x != '']
                        dmg = int(parts[3])
                    except ValueError:
                        continue
                    tag = parts[4] if len(parts) > 4 else ''
                    out.append((eid, tag, ids, dmg))
        except OSError:
            return []'''

new = '''        out = []
        try:
            full = []
            for _try in range(3):
                full = []
                with open(RESP, encoding='utf-8', errors='replace') as f:
                    for line in f:
                        parts = line.strip().split('|')
                        if len(parts) < 4:
                            continue
                        try:
                            eid = int(parts[0])
                            ids = [int(x) for x in parts[2].split(',') if x != '']
                            dmg = int(parts[3])
                        except ValueError:
                            continue
                        tag = parts[4] if len(parts) > 4 else ''
                        full.append((eid, tag, ids, dmg))
                if len(full) >= len(lines):
                    break
                time.sleep(0.15)
            for eid, tag, ids, dmg in full:
                try:
                    _log_sample(st, eid, ids, tag, dmg)
                except Exception:
                    pass
            out = full
        except OSError:
            return []'''

assert old in s, 'ask parse block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('partial response retry added cleanly')
