"""Skill damage model (RMXP formula) for planning bursts."""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
DB = json.load(open(os.path.join(OUT, "database.json"), encoding="utf-8"))


def skill(sid):
    return DB["Skills"][sid]


def sp_cost(sid):
    s = skill(sid)
    return s.get("sp_cost") or 0


def damage(sid, stats, eid):
    """stats: dict with atk/str/dex/agi/int; returns expected damage (float)."""
    s = skill(sid)
    e = DB["Enemies"][eid]
    power = (s.get("power") or 0) + stats["atk"] * (s.get("atk_f") or 0) / 100.0
    if power > 0:
        power -= (e.get("pdef") or 0) * (s.get("pdef_f") or 0) / 200.0
        power -= (e.get("mdef") or 0) * (s.get("mdef_f") or 0) / 200.0
        power = max(power, 0)
    rate = 20.0
    rate += stats["str"] * (s.get("str_f") or 0) / 100.0
    rate += stats["dex"] * (s.get("dex_f") or 0) / 100.0
    rate += stats["agi"] * (s.get("agi_f") or 0) / 100.0
    rate += stats["int"] * (s.get("int_f") or 0) / 100.0
    dmg = power * rate / 20.0
    # battle uses /100 after element correction; neutral element ~ 100 -> /100 cancels
    return dmg


def burst_rounds(sid, stats, eid, enemy_hp, basic_dmg):
    """How many skill casts to kill, and total MP."""
    d = damage(sid, stats, eid)
    if d <= 0:
        return None
    casts = math.ceil(enemy_hp / d)
    return casts, casts * sp_cost(sid)


if __name__ == "__main__":
    stats = dict(atk=20, str=20, dex=10, agi=10, int=10)
    for sid in range(1, 12):
        s = skill(sid)
        if not s:
            continue
        print(sid, str(s.get("name"))[:14], "sp", sp_cost(sid),
              "dmg vs 荷依米", round(damage(sid, stats, 2), 1))
