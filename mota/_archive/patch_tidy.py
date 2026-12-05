import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
IO = r'C:\Users\wsc\Desktop\MagicTower\helper\io'

# live.py：数据文件改读 helper/io
lp = os.path.join(P, 'live.py')
s = open(lp, encoding='utf-8').read()
if 'IO = ' not in s.split('\n\n')[0]:
    anchor = 'GAME = '
    idx = s.index(anchor)
    line_end = s.index('\n', idx)
    s = s[:line_end + 1] + "IO = os.environ.get('DSH_IO_DIR') or r'%s'\n" % IO + s[line_end + 1:]
for name in ('dsh_mobcur.txt', 'dsh_skill.txt', 'dsh_mobexact.txt', 'dsh_gear.txt'):
    s = s.replace("os.path.join(GAME, '%s')" % name, "os.path.join(IO, '%s')" % name)
    s = s.replace('os.path.join(GAME, "%s")' % name, 'os.path.join(IO, "%s")' % name)
open(lp, 'w', encoding='utf-8').write(s)
print('live paths -> io')

# gear_calc.py：输出改到 helper/io
gp = os.path.join(P, 'gear_calc.py')
s = open(gp, encoding='utf-8').read()
s = s.replace("OUT = os.path.join(GAME, 'dsh_gear.txt')", "OUT = os.path.join(IO, 'dsh_gear.txt')")
s = s.replace("os.path.join(GAME, 'dsh_mobcur.txt')", "os.path.join(IO, 'dsh_mobcur.txt')")
open(gp, 'w', encoding='utf-8').write(s)
print('gear_calc paths -> io')

# 注入器：调试文件改到 helper/io
ip = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive\inject_state5.py'
s = open(ip, encoding='utf-8').read()
s = s.replace("File.open('dsh_gear_dbg.txt'", "File.open('helper/io/dsh_gear_dbg.txt'")
s = s.replace("File.open('dsh_items.txt'", "File.open('helper/io/dsh_items.txt'")
s = s.replace("File.open('dsh_dump_err.txt'", "File.open('helper/io/dsh_dump_err.txt'")
open(ip, 'w', encoding='utf-8').write(s)
print('injector debug -> helper/io')
