p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        _atomic_write(os.path.join(IO, 'dsh_mobcur.txt'),
                      '\\n'.join('%d|0|0|%d' % (e, d) for e, d in rows2))"""
assert old in s, 'mobcur write anchor'
new = """        # 用游戏内「带猎手/光环」的求值（与地图红字同源）
        try:
            import ingame as _ig3
            _csv3 = ','.join(str(x) for x in cur[:slots])
            _gd3 = {}
            for _e3, _d3 in rows2:
                _r3 = _ig3.eval_once(_e3, slots, [_csv3], timeout=3.0)
                if _r3:
                    _v3 = _r3[0][1]
                    if 0 <= _v3 < 100000000:
                        _gd3[_e3] = _v3
            if _gd3:
                rows2 = [(_e3, _gd3.get(_e3, _d3)) for _e3, _d3 in rows2]
        except Exception:
            pass
        _atomic_write(os.path.join(IO, 'dsh_mobcur.txt'),
                      '\\n'.join('%d|0|0|%d' % (e, d) for e, d in rows2))"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('mobcur uses hunt-aware in-game eval again')
