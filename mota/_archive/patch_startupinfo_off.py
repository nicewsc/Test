p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\calc_server.py'
s = open(p, encoding='utf-8').read()

old = """    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    p = subprocess.Popen([CALC_EXE], cwd=os.path.dirname(CALC_EXE), env=env,
                         startupinfo=si)"""
new = """    p = subprocess.Popen([CALC_EXE], cwd=os.path.dirname(CALC_EXE), env=env)"""
assert old in s, 'startupinfo block missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('normal launch restored')
