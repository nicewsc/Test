p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """    rows = []
    for eid, evid in events:"""
new = """    # 阶段 G：邻域精修（适配 3~6 格，两轮单格替换）
    bestG = {}
    try:
        items2 = [0] + sorted(set(list(st.get('weapons') or []) + list(st.get('armors') or [])
                                  + [g for g in cur if g]))
        for eid, evid in events:
            if eid not in near:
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
            cur_ids = list(base_ids)
            for _round in range(2):
                lines = []
                for slot in range(len(cur_ids)):
                    for g in items2:
                        if cur_ids[slot] == g:
                            continue
                        trial = list(cur_ids)
                        trial[slot] = g
                        payload = ','.join(str(x) for x in trial)
                        if base_tag:
                            lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, base_tag))
                        else:
                            lines.append('%d|%s|%d|%d' % (eid, payload, slots, evid))
                if not lines:
                    break
                got = ask(lines, 25.0)
                better = None
                for _e, tag2, ids2, dmg2 in got:
                    if dmg2 == -1:
                        continue
                    if _dmg_better := (base_dmg is None or dmg2 < base_dmg):
                        if better is None or dmg2 < better[1]:
                            better = (ids2, dmg2, tag2)
                if better:
                    cur_ids, base_dmg, base_tag = better[0], better[1], better[2] or base_tag
                else:
                    break
            bestG[eid] = (cur_ids, base_dmg, base_tag)
    except Exception:
        bestG = {}

    rows = []
    for eid, evid in events:"""
assert old in s, 'rows anchor missing'
s = s.replace(old, new, 1)

old2 = """        if eid in bestF:
            cands.append((bestF[eid][1], bestF[eid][0], bestF[eid][2]))"""
new2 = """        if eid in bestF:
            cands.append((bestF[eid][1], bestF[eid][0], bestF[eid][2]))
        if eid in bestG:
            cands.append((bestG[eid][1], bestG[eid][0], bestG[eid][2]))"""
assert old2 in s, 'cands missing'
s = s.replace(old2, new2, 1)

s = s.replace("'E': len(bestE), 'F': len(bestF),", "'E': len(bestE), 'F': len(bestF), 'G': len(bestG),", 1)

open(p, 'w', encoding='utf-8').write(s)
print('phase G neighbour refinement added')
