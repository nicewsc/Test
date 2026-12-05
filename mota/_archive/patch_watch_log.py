p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_watch.py'
s = open(p, encoding='utf-8').read()

old = """                    last_sig = sig
                    rows = gear_calc.refresh(quiet=True)
                    last_run = time.time()"""
new = """                    last_sig = sig
                    log('refresh start map=%s' % st.get('map'))
                    try:
                        rows = gear_calc.refresh(quiet=True)
                        log('refresh done rows=%d' % len(rows or []))
                    except Exception as exc:
                        log('refresh error: %s' % exc)
                        rows = []
                    last_run = time.time()"""
assert old in s, 'refresh call block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('refresh logging added')
