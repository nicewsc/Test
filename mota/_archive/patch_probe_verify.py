import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    def ask(tag):
        if os.path.exists(RESP):
            os.remove(RESP)
        line = '%d|%s|%d|%d' % (eid, payload, slots, evid)
        if tag:
            line += '|' + tag
        with open(REQ, 'w', encoding='ascii') as f:
            f.write('SEQ %d\\n%s' % (time.time_ns(), line))
        calc_server.ensure()
        t0 = time.time()
        while time.time() - t0 < timeout:
            if os.path.exists(RESP):
                return _read_exact_sp()
            time.sleep(0.05)
        return None"""
new = """    def ask(tag):
        for _attempt in range(3):
            if os.path.exists(RESP):
                os.remove(RESP)
            line = '%d|%s|%d|%d' % (eid, payload, slots, evid)
            if tag:
                line += '|' + tag
            with open(REQ, 'w', encoding='ascii') as f:
                f.write('SEQ %d\\n%s' % (time.time_ns(), line))
            calc_server.ensure()
            t0 = time.time()
            while time.time() - t0 < timeout:
                if os.path.exists(RESP):
                    try:
                        text = open(RESP, encoding='utf-8').read()
                    except Exception:
                        text = ''
                    want = line
                    if want in text or not tag:
                        return _read_exact_sp()
                    break
                time.sleep(0.05)
            time.sleep(0.3)
        return None"""
assert old in s, 'probe ask block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('probe verifies tag in response')
