p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

anchor = "_CONFLICT_CACHE = {'mtime': None, 'pairs': []}"
assert anchor in s

helper = '''_SCHOOL_CACHE = {'mtime': None, 'data': {}}


def load_schools():
    path = os.path.join(HERE, 'out', 'equip_schools.json')
    try:
        mt = os.path.getmtime(path)
    except OSError:
        return {}
    if _SCHOOL_CACHE['mtime'] == mt:
        return _SCHOOL_CACHE['data']
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except Exception:
        data = {}
    _SCHOOL_CACHE['mtime'] = mt
    _SCHOOL_CACHE['data'] = data
    return data


def detect_school(st):
    """按是否拥有流派核心件判断走到哪一流。"""
    data = load_schools()
    if not data:
        return None
    owned = set(int(g) for g in (st.get('weapons') or []) + (st.get('armors') or [])
                + [g for g in (st.get('equips') or []) if g])
    for key in ('physical', 'magic'):
        anchors = set(int(x) for x in ((data.get(key) or {}).get('anchors') or []))
        if owned & anchors:
            return key
    return None


def school_allowed_ids(school):
    """返回该流派允许的装备 id 集合；中立件两派通用。"""
    data = load_schools()
    if not data:
        return None
    all_ids = set()
    for key in ('magic', 'physical'):
        all_ids |= set(int(x) for x in ((data.get(key) or {}).get('ids') or []))
    neutral = set(int(x) for x in (data.get('neutral_ids') or []))
    if school is None:
        return neutral if neutral else set()
    ids = set(int(x) for x in ((data.get(school) or {}).get('ids') or []))
    return ids | neutral


'''
s = s.replace(anchor, helper + anchor, 1)
open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('school helpers added')
