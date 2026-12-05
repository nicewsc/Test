"""Extract skill-id -> Chinese description comments from the monster skill scripts."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
SCRIPTS = os.path.join(OUT, "scripts")

PAT = re.compile(r"(?:have_skill\([^,]+,\s*(\d+)\)|@eskill\[[^\]]+\]\[(\d+)\])")

def main():
    desc = {}
    files = [f for f in os.listdir(SCRIPTS) if f.endswith(".rb")]
    for fn in files:
        path = os.path.join(SCRIPTS, fn)
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
        for i, line in enumerate(lines):
            for m in PAT.finditer(line):
                sid = m.group(1) or m.group(2)
                if not sid:
                    continue
                sid = int(sid)
                text = ""
                # trailing comment
                if "#" in line:
                    text = line.split("#", 1)[1].strip()
                if not text and i > 0 and lines[i - 1].strip().startswith("#"):
                    text = lines[i - 1].strip().lstrip("#").strip()
                if text:
                    desc.setdefault(sid, set()).add(text)
    out = {str(k): sorted(v) for k, v in desc.items()}
    json.dump(out, open(os.path.join(OUT, "skill_descriptions.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("skills with descriptions", len(out))
    for k in list(out)[:10]:
        print(k, out[k][:2])


if __name__ == "__main__":
    main()
