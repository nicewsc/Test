p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\helper_host.py'
s = open(p, encoding='utf-8').read()
old = """    import threading
    threading.Thread(target=ime_thread, daemon=True).start()
"""
new = """    # 输入法状态窗隐藏已按用户要求移除
"""
assert old in s
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('IME hider disabled')
