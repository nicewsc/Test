p = r"C:/Users/wsc/Documents/deepseek-harness/default-workspace/mota/plan_chapter.py"
s = open(p, encoding="utf-8").read()

start = s.index("                elif t in pot_pos:")
end = s.index("                prev_t = t")
s = s[:start] + s[end:]

# remove debug prints
s = s.replace('                    print("POTDBG", pos, add_p, before, st["hp"], flush=True)\n', "")
open(p, "w", encoding="utf-8").write(s)
print("removed walk potion handling")
