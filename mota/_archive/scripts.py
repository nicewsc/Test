"""Extract RGSS scripts and search them for switch setters."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rmarshal as rm

DATA = r"C:\Users\wsc\Desktop\永不复苏2.0正式版\Data"
OUT = os.path.join(HERE, "out")
SCRIPTS = os.path.join(OUT, "scripts")


def main():
    os.makedirs(SCRIPTS, exist_ok=True)
    arr = rm.load(os.path.join(DATA, "Scripts.rxdata"))
    index = []
    for i, s in enumerate(arr):
        if not s:
            continue
        if isinstance(s, list):
            sid, name, code = s[0], s[1], s[2]
        else:
            a = s.attrs
            sid, name, code = a.get("id"), a.get("name"), a.get("code")
        name = str(name) if isinstance(name, bytes) else str(name)
        raw = getattr(code, "raw", None)
        if raw:
            import zlib as _z
            try:
                raw = _z.decompress(raw)
            except Exception:
                pass
            try:
                code = raw.decode("utf-8")
            except UnicodeDecodeError:
                code = raw.decode("gbk", "replace")
        fn = os.path.join(SCRIPTS, "%d_%s.rb" % (sid, re.sub(r'[\\/:*?"<>|]', "_", name)[:40]))
        with open(fn, "w", encoding="utf-8") as f:
            f.write(code)
        index.append({"id": sid, "name": name, "file": os.path.basename(fn)})
    json.dump(index, open(os.path.join(OUT, "scripts.json"), "w", encoding="utf-8"),
              ensure_ascii=False)
    print("scripts", len(index))


if __name__ == "__main__":
    main()
