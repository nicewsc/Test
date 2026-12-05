import sys, re
sys.path.insert(0, r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive')
import inject_state5 as m

_, obj = m.load_raw(r'C:\Users\wsc\Desktop\never-revive-calc\Data\CommonEvents.rxdata')
e = obj[6]
at = e.attributes
lst = at.get('@list') or []
print('event 6 name', (at.get('@name') or b'').decode('utf-8', 'replace'))
print('trigger', at.get('@trigger'), 'switch', at.get('@switch_id'), 'cmds', len(lst))

lines = []
for j, c in enumerate(lst):
    a = c.attributes
    prm = a.get('@parameters') or []
    out = []
    for p in prm:
        if isinstance(p, (bytes, bytearray)):
            out.append(p.decode('utf-8', 'replace'))
        else:
            out.append(str(p))
    lines.append((j, a.get('@indent'), a.get('@code'), ' | '.join(out)))

with open(r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\common6_dump.txt', 'w', encoding='utf-8') as f:
    for j, ind, code, txt in lines:
        f.write('%04d %s %-4s %s\n' % (j, '  ' * (ind or 0), code, txt))

print('dumped', len(lines), 'commands')
for j, ind, code, txt in lines:
    if any(k in txt for k in ('209', '240', '构筑', '换钱', 'R_Key_F', 'Key')):
        if code in (111, 121, 122, 355, 117, 201, 123, 124, 125, 126, 127, 128, 129, 231, 232):
            print('%04d %s %-4s %s' % (j, '  ' * (ind or 0), code, txt[:110]))
