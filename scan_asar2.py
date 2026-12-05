import re

PATH = r"D:\DeepSeek Harness\resources\app.asar"
NEEDLES = [b"modelSelection", b"model-selection", b"routes: [", b"allowedModels"]
found = {n: 0 for n in NEEDLES}
CHUNK = 8 * 1024 * 1024
OVERLAP = 4096

with open(PATH, "rb") as f:
    prev = b""
    off = 0
    while True:
        buf = f.read(CHUNK)
        if not buf:
            break
        data = prev + buf
        for n in NEEDLES:
            start = 0
            while True:
                i = data.find(n, start)
                if i < 0:
                    break
                found[n] += 1
                if found[n] <= 4:
                    a = max(0, i - 300)
                    b = min(len(data), i + 400)
                    print("=" * 15, n.decode(), "at ~", off - len(prev) + i)
                    print(data[a:b].decode("utf-8", "replace").replace("\n", "\\n")[:900])
                start = i + 1
        prev = data[-OVERLAP:]
        off += len(buf)

print("COUNTS", {k.decode(): v for k, v in found.items()})
