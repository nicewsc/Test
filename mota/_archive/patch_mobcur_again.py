p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """        _atomic_write(os.path.join(IO, 'dsh_mobcur.txt'),
                      '\\n'.join('%d|0|0|%d' % (e, d) for e, d in rows2))"""
assert old in s, 'mobcur anchor'
new = """        # 当前伤害优先用游戏内求值（含光环），失败则用模型值
        try:
            import ingame as _ig6
            _csv6 = ','.join(str(x) for x in cur[:slots])
            _gd6 = {}
            for _e6, _d6 in rows2:
                _r6 = _ig6.eval_once(_e6, slots, [_csv6], timeout=2.5)
                if _r6:
                    _v6 = _r6[0][1]
                    if 0 <= _v6 < 100000000:
                        _gd6[_e6] = _v6
            if _gd6:
                rows2 = [(_e6, _gd6.get(_e6, _d6)) for _e6, _d6 in rows2]
        except Exception:
            pass
        _atomic_write(os.path.join(IO, 'dsh_mobcur.txt'),
                      '\\n'.join('%d|0|0|%d' % (e, d) for e, d in rows2))"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('game eval restored for current damage')
