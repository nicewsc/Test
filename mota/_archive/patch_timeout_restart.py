p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 在 _three_phase 内维护连续超时计数；超时两次就重启计算实例
old = """        if not os.path.exists(RESP):
            _recover_server()
            _timings.append((label + '_timeout', round(time.time() - _t0, 2), 0))
            return []"""
new = """        if not os.path.exists(RESP):
            globals()['_CONSEC_TIMEOUT'] = globals().get('_CONSEC_TIMEOUT', 0) + 1
            if globals()['_CONSEC_TIMEOUT'] >= 2:
                globals()['_CONSEC_TIMEOUT'] = 0
                try:
                    import calc_server
                    calc_server.stop()
                    time.sleep(1.0)
                    calc_server.start()
                except Exception:
                    pass
            else:
                _recover_server()
            _timings.append((label + '_timeout', round(time.time() - _t0, 2), 0))
            return []"""
assert old in s, 'ask timeout block missing'
s = s.replace(old, new, 1)

# 成功返回时清零
old2 = """        finally:
            _timings.append((label, round(time.time() - _t0, 2), len(out) if 'out' in dir() else 0))
        return out"""
new2 = """        finally:
            _timings.append((label, round(time.time() - _t0, 2), len(out) if 'out' in dir() else 0))
        globals()['_CONSEC_TIMEOUT'] = 0
        return out"""
assert old2 in s, 'ask success block missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('consecutive-timeout restart added')
