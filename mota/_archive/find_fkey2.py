import sys
sys.path.insert(0, r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive')
import inject_state5 as m

_, obj = m.load_raw(r'C:\Users\wsc\Desktop\never-revive-calc\Data\CommonEvents.rxdata')
for i, e in enumerate(obj):
    if e is None:
        continue
    at = e.attributes
    name = (at.get('@name') or b'').decode('utf-8', 'replace')
    lst = at.get('@list') or []
    for j, c in enumerate(lst):
        a = c.attributes
        prm = a.get('@parameters') or []
        for p in prm:
            if isinstance(p, (bytes, bytearray)) and b'$R_Key_F' in p:
                print('event', i, name, 'cmd', j, 'code', a.get('@code'), p.decode('utf-8', 'replace')[:120])
