p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')
lines = s.split('\n')

i_p0 = next(i for i, l in enumerate(lines) if '_p0 = 1 if' in l)
i_flip = next(i for i, l in enumerate(lines) if '_flip = 1 - _p0' in l)
assert i_flip == i_p0 + 1, (i_p0, i_flip)

indent = lines[i_p0][:len(lines[i_p0]) - len(lines[i_p0].lstrip())]
new = [
    indent + "_vsel = st.get('vsel') or {}",
    indent + "_cur284 = 0",
    indent + "try:",
    indent + "    _cur284 = int(_vsel.get('284') or 0)",
    indent + "except (TypeError, ValueError):",
    indent + "    _cur284 = 0",
    indent + "if _cur284 not in (226, 227):",
    indent + "    _cur284 = 227",
    indent + "_flip = 226 if _cur284 == 227 else 227",
]
lines[i_p0:i_flip + 1] = new
open(p, 'wb').write('\n'.join(lines).encode('utf-8', 'surrogateescape'))
print('flip now uses var284')
