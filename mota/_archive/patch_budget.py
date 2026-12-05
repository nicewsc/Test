p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
s = open(p, encoding='utf-8').read()

# 1) 三阶段内部：超时标记 + 总预算
old = """    _timings = []

    def ask(lines, timeout=25.0, label=''):"""
new = """    _timings = []
    _phase_deadline = time.time() + 45.0

    def ask(lines, timeout=25.0, label=''):
        if time.time() > _phase_deadline:
            return []"""
assert old in s, 'timings init missing'
s = s.replace(old, new, 1)

# 2) refresh 空结果时回退到旧文件，而不是跑旧单阶段
old2 = """        except Exception:
            pass
        return _refresh_locked(quiet)"""
new2 = """        except Exception:
            pass
        _rows = _read_rows()
        if _rows:
            return _rows
        return _refresh_locked(quiet)"""
assert old2 in s, 'refresh fallback missing'
s = s.replace(old2, new2, 1)

open(p, 'w', encoding='utf-8').write(s)
print('phase budget + file fallback')
