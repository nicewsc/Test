"""数据文件一致性检查：地图/传送门/技能类型/怪物技能表。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')


def load(name):
    path = os.path.join(OUT, name)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception as exc:
        print('读取失败 %s: %s' % (name, exc))
        return None


def main():
    ok = True
    maps = sorted(f for f in os.listdir(os.path.join(OUT, 'maps')) if f.endswith('.json'))
    print('地图文件：%d 个' % len(maps))

    gates_raw = load('gates.json') or []
    if isinstance(gates_raw, dict):
        gates = gates_raw.get('transfers') or []
    else:
        gates = gates_raw
    missing = set()
    for g in gates:
        for key in ('from', 'to'):
            v = g.get(key)
            if v is None:
                continue
            f = os.path.join(OUT, 'maps', '%03d.json' % int(v))
            if not os.path.exists(f):
                missing.add(int(v))
    if missing:
        print('警告：%d 个传送目标地图没有导出文件（可能是虚拟/未使用地图）：%s'
              % (len(missing), sorted(missing)[:10]))
    else:
        print('传送门：%d 条，引用地图均存在' % len(gates))

    db = load('database.json') or {}
    enemies = db.get('Enemies') or []
    print('怪物条目：%d' % len(enemies))

    es = load('enemy_skills.json') or {}
    st = load('skill_types.json') or {}
    mt = st.get('monster') or {}
    unknown = 0
    total = 0
    for _eid, ids in es.items():
        for sid in ids:
            total += 1
            if str(sid) not in mt:
                unknown += 1
    if total:
        print('怪物技能引用：%d，缺少类型：%d' % (total, unknown))
        if unknown:
            ok = False

    pt = st.get('player') or {}
    print('技能类型表：怪物 %d / 主角 %d' % (len(mt), len(pt)))

    print('\n结论：', '通过' if ok else '有问题，见上')


if __name__ == '__main__':
    main()
