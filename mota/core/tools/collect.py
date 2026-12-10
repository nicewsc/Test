"""离线批量采集（core 版）：直接调 `process_request`，不走 calc_req/calc_resp。

和 panel 的 `collect.py` 等价，但：
  · 不依赖 calc_server / 协议往返（直接 import 计算核心）
  · 输出仍是 `mota/panel/out/train.jsonl`（JSON lines，字段和 panel 的
    `gear_calc._log_sample` 完全一致），panel 的模型拟合不用改

用法：
    python -m mota.core.tools.collect
    python -m mota.core.tools.collect 3000      # 指定上限
"""
from __future__ import annotations

import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)

from mota.core.calc_service import process_request          # noqa: E402
from mota.core.enemy_property import attr_of                # noqa: E402
from mota.core.game_actor import GameActor                  # noqa: E402
from mota.core.optimizer import actor_view                  # noqa: E402
from mota.core.state import State                           # noqa: E402

IO = os.environ.get("DSH_IO_DIR") or os.path.join(
    r"C:\Users\wsc\Desktop\MagicTower", "helper", "io")
GAME = os.path.dirname(os.path.dirname(IO))                 # 游戏根目录
TRAIN = os.path.join(ROOT, "mota", "panel", "out", "train.jsonl")

MAX_DEFAULT = 800
MAX_TRAIN_BYTES = 8 * 1024 * 1024


def _invalid(v: int) -> bool:
    return v == -1 or v == -2


def _log_sample(fh, st, eid: int, ids: list[int], tag: str, dmg: int) -> None:
    """和 panel 的 `gear_calc._log_sample` 同格式。"""
    if _invalid(dmg) or dmg >= 9999999999999:
        return
    row = {
        "eid": int(eid),
        "ids": [int(x) for x in ids],
        "tag": tag or "",
        "dmg": int(dmg),
        "lv": int(float(st.get("level") or 0)),
        "atk": int(float(st.get("atk") or 0)),
        "dfn": int(float(st.get("dfn") or 0)),
        "mdef": int(float(st.get("mdef") or 0)),
        "maxhp": int(float(st.get("maxhp") or 0)),
        "sp": int(float(st.get("sp") or 0)),
    }
    fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    limit = int(args[0]) if args else MAX_DEFAULT

    state_path = os.path.join(GAME, "dsh_state.json")
    world_path = os.path.join(IO, "dsh_world.bin")
    if not os.path.exists(state_path):
        print("找不到 dsh_state.json（游戏没在跑？）：%s" % state_path)
        return 1
    with open(state_path, encoding="utf-8") as f:
        st = json.load(f)
    state = State.from_world(world_path)

    monsters = []
    for evid in sorted(state.map_events, key=lambda x: int(x)):
        label = state.event_name(int(evid))
        if not label.startswith("怪物"):
            continue
        digits = "".join(ch for ch in label[2:] if ch.isdigit())
        if digits:
            monsters.append((int(digits), int(evid)))
    if not monsters:
        print("当前地图没有怪物")
        return 1

    slots = int(st.get("slots") or 2)
    cur = [int(x) if x else 0 for x in (st.get("equips") or [])][:slots]
    while len(cur) < slots:
        cur.append(0)
    owned = list(st.get("weapons") or []) + list(st.get("armors") or []) \
        + [g for g in cur if g]
    items = [0] + sorted(set(int(g) for g in owned))

    combos = [cur[:]]
    for slot in range(slots):
        for g in items:
            if g == cur[slot]:
                continue
            c = cur[:]
            c[slot] = g
            if c not in combos:
                combos.append(c)
    combos = combos[:60]
    rnd = random.Random(20251122)
    for _ in range(160):
        c = [rnd.choice(items) for _ in range(slots)]
        if c not in combos:
            combos.append(c)

    # 技能 tag：当前装备下玩家可用的主动技能（k<slot>_<sid>）
    actives = []
    try:
        actor = GameActor(state, equips=cur)
        for sid in (actor.skills or []):
            if attr_of(state.skill(int(sid)), "occasion", None) in (0, None):
                actives.append(int(sid))
    except Exception:                                        # noqa: BLE001
        actives = []
    tags = [""]
    for sid in actives[:12]:
        for slot in range(2):
            tags.append("k%d_%d" % (slot, sid))

    jobs = []
    for eid, evid in monsters:
        for arr in combos:
            jobs.append((eid, arr, evid, ""))
    for eid, evid in monsters:
        for tg in tags[1:]:
            jobs.append((eid, combos[0], evid, tg))
    if len(jobs) > limit:
        jobs = jobs[:limit]

    print("计划采集 %d 条（怪物 %d 只，装备组合 %d 组，技能 tag %d 个）"
          % (len(jobs), len(monsters), len(combos), len(tags) - 1))

    if os.path.exists(TRAIN) and os.path.getsize(TRAIN) > MAX_TRAIN_BYTES:
        print("train.jsonl 已超过 8MB，跳过（和 panel 的 _log_sample 一致）")
        return 0

    done = 0
    t0 = time.time()
    with open(TRAIN, "a", encoding="utf-8") as fh:
        for eid, arr, evid, tg in jobs:
            line = "%d|%s|%d|%d" % (eid, ",".join(str(x) for x in arr),
                                    slots, evid)
            if tg:
                line += "|" + tg
            row = process_request(state, line)
            if not row:
                continue
            parts = row.split("|")
            if len(parts) < 4:
                continue
            try:
                dmg = int(float(parts[3]))
                ids = [int(x) for x in parts[2].split(",") if x]
            except ValueError:
                continue
            _log_sample(fh, st, eid, ids, tg, dmg)
            done += 1
            if done % 40 == 0:
                print("已采集 %d / %d" % (done, len(jobs)), flush=True)
    print("完成，共 %d 条，耗时 %.1f 秒" % (done, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
