"""Recompute HP in a saved route from a given start value, and sanity-check it."""
import re
import sys
import os

ROUTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "routes")


def fix_md(path, start_hp, maxhp):
    lines = open(path, encoding="utf-8").read().splitlines()
    hp = start_hp
    out = []
    problems = []
    for line in lines:
        m = re.match(r"- (.{1,18}?)\s{2,}(\(\d+, \d+\))\s*(\S*)\s+(HP.*)$", line)
        if not m:
            out.append(line)
            continue
        label, pos, ar, old = m.group(1).strip(), m.group(2), m.group(3), m.group(4)
        before = hp
        mpot = re.search(r"血瓶\+(\d+)", label)
        mbat = re.search(r"战斗.*?-(\d+)", label)
        if mpot:
            hp = min(maxhp, hp + int(mpot.group(1)))
        elif mbat:
            hp = hp - int(mbat.group(1))
            if hp <= 0:
                problems.append((label, before))
        hp_txt = "HP→%d" % hp if hp == before else "HP %d→%d" % (before, hp)
        out.append("- %-18s %-8s %-20s %s" % (label, pos, ar, hp_txt))
    open(path, "w", encoding="utf-8").write("\n".join(out))
    return hp, problems


def fix_html(path, start_hp, maxhp):
    html = open(path, encoding="utf-8").read()
    rows = re.findall(r"<tr><td style='color:[^']*'>(.*?)</td><td class='ar'>(.*?)</td><td class='hp'>(.*?)</td></tr>", html)
    hp = start_hp
    problems = []
    new_rows = []
    for label, ar, _old in rows:
        before = hp
        mpot = re.search(r"血瓶\+(\d+)", label)
        mbat = re.search(r"战斗.*?-(\d+)", label)
        if mpot:
            hp = min(maxhp, hp + int(mpot.group(1)))
        elif mbat:
            hp = hp - int(mbat.group(1))
            if hp <= 0:
                problems.append((label, before))
        hp_txt = "→ %d" % hp if hp == before else "%d → %d" % (before, hp)
        new_rows.append((label, ar, hp_txt))
    html = re.sub(r"<tr><td style='color:([^']*)'>(.*?)</td><td class='ar'>(.*?)</td><td class='hp'>.*?</td></tr>",
                  lambda m: "<tr><td style='color:%s'>%s</td><td class='ar'>%s</td><td class='hp'>%s</td></tr>"
                  % (m.group(1), m.group(2), m.group(3), ""),
                  html)
    it = iter(new_rows)
    def repl(m):
        try:
            label, ar, hp_txt = next(it)
        except StopIteration:
            return m.group(0)
        return "<tr><td style='color:%s'>%s</td><td class='ar'>%s</td><td class='hp'>%s</td></tr>" % (
            m.group(1), label, ar, hp_txt)
    html = re.sub(r"<tr><td style='color:([^']*)'>(.*?)</td><td class='ar'>(.*?)</td><td class='hp'>.*?</td></tr>",
                  repl, html)
    open(path, "w", encoding="utf-8").write(html)
    return hp, problems


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "9-9"
    start = int(sys.argv[2]) if len(sys.argv) > 2 else 83
    cap = int(sys.argv[3]) if len(sys.argv) > 3 else 220
    md = os.path.join(ROUTES, "route_%s.md" % tag)
    ht = os.path.join(ROUTES, "route_%s.html" % tag)
    end, prob = fix_md(md, start, cap)
    if os.path.exists(ht):
        fix_html(ht, start, cap)
    print("end hp", end)
    for p in prob:
        print("DEATH", p)
