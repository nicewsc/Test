import json, os, sys, urllib.request

CRED = os.path.expanduser(r"~\.dsh\.credentials.yaml")
CODE = r"mota\panel\gear_calc.py"
OUT = r"grok_read_test_out.json"

key = None
for line in open(CRED, encoding="utf-8"):
    s = line.strip()
    if s.startswith("XAI_API_KEY:"):
        key = s.split(":", 1)[1].strip()
        break

src = open(CODE, encoding="utf-8").read()

questions = """你是资深代码审查者。下面给你一个 Python 文件的完整源码（mota/panel/gear_calc.py，游戏战斗计算器的搜索与调度层）。请只做只读分析，不要改代码。

请回答这 10 个问题，每个答案都必须引用具体行号或函数名；不确定就写「不确定」。

1. 章节装备池（chapter_pools.json）在哪几行生效？过滤规则是什么？对 slots 有什么副作用？
2. 第三章（map>124）的流派过滤有哪三种情况？每种情况分别封禁哪一类装备？当前在穿的装备会被封禁吗？
3. slots>=5 时判断「组合数是否超过 1500」用的是什么公式？这个公式统计的是「可重复组合」还是「子集」？两者在什么情况下会不一致？
4. 当第 3 题的组合数超过 1500 时，池子会被收敛成什么？给出保留集合的精确定义（worn / unknown / budget）。
5. 枚举有两个分支（total<=1500 与 total>1500）。分别说明各自怎么生成候选、爆炸分支最终截断到多少条。
6. 首格锁定（lock_first）在哪一行生效？它对 slots==2 和对 slots>=3 的行为有什么不同？
7. 「装备够用时不允许空格推荐」这条规则的触发条件是什么？如果候选里没有满格的组合会怎样？
8. 为什么函数最后要把当前配装放到 combos[0]？这个顺序在后续代码里被谁依赖？
9. conflict_ok（互斥装备过滤）在哪些位置被调用？只列文件内的位置。
10. 通读全文后，指出你认为最值得怀疑的一处逻辑（可能的不一致、边界条件、或注释与实现不符），说明理由和它可能造成的影响。

输出格式：每条用「Q编号:」开头，简洁中文，不要复述问题。"""

payload = {
    "model": "grok-4.7",
    "messages": [
        {"role": "system", "content": "你是严谨的代码审查者，只做只读分析，答案必须有代码依据。"},
        {"role": "user", "content": questions},
        {"role": "user", "content": "源码（gear_calc.py，共 %d 行）：\n" % src.count("\n") + src},
    ],
    "temperature": 0.1,
    "max_tokens": 4000,
}
body = json.dumps(payload).encode("utf-8")
print("payload bytes", len(body))

last = None
for attempt in range(3):
    req = urllib.request.Request(
        "https://api.x.ai/v1/chat/completions",
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8",
                 "Authorization": "Bearer " + key,
                 "User-Agent": "curl/8.5.0"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            data = json.loads(r.read().decode("utf-8"))
        text = data["choices"][0]["message"]["content"]
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump({"model": data.get("model"), "usage": data.get("usage"), "answer": text}, f, ensure_ascii=False, indent=2)
        print("OK attempt", attempt, "chars", len(text), "usage", json.dumps(data.get("usage")))
        sys.exit(0)
    except Exception as e:
        last = e
        print("attempt", attempt, "err", type(e).__name__, e)
        try:
            print("body:", e.read().decode("utf-8")[:300])
        except Exception:
            pass

print("FAILED", last)
