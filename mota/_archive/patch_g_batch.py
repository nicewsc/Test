p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = 'items2 = [0]'
i0 = s.index(anchor)
start = s.index('        for eid, evid in events:', i0)
end_marker = '            bestG[eid] = (cur_ids, base_dmg, base_tag)'
end = s.index(end_marker, start) + len(end_marker)

new_block = '''        _st8 = {}
        for eid, evid in events:
            if eid not in near_pos:
                continue
            base_ids = None
            base_dmg = None
            base_tag = ''
            for cand in (bestF.get(eid), bestE.get(eid), bestC.get(eid), bestA.get(eid)):
                if cand:
                    if base_dmg is None or cand[1] < base_dmg:
                        base_ids = cand[0]
                        base_dmg = cand[1]
                        base_tag = cand[2] if len(cand) > 2 else ''
            if base_ids is None:
                continue
            _st8[eid] = {'cur': list(base_ids), 'dmg': base_dmg, 'tag': base_tag, 'evid': evid}
        for _round in range(2):
            lines = []
            for eid, info in _st8.items():
                cur_ids = info['cur']
                _slots_iter = range(len(cur_ids))
                if first_locked():
                    _slots_iter = range(1, len(cur_ids))
                for slot in _slots_iter:
                    for g in items2:
                        if cur_ids[slot] == g:
                            continue
                        if g and g in cur_ids:
                            continue
                        if len(cur_ids) and cur_ids[slot] == 0 and g == 0:
                            continue
                        trial = list(cur_ids)
                        trial[slot] = g
                        payload = ','.join(str(x) for x in trial)
                        if info['tag']:
                            lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, info['evid'], info['tag']))
                        else:
                            lines.append('%d|%s|%d|%d' % (eid, payload, slots, info['evid']))
            if not lines:
                break
            got = ask(lines, 30.0, 'G')
            _upd = {}
            for _e, tag2, ids2, dmg2 in got:
                if dmg2 == -1:
                    continue
                info = _st8.get(_e)
                if not info:
                    continue
                if dmg2 < info['dmg'] and (_e not in _upd or dmg2 < _upd[_e][1]):
                    _upd[_e] = (ids2, dmg2, tag2)
            if not _upd:
                break
            for _e, (ids2, dmg2, tag2) in _upd.items():
                _st8[_e]['cur'] = ids2
                _st8[_e]['dmg'] = dmg2
                _st8[_e]['tag'] = tag2 or _st8[_e]['tag']
        for eid, info in _st8.items():
            bestG[eid] = (info['cur'], info['dmg'], info['tag'])'''

s = s[:start] + new_block + s[end:]
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('G phase batched across monsters')
