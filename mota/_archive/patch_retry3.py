p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        out = []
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
                    try:
                        _log_sample(st, eid, ids, tag, dmg)
                    except Exception:
                        pass
        except OSError:
            return []
        finally:
            _timings.append((label, round(time.time() - _t0, 2), len(out) if 'out' in dir() else 0))
        return out"""

new = """        out = []
        try:
            # 批次结果可能还没写完：条数不足时稍等重读（最多 3 次）
            for _try in range(3):
                out = []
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
                if len(out) >= len(lines):
                    break
                time.sleep(0.2)
            for eid, tag, ids, dmg in out:
                try:
                    _log_sample(st, eid, ids, tag, dmg)
                except Exception:
                    pass
        except OSError:
            return []
        finally:
            _timings.append((label, round(time.time() - _t0, 2), len(out) if 'out' in dir() else 0))
        return out"""

assert old in s, 'ask response block not matched'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('response completeness retry inserted')
