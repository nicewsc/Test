import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')

db = json.load(open(os.path.join(OUT, 'database.json'), encoding='utf-8'))
skills = db.get('Skills') or []


def monster_type(scope):
    # 敌我双方的 scope 含义：
    # 0 无目标 / 1 敌单体 / 2 敌全体 / 3 我方单体 / 4 我方全体 / 5,6 战斗不能
    if scope == 4:
        return '光环'
    if scope in (1, 2):
        return '主动'
    if scope in (5, 6):
        return '支援'
    return '被动'


def player_type(scope):
    if scope in (1, 2):
        return '主动'
    if scope in (3, 4, 5, 6):
        return '支援'
    return '被动'


monster = {}
player = {}
for sid, row in enumerate(skills):
    if sid == 0 or not row:
        continue
    scope = row.get('scope')
    name = str(row.get('name') or '').split(':')[0]
    if not name:
        continue
    _is_summon = ('召唤' in name) or ('召唤' in str(row.get('description') or ''))
    if _is_summon:
        monster[str(sid)] = '召唤'
        player[str(sid)] = '召唤'
    else:
        monster[str(sid)] = '???' if sid in (212, 187, 149) else monster_type(scope)
        player[str(sid)] = player_type(scope)

data = {'monster': monster, 'player': player}
json.dump(data, open(os.path.join(OUT, 'skill_types.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

from collections import Counter
print('monster', Counter(monster.values()))
print('player', Counter(player.values()))
