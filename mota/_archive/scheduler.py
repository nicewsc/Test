"""Global scheduler: pick the best target across maps by value/cost, travelling freely."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro
import rules

OUT = os.path.join(HERE, "out")
VALUE = {"红宝石": 3.0, "蓝宝石": 2.0, "生命上限": 1.5, "黄钥匙": 1.5, "蓝钥匙": 3.0}


class MapView:
    def __init__(self, mid, atk, dfn):
        self.mid = mid
        self.d = macro.load(mid)
        self.doors, self.door_color, self.mons, self.items, self.pots = macro.scan(self.d)
        self.entry = None
        for t in macro.GATES["transfers"]:
            if t["to"] == mid and t.get("to_at"):
                self.entry = tuple(t["to_at"])
                break
        self.pos = self.entry
        self.alive = dict(self.mons)

    def best_target(self, atk, dfn, hp, maxhp):
        cands = []
        for p, name in self.items.items():
            cost, path = self.cost_to(p, atk, dfn)
            if cost is None or cost >= hp:
                continue
            base = name.split(":")[0]
            val = VALUE.get(base, 1.0)
            cands.append((val / (cost + 1), p, name, cost, path, "item"))
        for p, v in self.pots.items():
            if hp > 0.45 * maxhp:
                continue
            cost, path = self.cost_to(p, atk, dfn)
            if cost is None or cost >= hp:
                continue
            cands.append((1.5 / (cost + 1), p, "血瓶+%d" % v, cost, path, "pot"))
        if not cands:
            return None
        cands.sort(key=lambda c: -c[0])
        return cands[0]

    def cost_to(self, target, atk, dfn, avoid_pots=True):
        ar, n = macro.path_arrows(self.mid, self.d, self.pos, target, self.doors, self.alive)
        opened = []
        if ar is None:
            ar, n = macro.path_arrows(self.mid, self.d, self.pos, target, set(), self.alive)
            if ar is None:
                return None, None
            opened = [p for p in self._seq(target) if p in self.doors]
        seq = self._seq(target)
        cost = 0
        for p in seq:
            if p in self.alive:
                cost += max(0, rules.damage(self.alive[p], atk, dfn))
        return cost, (ar, opened, seq)

    def _seq(self, target):
        ar, n, seq = macro.path_arrows_seq(self.mid, self.d, self.pos, target, self.doors, self.alive)
        if seq is None:
            ar, n, seq = macro.path_arrows_seq(self.mid, self.d, self.pos, target, set(), self.alive)
        return seq or []

    def take(self, target, kind, atk, dfn, hp, maxhp, keys):
        cost, path = self.cost_to(target, atk, dfn)
        if cost is None:
            return None
        ar, opened, seq = path
        for p in opened:
            c = self.door_color[p]
            keys[c] = keys.get(c, 0) - 1
            self.doors.discard(p)
        dmg = 0
        for p in seq:
            if p in self.alive:
                d = max(0, rules.damage(self.alive.pop(p), atk, dfn))
                dmg += d
        hp = hp - dmg
        self.pos = target
        if kind == "item":
            name = self.items.pop(target)
            base = name.split(":")[0]
            try:
                cnt = int(name.split(":")[1])
            except Exception:
                cnt = 1
            if base == "生命上限":
                maxhp += cnt
                hp = min(maxhp, hp + cnt)
            elif base in ("红宝石", "蓝宝石"):
                keys["_frag_" + ("atk" if base == "红宝石" else "dfn")] = \
                    keys.get("_frag_" + ("atk" if base == "红宝石" else "dfn"), 0) + cnt
                k = "_frag_" + ("atk" if base == "红宝石" else "dfn")
                while keys[k] >= 3:
                    keys[k] -= 3
                    if base == "红宝石":
                        atk += 1
                    else:
                        dfn += 1
            else:
                k = "黄" if base.startswith("黄") else "蓝"
                keys[k] = keys.get(k, 0) + cnt
            self.alive = {p: e for p, e in self.alive.items()}
            return {"hp": hp, "maxhp": maxhp, "atk": atk, "dfn": dfn,
                    "label": name, "cost": cost}
        else:
            v = self.pots.pop(target)
            hp = min(maxhp, hp + v)
            return {"hp": hp, "maxhp": maxhp, "atk": atk, "dfn": dfn,
                    "label": "血瓶+%d" % v, "cost": cost}


def main():
    maps = [7, 9, 10]
    views = {m: MapView(m, 2, 1) for m in maps}
    hp, maxhp, atk, dfn = 200, 200, 2, 1
    keys = {"黄": 5, "蓝": 1, "红": 0, "绿": 0}
    log = []
    for _ in range(60):
        best = None
        for m, v in views.items():
            c = v.best_target(atk, dfn, hp, maxhp)
            if c and (best is None or c[0] > best[0][0]):
                best = (c, m)
        if not best:
            break
        cand, m = best
        res = views[m].take(cand[1], cand[5], atk, dfn, hp, maxhp, keys)
        if not res:
            break
        hp, maxhp, atk, dfn = res["hp"], res["maxhp"], res["atk"], res["dfn"]
        log.append((m, res["label"], cand[1], res["cost"], hp, maxhp, atk, dfn))
    print("targets", len(log))
    for e in log:
        print("图%-3d %-12s %-8s 路费%-4d HP %d/%d 攻%d 防%d" % e)
    json.dump([list(e) for e in log], open(os.path.join(OUT, "scheduler_log.json"), "w",
              encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
