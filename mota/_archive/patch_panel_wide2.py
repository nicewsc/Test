import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
A = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'

# 1) 注入脚本：分隔线拉长 + G 行布局加宽
p = os.path.join(A, 'inject_state5.py')
s = open(p, encoding='utf-8').read()
s = s.replace("      while xx < 290", "      while xx < 392", 1)
s = s.replace("b.draw_text(4, y, 150, 18, parts[2].to_s)",
              "b.draw_text(4, y, 250, 18, parts[2].to_s)", 1)
s = s.replace("b.draw_text(154, y, 56, 18, parts[3].to_s, 2)",
              "b.draw_text(254, y, 56, 18, parts[3].to_s, 2)", 1)
s = s.replace("b.draw_text(214, y, 56, 18, parts[4].to_s)",
              "b.draw_text(320, y, 56, 18, parts[4].to_s)", 1)
open(p, 'w', encoding='utf-8').write(s)
print('injector: separator + G layout')

# 2) live：恢复「最优（锁定）」，装备间两个空格
p2 = os.path.join(P, 'live.py')
s = open(p2, encoding='utf-8').read()
old = '''    _label = " ".join(parts5)
    _locked = False
    try:
        _locked = os.path.exists(os.path.join(IO, "lock_first.flag"))
    except Exception:
        pass
    _prefix = "锁定" if _locked else "最优"
    return (1, _prefix + ": " + _label, str(d), "", ci_for(st, d), tag)'''
new = '''    _label = "  ".join(parts5)
    _locked = False
    try:
        _locked = os.path.exists(os.path.join(IO, "lock_first.flag"))
    except Exception:
        pass
    _prefix = "最优（锁定）" if _locked else "最优"
    return (1, _prefix + ": " + _label, str(d), "", ci_for(st, d), tag)'''
assert old in s, 'live label block missing'
s = s.replace(old, new, 1)
open(p2, 'w', encoding='utf-8').write(s)
print('live: 最优（锁定）+ two spaces')
