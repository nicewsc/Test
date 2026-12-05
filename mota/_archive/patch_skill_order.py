import os

P = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel'


def patch(name, old, new):
    p = os.path.join(P, name)
    s = open(p, encoding='utf-8').read()
    if old not in s:
        print('skip', name, old[:50])
        return
    open(p, 'w', encoding='utf-8').write(s.replace(old, new, 1))
    print('updated', name)


# 1) c 标签槽位编号：按原始索引，不要压缩 -1
patch('live.py',
      """        if tag[0] == "c":
            arr = [int(x) for x in tag[1:].split(",") if x not in ("", "-1")]
            parts = []
            for i, sid in enumerate(arr):
                if sid and sid > 0:""",
      """        if tag[0] == "c":
            raw = [int(x) for x in tag[1:].split(",") if x != ""]
            parts = []
            for i, sid in enumerate(raw):
                if sid and sid > 0:""")

# 2) 只调换顺序的组合不当成改进
patch('gear_calc.py',
      """        # 普攻判负（哨兵）时，优先展示「有限的」技能方案""",
      """        # 仅调换已有技能顺序的组合不算改进（游戏实测顺序无影响）
        _cur_skills = set(int(x) for x in (st.get('combo') or []) if x)
        def _is_permute(c):
            tg = c[2] or ''
            if not tg.startswith('c'):
                return False
            try:
                arr = [int(x) for x in tg[1:].split(',') if x not in ('', '-1')]
            except ValueError:
                return False
            return set(x for x in arr if x > 0) == _cur_skills
        cands = [c for c in cands if not _is_permute(c)]

        # 普攻判负（哨兵）时，优先展示「有限的」技能方案""")
