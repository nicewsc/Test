p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\rebuild_calc_scripts.py'
s = open(p, encoding='utf-8').read()

old = """# 用主游戏（未修改）的数据做底
_, obj = m.load_raw(MAIN)
obj = [e for e in obj if e[1] != b'CALC']"""
assert old in s, 'anchor'
new = """# 用主游戏（未修改）的数据做底
_, obj = m.load_raw(MAIN)
obj = [e for e in obj if e[1] != b'CALC']

# 计算副本：让「亡灵协同」层数使用快照值，而不是按副本地图重算
_PAT_A = '$game_variables[163]+=1'
_PAT_B = '$game_variables[163]=0#亡灵协同'
for _e in obj:
    _raw = _e[2]
    _raw = _raw.raw if hasattr(_raw, 'raw') else _raw
    try:
        _code = zlib.decompress(_raw)
    except Exception:
        continue
    if _PAT_A not in _code and _PAT_B not in _code:
        continue
    _txt = _code.decode('utf-8', 'replace')
    _txt = _txt.replace(_PAT_A, '$game_variables[163]+=1 if $dsh_syn163 == nil')
    _txt = _txt.replace(_PAT_B, '$game_variables[163]=($dsh_syn163 || 0)#亡灵协同')
    _e[2] = zlib.compress(_txt.encode('utf-8'))
    print('patched synergy in script', _e[1])"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('rebuild patches synergy counting')
