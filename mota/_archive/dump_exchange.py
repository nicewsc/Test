import sys
sys.path.insert(0, r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive')
import inject_state5 as m

_, obj = m.load_raw(r'C:\Users\wsc\Desktop\never-revive-calc\Data\CommonEvents.rxdata')

def dump(eid, limit=40):
    e = obj[eid]
    at = e.attributes
    name = (at.get('@name') or b'').decode('utf-8', 'replace')
    print('==== event', eid, name, 'trigger', at.get('@trigger'), 'switch', at.get('@switch_id'))
    for j, c in enumerate((at.get('@list') or [])[:limit]):
        a = c.attributes
        prm = a.get('@parameters') or []
        out = []
        for p in prm:
            if isinstance(p, (bytes, bytearray)):
                out.append(p.decode('utf-8', 'replace'))
            else:
                out.append(str(p))
        print(a.get('@indent'), a.get('@code'), ' | '.join(out)[:130])

dump(67)
dump(82)
