import json, urllib.request

CRED = r"C:\Users\wsc\.dsh\.credentials.yaml"
key = None
for line in open(CRED, encoding="utf-8"):
    s = line.strip()
    if s.startswith("XAI_API_KEY:"):
        key = s.split(":", 1)[1].strip()
        break


def call(text, timeout=180):
    payload = {"model": "grok-4.7", "messages": [{"role": "user", "content": text}], "temperature": 0}
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        "https://api.x.ai/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8",
                 "Authorization": "Bearer " + key,
                 "User-Agent": "curl/8.5.0"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            d = json.loads(r.read().decode("utf-8"))
        return "OK bytes=%d reply=%s" % (len(body), d["choices"][0]["message"]["content"][:60].replace("\n", " "))
    except Exception as e:
        return "ERR bytes=%d %s %s" % (len(body), type(e).__name__, e)


for n in (1000, 8000, 30000, 70000):
    t = ("请只回复 OK。以下是填充文本：" + "中文测试" * (n // 12))[:n]
    print(n, call(t))
