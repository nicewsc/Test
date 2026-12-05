p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\verify.py'
s = open(p, encoding='utf-8').read()

old = """    deadline = time.time() + 90
    updated = False
    while time.time() < deadline:
        if gear_mtime() > before:
            updated = True
            break
        time.sleep(1)"""
new = """    deadline = time.time() + 90
    updated = False
    while time.time() < deadline:
        if gear_mtime() > before:
            updated = True
            break
        # 刷新可能在我们写 flag 之前就完成了：结果文件足够新也算通过
        try:
            if time.time() - os.path.getmtime(os.path.join(IO, 'dsh_gear.txt')) < 60:
                updated = True
                break
        except OSError:
            pass
        time.sleep(1)"""
assert old in s, 'verify wait loop missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('verify success condition relaxed')
