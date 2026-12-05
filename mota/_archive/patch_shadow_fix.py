p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """            if globals()['_CONSEC_TIMEOUT'] >= 2:
                globals()['_CONSEC_TIMEOUT'] = 0
                try:
                    import calc_server
                    calc_server.stop()
                    time.sleep(1.0)
                    calc_server.start()
                except Exception:
                    pass"""
new = """            if globals()['_CONSEC_TIMEOUT'] >= 2:
                globals()['_CONSEC_TIMEOUT'] = 0
                try:
                    import calc_server as _cs
                    _cs.stop()
                    time.sleep(1.0)
                    _cs.start()
                except Exception:
                    pass"""
assert old in s, 'timeout restart block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('fixed shadowed import')
