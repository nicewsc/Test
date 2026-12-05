"""Scan all maps/common events for Control Variables commands touching variable 159."""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rmarshal as rm

GAME = r"C:\Users\wsc\Desktop\永不复苏2.0正式版"
TARGET = 159


def walk_commands(cmds, path, out):
    for c in cmds:
        code = c.attrs.get("code")
        params = c.attrs.get("parameters") or []
        if code == 122 and params:
            # [start_id, end_id, operation, operand_type, operand]
            if len(params) >= 5:
                a, b, op, otype, val = params[:5]
                if a <= TARGET <= b:
                    out.append((path, op, otype, val))


def scan_map(path, out):
    data = rm.load(path)
    evs = data.attrs.get("events")
    if not evs:
        return
    items = evs.items() if isinstance(evs, dict) else list(enumerate(evs.data))
    for idx, ev in items:
        if not ev:
            continue
        pages = ev.attrs.get("pages") or []
        name = ""
        try:
            name = str(ev.attrs.get("name"))
        except Exception:
            pass
        for p in pages:
            cmds = p.attrs.get("list") or []
            walk_commands(cmds, (os.path.basename(path), idx, name), out)


def scan_common(path, out):
    data = rm.load(path)
    for i, ev in enumerate(data):
        if not ev:
            continue
        cmds = ev.attrs.get("list") or []
        walk_commands(cmds, ("CommonEvents", i, str(ev.attrs.get("name"))), out)


def main():
    out = []
    for f in sorted(glob.glob(os.path.join(GAME, "Data", "Map[0-9]*.rxdata"))):
        try:
            scan_map(f, out)
        except Exception:
            pass
    ce = os.path.join(GAME, "Data", "CommonEvents.rxdata")
    if os.path.exists(ce):
        try:
            scan_common(ce, out)
        except Exception:
            pass
    for row in out:
        op = row[1]
        val = row[3] if len(row) > 3 else "?"
        print(row[0], "op", op, "operand", row[2], "value", val)


if __name__ == "__main__":
    main()
