p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old = """        _atomic_write(os.path.join(IO, 'dsh_charge.txt'), '\\n'.join(_adv))
    except Exception:
        pass"""
new = """        _atomic_write(os.path.join(IO, 'dsh_charge.txt'), '\\n'.join(_adv))
    except Exception:
        try:
            import traceback as _tb
            with open(os.path.join(IO, 'dsh_charge_err.txt'), 'w', encoding='utf-8') as _ef:
                _ef.write(_tb.format_exc())
        except Exception:
            pass"""
assert old in s, 'charge except anchor'
s = s.replace(old, new, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('charge traceback logging on')
