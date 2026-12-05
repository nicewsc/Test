p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(p, encoding='utf-8').read()

# 在 tick 里调用 opt_tick（每帧一次，内部已做节流）
old = """    @dsh_frame = (@dsh_frame || 0) + 1"""
assert old in s, 'frame anchor'
new = """    @dsh_frame = (@dsh_frame || 0) + 1
    begin
      DshState.opt_tick
    rescue
    end"""
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('opt_tick wired into frame tick')
