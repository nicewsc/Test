import os

A = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\_archive'
P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'

# 1) CALC：降低渲染帧率到 20
p = os.path.join(A, 'calc_server2.rb.txt')
s = open(p, encoding='utf-8').read()
if 'Graphics.frame_rate = 20' not in s:
    old = """  beat('server')
  calc_log('SERVER start')"""
    new = """  begin
    Graphics.frame_rate = 20
  rescue
  end
  beat('server')
  calc_log('SERVER start')"""
    assert old in s, 'main header missing'
    s = s.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(s)
    print('calc frame_rate 20')

# 2) calc_server：低优先级 + 固定核心
p2 = os.path.join(P, 'calc_server.py')
t = open(p2, encoding='utf-8').read()
if 'BELOW_NORMAL' not in t:
    old2 = """    try:
        if not _transparent(p.pid):
            _hide_windows(p.pid)
    except Exception:
        pass"""
    new2 = """    try:
        if not _transparent(p.pid):
            _hide_windows(p.pid)
    except Exception:
        pass
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x0200 | 0x0100, False, p.pid)
        if h:
            k32.SetPriorityClass(h, 0x4000)  # BELOW_NORMAL
            try:
                n = k32.GetActiveProcessorCount(0) or 1
                if n > 1:
                    k32.SetProcessAffinityMask(h, 1 << (n - 1))
            except Exception:
                pass
            k32.CloseHandle(h)
    except Exception:
        pass"""
    assert old2 in t, 'start transparent block missing'
    t = t.replace(old2, new2, 1)
    open(p2, 'w', encoding='utf-8').write(t)
    print('calc low priority + last core')
