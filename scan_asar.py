import sys, io

PATH = r"D:\DeepSeek Harness\resources\app.asar"
NEEDLES = [b"not allowed for this Session", b"allowedProviders", b"profileModelRoutes"]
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
                if found[n] <= 6:
                    a = max(0, i - 400)
                    b = min(len(data), i + 500)
                    ctx = data[a:b].decode("utf-8", "replace")
                    print("=" * 20, n.decode(), "at ~", off - len(prev) + i)
                    print(ctx.replace("\n", "\\n")[:1200])
                start = i + 1
        prev = data[-OVERLAP:]
        off += len(buf)

print("COUNTS", {k.decode(): v for k, v in found.items()})
