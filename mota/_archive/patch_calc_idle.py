p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = "            k32.SetPriorityClass(h, 0x4000)  # BELOW_NORMAL"
assert old in s, 'priority anchor'
new = "            k32.SetPriorityClass(h, 0x40)  # IDLE（让游戏优先占 CPU）"
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('calculator priority lowered to IDLE')
