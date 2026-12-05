p = r'C:\Users\wsc\Documents\deepseek-harness\default-workspace\mota\panel\health.py'
s = open(p, encoding='utf-8').read()

old = """    gear_age = age(os.path.join(IO, 'dsh_gear.txt'))
    if gear_age is not None and gear_age > 180:
        issues.append('gear results stale (>3min)')"""
new = """    gear_age = age(os.path.join(IO, 'dsh_gear.txt'))
    state_age = age(os.path.join(GAME, 'dsh_state.json'))
    if gear_age is not None and gear_age > 180:
        if state_age is not None and state_age > 30:
            print('note: game state is paused (%.0fs old), stale gear expected' % state_age)
        else:
            issues.append('gear results stale (>3min)')"""
assert old in s, 'health gear check missing'
s = s.replace(old, new, 1)
open(p, 'w', encoding='utf-8').write(s)
print('health pause-aware')
