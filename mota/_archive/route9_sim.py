"""Map 9 route built on the single simulator (drink first, then max HP)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim

OUT = os.path.join(HERE, "out")
ROUTES = os.path.join(OUT, "routes")


def main():
    s = sim.MapSim(9, hp=83, maxhp=220, atk=3, dfn=2, keys={"黄": 7, "蓝": 1, "红": 0, "绿": 0})
    s.cur = (7, 14)
    s.move_to((6, 13), label="血瓶+50")
    s.move_to((14, 4), label="开门(黄)", allow_open=True)
    s.drink_if_useful(max_steps=4)
    s.move_to((14, 1), label="生命上限:20")
    s.move_to((10, 11), label="开门(黄)", allow_open=True)
    s.move_to((9, 13), label="红宝石:1")
    s.drink_if_useful(max_steps=4)
    s.move_to((13, 13), label="红宝石:1")
    s.drink_if_useful(max_steps=4)
    s.move_to((18, 1), label="红宝石:1")
    s.move_to((17, 2), label="血瓶+50")
    s.move_to((17, 0), label="出口→图10")
    md = s.to_md()
    os.makedirs(ROUTES, exist_ok=True)
    open(os.path.join(ROUTES, "route_9-9.md"), "w", encoding="utf-8").write(md)
    print(md)
    print("hp", s.hp, "/", s.maxhp, "atk", s.atk, "dfn", s.dfn)


if __name__ == "__main__":
    main()
