p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_watch.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """                if sig and sig != last_sig:
                    time.sleep(0.5)
                    st2 = live.read_state()
                    if signature(st2) != sig:
                        continue
                    last_sig = sig"""
assert old in s, 'debounce anchor'
new = """                if sig and sig != last_sig:
                    # 防抖：等状态稳定 1.2 秒再算，避免连续换装触发多次计算
                    _stable_sig = sig
                    _stable_at = time.time()
                    _deadline = _stable_at + 6.0
                    while time.time() < _deadline:
                        time.sleep(0.3)
                        _st2 = live.read_state()
                        _s2 = signature(_st2)
                        if _s2 != _stable_sig:
                            _stable_sig = _s2
                            _stable_at = time.time()
                            continue
                        if time.time() - _stable_at >= 1.2:
                            break
                    st2 = live.read_state()
                    if signature(st2) != _stable_sig:
                        continue
                    sig = _stable_sig
                    last_sig = sig"""
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('debounce added to gear watcher')
