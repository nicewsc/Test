"""Equipment slot count over story/level progress.

Variable 159 holds the number of unlocked slots (2 at start, 6 max).
Unlocks come from level milestones in the level-up common event (26).
Level thresholds seen in that event: 9, 11, 14, plus a 初心-only final slot.
"""

MILESTONES = [9, 11, 14, 17]


def slots(level=1, extra=0):
    n = 2 + sum(1 for m in MILESTONES if level >= m) + extra
    return max(2, min(6, n))
