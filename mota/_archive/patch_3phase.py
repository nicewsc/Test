p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

fn = '''
def _three_phase(st, events, cur, slots, quiet=True):
    """装备 → 技能 → 再装备（带最优技能），取三者最优。"""
    black = load_blacklist()
    skills = active_skills(st)
    slot_tags = []
    for sid in skills:
        slot_tags.append('s%d' % sid)
        for slot in range(10):
            slot_tags.append('k%d_%d' % (slot, sid))

    def combos_for(eid, evid):
        keep = [c for c in combos if True]  # placeholder, replaced below
        return keep

    slots_n = slots
    base_combos = None

    import calc_server

    def ask(lines, timeout=25.0):
        seq = 'SEQ %d' % time.time_ns()
        if os.path.exists(RESP):
            os.remove(RESP)
        with open(REQ, 'w', encoding='ascii') as f:
            f.write(seq + '\\n' + '\\n'.join(lines))
        calc_server.ensure()
        t0 = time.time()
        while time.time() - t0 < timeout:
            if os.path.exists(RESP):
                break
            try:
                if calc_server.beat_age() > 40.0:
                    return []
            except Exception:
                pass
            time.sleep(0.05)
        if not os.path.exists(RESP):
            return []
        out = []
        try:
            with open(RESP, encoding='utf-8', errors='replace') as f:
                for line in f:
                    parts = line.strip().split('|')
                    if len(parts) < 4:
                        continue
                    try:
                        eid = int(parts[0])
                        ids = [int(x) for x in parts[2].split(',') if x != '']
                        dmg = int(parts[3])
                    except ValueError:
                        continue
                    tag = parts[4] if len(parts) > 4 else ''
                    out.append((eid, tag, ids, dmg))
        except OSError:
            return []
        return out

    # 候选装备
    slots, cur, combos_all = build_combos(st)

    def equip_candidates(eid, evid):
        keep = [c for c in combos_all
                if _combo_ok(st, eid, c, cur)
                and ('%d|%d|%s' % (eid, evid, ','.join(str(x) for x in c))) not in black]
        return keep or [cur]

    # 阶段 A：装备（当前技能）
    lines = []
    for eid, evid in events:
        payload = ';'.join(','.join(str(x) for x in c) for c in equip_candidates(eid, evid))
        lines.append('%d|%s|%d|%d' % (eid, payload, slots, evid))
    resA = ask(lines, 30.0)
    base = {}
    bestA = {}
    for eid, tag, ids, dmg in resA:
        if dmg == -1:
            continue
        if ids[:slots] == cur[:slots]:
            base[eid] = dmg
        if eid not in bestA or dmg < bestA[eid][1]:
            bestA[eid] = (ids, dmg)

    # 阶段 B：技能（当前装备），只看会受伤的怪
    hurt = [e for e in events if bestA.get(e[0], 0) > 0 and slot_tags]
    bestB = {}
    if hurt and slot_tags:
        lines = []
        for eid, evid in hurt:
            payload = ','.join(str(x) for x in cur)
            for tag in slot_tags:
                lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag))
        for eid, tag, ids, dmg in ask(lines, 30.0):
            if dmg == -1 or not tag:
                continue
            if eid not in bestB or dmg < bestB[eid][1]:
                bestB[eid] = (tag, dmg)

    # 阶段 C：带最优技能再枚举装备
    bestC = {}
    if bestB:
        lines = []
        for eid, evid in events:
            tag = bestB.get(eid)
            if not tag:
                continue
            payload = ';'.join(','.join(str(x) for x in c) for c in equip_candidates(eid, evid))
            lines.append('%d|%s|%d|%d|%s' % (eid, payload, slots, evid, tag[0]))
        if lines:
            for eid, tag, ids, dmg in ask(lines, 35.0):
                if dmg == -1:
                    continue
                if eid not in bestC or dmg < bestC[eid][1]:
                    bestC[eid] = (ids, dmg, tag)

    rows = []
    for eid, evid in events:
        cands = []
        if eid in bestA:
            cands.append((bestA[eid][1], bestA[eid][0], ''))
        if eid in bestB:
            cands.append((bestB[eid][1], cur, bestB[eid][0]))
        if eid in bestC:
            cands.append((bestC[eid][1], bestC[eid][0], bestC[eid][2]))
        if not cands:
            continue
        dmg, ids, tag = min(cands, key=lambda x: x[0])
        rows.append((eid, base.get(eid, dmg), ids, dmg, tag))

    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\\n'.join('%d|%d|%s|%d%s' % (e, b, ','.join(str(x) for x in i2), d2,
                                              ('|' + t2) if t2 else '')
                          for e, b, i2, d2, t2 in rows))
    try:
        hist_path = os.path.join(HERE, 'out', 'gear_history.json')
        hist = {}
        if os.path.exists(hist_path):
            with open(hist_path, encoding='utf-8') as hf:
                hist = json.load(hf) or {}
        for eid, base2, ids, dmg, tag in rows:
            hist[str(eid)] = [ids, dmg]
        with open(hist_path, 'w', encoding='utf-8') as hf:
            json.dump(hist, hf, ensure_ascii=False)
    except Exception:
        pass
    return [(e, b, i2, d2) for e, b, i2, d2, _t in rows]

'''
anchor = 'def _refresh_locked('
assert anchor in s
s = s.replace(anchor, fn + '\n' + anchor, 1)

# 在快速路径之后调用三阶段
old = """    black = load_blacklist()"""
new = """    return _three_phase(st, events, cur, slots, quiet)

    black = load_blacklist()"""
assert old in s, 'black anchor missing'
s = s.replace(old, new, 1)

open(p, 'w', encoding='utf-8').write(s)
print('three-phase pipeline added')
