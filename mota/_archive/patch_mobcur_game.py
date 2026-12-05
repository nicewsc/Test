p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        _atomic_write(os.path.join(IO, 'dsh_mobcur.txt'),
                      '\\n'.join('%d|0|0|%d' % (e, d) for e, d in rows2))"""
assert old in s, 'mobcur write anchor'
new = """        # 优先用游戏内真实求值（带猎手/光环，与地图红字一致）
        try:
            import ingame as _ig2
            _csv2 = ','.join(str(x) for x in cur[:slots])
            _gd = {}
            for _e2, _d2 in rows2:
                _r2 = _ig2.eval_once(_e2, slots, [_csv2], timeout=3.0)
                if _r2:
                    _v2 = _r2[0][1]
                    if 0 <= _v2 < 100000000:
                        _gd[_e2] = _v2
            if _gd:
                rows2 = [(_e2, _gd.get(_e2, _d2)) for _e2, _d2 in rows2]
        except Exception:
            pass
        _atomic_write(os.path.join(IO, 'dsh_mobcur.txt'),
                      '\\n'.join('%d|0|0|%d' % (e, d) for e, d in rows2))"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mobcur now uses in-game hunt-aware evaluation')
