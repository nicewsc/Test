p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_watch.py'
s = open(p, encoding='utf-8').read()

old = """                _pos = (st.get('map'), st.get('x'), st.get('y'))
                if _pos != last_pos:
                    last_pos = _pos
                    time.sleep(0.2)
                    continue"""
new = """                _pos = (st.get('map'), st.get('x'), st.get('y'))
                if _pos != last_pos:
                    last_pos = _pos
                    time.sleep(0.2)
                    continue
                # 当前伤害独立刷新（每 1 秒一次，不等完整计算）
                try:
                    if time.time() - globals().get('_last_emit', 0) > 1.0:
                        globals()['_last_emit'] = time.time()
                        _ev = gear_calc.monster_events(st)
                        _cur = [int(x) for x in (st.get('equips') or [])]
                        _sl = int(st.get('slots') or 2)
                        if _ev:
                            gear_calc._emit_current(st, _ev, _cur, _sl)
                except Exception:
                    pass"""
assert old in s, 'watcher position block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('independent current damage refresh')
