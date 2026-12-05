p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

old = """                    tag = parts[4] if len(parts) > 4 else ''
                    out.append((eid, tag, ids, dmg))"""
new = """                    tag = parts[4] if len(parts) > 4 else ''
                    out.append((eid, tag, ids, dmg))
                    try:
                        _log_sample(st, eid, ids, tag, dmg)
                    except Exception:
                        pass"""
assert old in s, 'response parse block missing'
s = s.replace(old, new, 1)

helper = '''
TRAIN = os.path.join(HERE, 'out', 'train.jsonl')


def _log_sample(st, eid, ids, tag, dmg):
    """记录一条精确模拟样本，供公式层拟合使用。"""
    try:
        if dmg == -1 or dmg >= 9999999999999:
            return
        if os.path.exists(TRAIN) and os.path.getsize(TRAIN) > 8 * 1024 * 1024:
            return
        row = {
            'eid': int(eid),
            'ids': [int(x) for x in ids],
            'tag': tag or '',
            'dmg': int(dmg),
            'lv': int(float(st.get('level') or 0)),
            'atk': int(float(st.get('atk') or 0)),
            'dfn': int(float(st.get('dfn') or 0)),
            'mdef': int(float(st.get('mdef') or 0)),
            'maxhp': int(float(st.get('maxhp') or 0)),
            'sp': int(float(st.get('sp') or 0)),
        }
        with open(TRAIN, 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\\n')
    except (TypeError, ValueError, OSError):
        pass

'''
anchor = 'def _ctx_sig('
assert anchor in s
s = s.replace(anchor, helper + '\n' + anchor, 1)

open(p, 'w', encoding='utf-8').write(s)
print('sample logging added')
