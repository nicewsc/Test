import json, urllib.request, sys

CRED = r"C:\Users\wsc\.dsh\.credentials.yaml"
key = None
for line in open(CRED, encoding="utf-8"):
    s = line.strip()
    if s.startswith("XAI_API_KEY:"):
        key = s.split(":", 1)[1].strip()
        break

payload = {"model": "grok-4.7", "messages": [{"role": "user", "content": "reply with the single word: pong"}], "temperature": 0}
body = json.dumps(payload).encode()
req = urllib.request.Request("https://api.x.ai/v1/chat/completions", data=body,
                             headers={"Content-Type": "application/json", "Authorization": "Bearer " + key,
                                      "User-Agent": "curl/8.5.0"}, method="POST")
try:
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.loads(r.read().decode())
    print("OK", d["choices"][0]["message"]["content"])
except Exception as e:
    print("ERR", type(e).__name__, e)
    try:
        print(e.read().decode()[:500])
    except Exception:
        pass
