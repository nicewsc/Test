p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

helper = '''def _skill_cost(sid):
    try:
        with open(os.path.join(HERE, 'out', 'skill_costs.json'), encoding='utf-8') as f:
            d = json.load(f)
        return int(d.get(str(sid)) or 0)
    except Exception:
        return 0


def skill_tag_label(tag):'''
assert 'def skill_tag_label(tag):' in s
s = s.replace('def skill_tag_label(tag):', helper, 1)

old = '''                return "槽%d %s" % (int(slot) + 1, nm)'''
new = '''                _c = _skill_cost(int(sid))
                _suffix = (" (%d蓝)" % _c) if _c else ""
                return "槽%d %s%s" % (int(slot) + 1, nm, _suffix)'''
assert old in s, 'k branch return missing'
s = s.replace(old, new, 1)

old2 = '''                        parts.append("槽%d %s" % (i + 1, nm))'''
new2 = '''                        _c = _skill_cost(sid)
                        _suffix = (" (%d蓝)" % _c) if _c else ""
                        parts.append("槽%d %s%s" % (i + 1, nm, _suffix))'''
assert old2 in s, 'c branch append missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('skill cost suffix added')
