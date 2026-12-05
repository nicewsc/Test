p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_watch.py'
s = open(p, encoding='utf-8').read()

old = """                if sig and sig != last_sig:
                    time.sleep(0.5)"""
new = """                if sig and sig != last_sig:
                    try:
                        _ev = gear_calc.monster_events(st)
                        _cur = [int(x) for x in (st.get('equips') or [])]
                        _sl = int(st.get('slots') or 2)
                        if _ev:
                            gear_calc._emit_current(st, _ev, _cur, _sl)
                    except Exception:
                        pass
                    time.sleep(0.5)"""
assert old in s, 'watcher sig block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('emit current before debounce')
