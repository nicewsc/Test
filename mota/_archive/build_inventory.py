"""Build a full inventory of the game database and scripts."""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import macro
import rmarshal as rm

GAME = r"C:\Users\wsc\Desktop\永不复苏2.0正式版"
OUT = os.path.join(HERE, "out", "inventory.md")
SCRIPTS = os.path.join(HERE, "out", "scripts")


def main():
    lines = ["# 游戏内容清单", ""]
    db = macro.DB
    lines.append("## 数据库表")
    lines.append("")
    lines.append("| 表 | 条数 | 非空 |")
    lines.append("|---|---|---|")
    for key, rows in db.items():
        if isinstance(rows, list):
            lines.append("| %s | %d | %d |" % (key, len(rows), sum(1 for r in rows if r)))
    lines.append("")

    # enemies overview
    en = db.get("Enemies") or []
    mono = sum(1 for e in en if e and e.get("maxhp"))
    lines.append("## 怪物")
    lines.append("")
    lines.append("- 怪物条目：%d" % len(en))
    lines.append("- 有生命值的：%d" % mono)
    overridden = 0
    try:
        import re
        t = open(os.path.join(SCRIPTS, "1212556_怪物属性拓展.rb"), encoding="utf-8", errors="replace").read()
        overridden = len(re.findall(r"^\s*set\(", t, re.M))
    except Exception:
        pass
    lines.append("- 被脚本覆盖属性的：约 %d" % overridden)
    lines.append("")

    # common events
    lines.append("## 公共事件")
    lines.append("")
    ce = rm.load(os.path.join(GAME, "Data", "CommonEvents.rxdata"))
    lines.append("| ID | 名称 | 命令数 |")
    lines.append("|---|---|---|")
    for i, e in enumerate(ce):
        if not e:
            continue
        lines.append("| %d | %s | %d |" % (i, str(e.attrs.get("name")), len(e.attrs.get("list") or [])))
    lines.append("")

    # scripts
    lines.append("## 脚本")
    lines.append("")
    lines.append("| 大小 | 名称 |")
    lines.append("|---|---|")
    fs = [(os.path.getsize(os.path.join(SCRIPTS, f)), f) for f in os.listdir(SCRIPTS)]
    for size, f in sorted(fs, reverse=True)[:60]:
        lines.append("| %d | %s |" % (size, f))
    lines.append("")
    lines.append("共 %d 个脚本。" % len(fs))
    lines.append("")

    open(OUT, "w", encoding="utf-8").write("\n".join(lines))
    print("written", OUT, "lines", len(lines))


if __name__ == "__main__":
    main()
