import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'
A = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'

# 1) CALC 恢复 Graphics.update
p = os.path.join(A, 'calc_server2.rb.txt')
s = open(p, encoding='utf-8').read()
s = s.replace("""    begin
      sleep(0.02)
    rescue
    end""", """    begin
      Graphics.update
    rescue
    end""", 1)
open(p, 'w', encoding='utf-8').write(s)
print('calc loop restored')

# 2) calc_server 恢复稳定启动
p = os.path.join(P, 'calc_server.py')
s = open(p, encoding='utf-8').read()

# ensure 恢复隐藏
s = s.replace("""    if p:
        pass""", """    if p:
        try:
            _hide_windows(p, tries=3)
        except Exception:
            pass""", 1)

# start 恢复普通启动 + 隐藏
start_idx = s.find('def start():')
assert start_idx > 0
end_idx = s.find('def stop():')
head, body, tail = s[:start_idx], s[start_idx:end_idx], s[end_idx:]
new_body = '''def start():
    stop()
    os.makedirs(IO, exist_ok=True)
    env = dict(os.environ)
    env['CALC_IO'] = IO
    p = subprocess.Popen([CALC_EXE], cwd=os.path.dirname(CALC_EXE), env=env)
    try:
        _hide_windows(p.pid)
    except Exception:
        pass
    try:
        with open(PIDFILE, 'w') as f:
            f.write(str(p.pid))
    except OSError:
        pass
    return p.pid


'''
s = head + new_body + tail
open(p, 'w', encoding='utf-8').write(s)
print('calc_server start restored')
