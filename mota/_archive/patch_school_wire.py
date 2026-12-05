p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = "    combos = []\n    if slots == 2:"
assert anchor in s, 'combos anchor'

block = """    # 第三章起：按流派限定候选（中立件通用）
    try:
        _mid0 = int(st.get('map') or 0)
        if _mid0 > 124:
            _school = detect_school(st)
            _allowed = school_allowed_ids(_school)
            if _allowed:
                _keep2 = [g for g in items if g == 0 or g in _allowed or g in cur]
                if len(_keep2) > 1:
                    items = [0] + sorted(set(_keep2) - {0})
    except Exception:
        pass
    combos = []
    if slots == 2:"""
s = s.replace(anchor, block, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('school pool filter wired for chapter 3+')
