import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\live.py'
s = open(p, encoding='utf-8').read()

old = '''        if tag[0] == "k" and "_" in tag:
            slot, sid = tag[1:].split("_", 1)
            nm = PLAYER_SKILL_NAMES.get(int(sid), "")
            if nm:
                return "槽%d %s" % (int(slot) + 1, nm)
    except (ValueError, IndexError):
        return ""'''
new = '''        if tag[0] == "k" and "_" in tag:
            slot, sid = tag[1:].split("_", 1)
            nm = PLAYER_SKILL_NAMES.get(int(sid), "")
            if nm:
                return "槽%d %s" % (int(slot) + 1, nm)
        if tag[0] == "c":
            arr = [int(x) for x in tag[1:].split(",") if x not in ("", "-1")]
            parts = []
            for i, sid in enumerate(arr):
                if sid and sid > 0:
                    nm = PLAYER_SKILL_NAMES.get(sid, "")
                    if nm:
                        parts.append("槽%d %s" % (i + 1, nm))
            return "、".join(parts)
    except (ValueError, IndexError):
        return ""'''
assert old in s, 'skill tag block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('c tag label supported')
