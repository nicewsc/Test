p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 1) 技能槽默认 12
s = s.replace("os.environ.get('DSH_SKILL_SLOTS', '2')",
              "os.environ.get('DSH_SKILL_SLOTS', '12')")

# 2) 槽位枚举上限 12
s = s.replace("for slot in range(min(_max_slot, 10)):",
              "for slot in range(min(_max_slot, 12)):")

# 3) F 阶段数组与配对范围都按 12
s = s.replace("""            for i in range(max(1, min(_sk, 10))):
                for j in range(i + 1, max(1, min(_sk, 10))):""",
              """            for i in range(max(1, min(_sk, 12))):
                for j in range(i + 1, max(1, min(_sk, 12))):""")
s = s.replace("                    arr = [-1] * 10", "                    arr = [-1] * 12")

open(p, 'w', encoding='utf-8').write(s)
print('skill slots restored to 12')
