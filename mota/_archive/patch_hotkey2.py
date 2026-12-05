import os

p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\helper_host.py'
s = open(p, encoding='utf-8').read()

helper = '''
HOTKEY_IO = os.environ.get('DSH_IO_DIR') or r'C:\\Users\\wsc\\Desktop\\MagicTower\\helper\\io'
LOCK_FLAG = os.path.join(HOTKEY_IO, 'lock_first.flag')


def toggle_lock():
    try:
        if os.path.exists(LOCK_FLAG):
            os.remove(LOCK_FLAG)
            log('hotkey: lock first OFF')
        else:
            open(LOCK_FLAG, 'w').write('1')
            log('hotkey: lock first ON')
    except Exception as exc:
        log('hotkey toggle failed: %s' % exc)


def hotkey_thread():
    try:
        user32 = ctypes.windll.user32
        MOD_ALT = 0x0001
        MOD_CONTROL = 0x0002
        MOD_NOREPEAT = 0x4000
        VK_L = 0x4C
        if not user32.RegisterHotKey(None, 1, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_L):
            log('hotkey register failed')
            return
        log('hotkey Ctrl+Alt+L registered')
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == 0x0312:
                toggle_lock()
    except Exception as exc:
        log('hotkey thread failed: %s' % exc)

'''
if 'def hotkey_thread' not in s:
    anchor = 'def main():'
    s = s.replace(anchor, helper + '\n' + anchor, 1)
    print('hotkey funcs added')

old = "    log('host started')\n"
new = ("    log('host started')\n"
       "    import threading\n"
       "    threading.Thread(target=hotkey_thread, daemon=True).start()\n")
if 'threading.Thread(target=hotkey_thread' not in s:
    assert old in s
    s = s.replace(old, new, 1)
    print('hotkey thread started in main')

open(p, 'w', encoding='utf-8').write(s)
print('done')
