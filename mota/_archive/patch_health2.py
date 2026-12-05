p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\health.py'
s = open(p, encoding='utf-8').read()

s = s.replace('''    for name in ('dsh_state.json', 'dsh_next.txt', 'dsh_gear.txt'):
        age = _age(os.path.join(GAME, name))''', '''    for name in ('dsh_state.json', 'dsh_next.txt'):
        age = _age(os.path.join(GAME, name))''')
s = s.replace('''        print('%-16s %s' % (name, '缺失' if age is None else '%.1f 秒前' % age))''', '''        print('%-16s %s' % (name, '缺失' if age is None else '%.1f 秒前' % age))
    for name in ('dsh_gear.txt', 'dsh_mobcur.txt'):
        age = _age(os.path.join(IO, name))
        print('%-16s %s' % (name, '缺失' if age is None else '%.1f 秒前' % age))''')

s = s.replace("['powershell', '-NoProfile', '-Command',\n             \"Get-CimInstance Win32_Process -Filter \\\"Name='python.exe'\\\" | \"",
              "['powershell', '-NoProfile', '-Command',\n             \"Get-CimInstance Win32_Process -Filter \\\"Name='python.exe' OR Name='pythonw.exe'\\\" | \"")
open(p, 'w', encoding='utf-8').write(s)
print('health fixed')
