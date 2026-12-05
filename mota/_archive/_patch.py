import re

p = r"C:/Users/wsc/Documents/deepseek-harness/default-workspace/mota/plan_chapter.py"
s = open(p, encoding="utf-8").read()

# cands carries the walked tile sequence
s = s.replace(
    "cands.append((score, name, pos, kind, ar, crossed, opened, goal))",
    "cands.append((score, name, pos, kind, ar, crossed, opened, goal, seq))",
)
s = s.replace(
    "ar, crossed, cost, opened, goal = r",
    "ar, crossed, cost, opened, goal, seq = r",
)
s = s.replace(
    "score, name, pos, kind, ar, crossed, opened, goal = cands[0]",
    "score, name, pos, kind, ar, crossed, opened, goal, seq = cands[0]",
)

start = s.index('            hp0 = st["hp"]')
end = s.index('            cur = goal', start)
new = '''            hp0 = st["hp"]
            prev_t = cur
            seg = ""
            target_before = None

            def arrow_between(a, b):
                for _k, (_dx, _dy, _arr) in route2.DIRS.items():
                    if (a[0] + _dx, a[1] + _dy) == b:
                        return _arr
                return ""

            for t in seq:
                arr = arrow_between(prev_t, t)
                if not arr:
                    continue
                seg += arr
                if t in alive:
                    if t == pos and kind == "mon":
                        target_before = st["hp"]
                    else:
                        if seg:
                            log.append(("移动", t, seg, st["hp"]))
                            seg = ""
                        before = st["hp"]
                        dm = alive.pop(t)
                        st["hp"] = min(st["maxhp"], st["hp"] - dm)
                        eid = eid_at.get(t)
                        if eid is not None:
                            st["gold"] += DB["Enemies"][eid].get("gold") or 0
                            log.append(("战斗 " + str(DB["Enemies"][eid].get("name", eid)).split(":")[0]
                                        + " -%d" % dm, t, "", before, st["hp"]))
                elif t in pot_pos:
                    add_w, need_w = pot_pos[t]
                    if t != pos and potion_usable(add_w, st["hp"], st["maxhp"], need_w):
                        if seg:
                            log.append(("移动", t, seg, st["hp"]))
                            seg = ""
                        pot_pos.pop(t)
                        before = st["hp"]
                        st["hp"] = min(st["maxhp"], st["hp"] + add_w)
                        if before < st["maxhp"]:
                            log.append(("血瓶+%d" % add_w, t, "", before, st["hp"]))
                        pots[:] = [it for it in pots if it[1] != t]
                prev_t = t
            if seg:
                log.append(("移动", goal, seg, st["hp"]))
            if kind == "mon":
                dm = alive.pop(pos, 0)
                before = target_before if target_before is not None else st["hp"]
                st["hp"] = min(st["maxhp"], st["hp"] - dm)
                eid = eid_at.get(pos)
                if eid is not None:
                    st["gold"] += DB["Enemies"][eid].get("gold") or 0
                log.append((name, pos, "", before, st["hp"]))
            elif kind == "pot":
                add_p, need_p = pot_pos.pop(pos, (0, 0))
                if add_p and potion_usable(add_p, st["hp"], st["maxhp"], need_p):
                    before = st["hp"]
                    st["hp"] = min(st["maxhp"], st["hp"] + add_p)
                    log.append((name, pos, "", before, st["hp"]))
                pots[:] = [it for it in pots if it[1] != pos]
            else:
                log.append((name, pos, "", st["hp"]))
'''
s = s[:start] + new + s[end:]
open(p, "w", encoding="utf-8").write(s)
print("patched")
