p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\gear_calc.py'
raw = open(p, 'rb').read()
s = raw.decode('utf-8', 'surrogateescape').replace('\r\n', '\n')

old1 = """            slot_tags.append('k0_%d' % sid)
            break"""
new1 = """            slot_tags.append('k%d_%d' % (slot, sid))"""
assert old1 in s, 'slot tag revert anchor'
s = s.replace(old1, new1, 1)

old2 = """            for a in skills:
                for b in skills:
                    # 同一技能不能摆两次（游戏里不合法）
                    if a == b:
                        continue
                    pairs.append((0, a, 1, b))"""
new2 = """            for i in range(max(1, min(_sk, 12))):
                for j in range(i + 1, max(1, min(_sk, 12))):
                    for a in skills:
                        for b in skills:
                            # 同一技能不能摆两次（游戏里不合法）
                            if a == b:
                                continue
                            pairs.append((i, a, j, b))"""
assert old2 in s, 'pairs revert anchor'
s = s.replace(old2, new2, 1)

open(p, 'wb').write(s.encode('utf-8', 'surrogateescape'))
print('slot enumeration restored')
