p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """            for _try in range(3):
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
                        # 响应格式：eid|evid|arr|dmg|sp|tag
                        tag = parts[5] if len(parts) > 5 else ''
                        out.append((eid, tag, ids, dmg))
                if len(out) >= len(lines):
                    break
                time.sleep(0.2)"""
new = """            _last_size = -1
            _stable = 0
            _deadline = time.time() + min(timeout, 120.0)
            while time.time() < _deadline:
                out = []
                try:
                    _sz = os.path.getsize(RESP)
                except OSError:
                    _sz = -1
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
                        tag = parts[5] if len(parts) > 5 else ''
                        out.append((eid, tag, ids, dmg))
                if len(out) >= len(lines):
                    break
                if _sz == _last_size:
                    _stable += 1
                    if _stable >= 2 and out:
                        break
                else:
                    _stable = 0
                _last_size = _sz
                time.sleep(0.15)"""
assert old in s, 'parse loop anchor'
s = s.replace(old, new, 1)

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('ask waits for stable response')
