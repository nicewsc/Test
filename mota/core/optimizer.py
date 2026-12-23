"""单怪最优配装（M4）。

在给定「怪物 + 当前状态」下，枚举装备组合，按用户定的目标排序：

    第一优先   无伤（绿色回血 或 青色破不了防，两者都算）
    第二优先   净蓝耗最小（`got_spcost` 越小越好，负数是回蓝）

为什么是这个顺序而不是「受伤最小」：
  经验/金钱/军功/积分/充能点数都有上限，不作为优化目标；
  真正的目标只有两个——蓝量可持续、以及能无伤就不掉血。

    · 绿色无伤 = `damage <= 0` 且 `havedamage=True`（打过但被回血盖过）
    · 青色无伤 = `havedamage=False`（全程没打进去）
    · 两者都算无伤，区别只影响「回复神符」的消耗

同时也会给出「不无伤但净蓝耗更低」的候选，供上层权衡。

用法：

    from mota.core.optimizer import best_loadout, enumerate_loadouts

    res = best_loadout(state, eid=227, evid=24)
    res.best          # 最佳 Candidate
    res.ranked[:5]    # 前 5 名
    res.skipped       # 因未实现分支被跳过的组合

注意：枚举范围默认是「当前装备 + 单格替换」（`enumerate_loadouts`），
不是全排列——6 格 × 20 件全排列是 6 万组，单次计算太慢。要更大范围可以自己
把 combos 传进来。
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field, replace
from typing import Any, Iterable, Sequence

from .enemy_property import ActorView, EnemyProperty
from .game_actor import GameActor
from .state import State

__all__ = [
    "Candidate",
    "OptimizeResult",
    "enumerate_loadouts",
    "evaluate",
    "best_loadout",
    "is_no_damage",
    "sort_key",
]


@dataclass
class Candidate:
    """一个装备组合的计算结果。"""

    equips: tuple[int, ...]
    damage: int = 0            # got_damage：怪物打你的净伤害（<=0 就是无伤）
    spcost: int = 0            # got_spcost：净蓝耗（负=回蓝）
    havedamage: bool = False   # False = 青色（全程没打进去）
    nowin: int = 0
    turncount: int = 0
    error: str = ""

    @property
    def ok(self) -> bool:
        return not self.error

    def __str__(self) -> str:
        if self.error:
            return "%s -> %s" % (self.equips, self.error)
        return "%s -> dmg=%d sp=%d 无伤=%s tc=%d" % (
            self.equips, self.damage, self.spcost,
            "是" if is_no_damage(self) else "否", self.turncount,
        )


@dataclass
class OptimizeResult:
    eid: int
    evid: int
    current: Candidate | None = None
    best: Candidate | None = None
    ranked: list[Candidate] = field(default_factory=list)
    skipped: list[Candidate] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.ranked) + len(self.skipped)

    def summary(self) -> str:
        lines = [
            "eid=%d evid=%d  共 %d 组（可用 %d / 跳过 %d）"
            % (self.eid, self.evid, self.total, len(self.ranked), len(self.skipped)),
        ]
        if self.current:
            lines.append("  当前: %s" % self.current)
        if self.best:
            lines.append("  最优: %s" % self.best)
        for cand in self.ranked[:5]:
            lines.append("    %s" % cand)
        return "\n".join(lines)


# --------------------------------------------------------------------- 无伤判定


def is_no_damage(cand: Candidate) -> bool:
    """无伤：绿色（damage<=0 且打进去过）或 青色（全程没打进去）。

    对应 `伤害显示.rb:286-290`：
        havedam=False            -> color 12（青）
        havedam=True, damage<=0  -> color 1（绿）
    """
    if cand.error:
        return False
    if not cand.havedamage:
        return True
    return cand.damage <= 0


def sort_key(cand: Candidate) -> tuple:
    """排序键：无伤优先 -> 净蓝耗最小 -> 承伤最小 -> 回合少。

    `spcost` 越小越好（负数代表回蓝）。无伤的组合永远排在非无伤前面。
    """
    if cand.error:
        return (9, 0, 0, 0)
    no_dmg = is_no_damage(cand)
    return (
        0 if no_dmg else 1,
        cand.spcost,
        cand.damage,
        cand.turncount,
    )


# ------------------------------------------------------------------- 组合枚举


def _norm(equips: Iterable[Any]) -> tuple[int, ...]:
    """把装备列表归一成 tuple[int]，None/0 视作空格（0）。"""
    out = []
    for item in equips:
        try:
            out.append(int(item or 0))
        except (TypeError, ValueError):
            out.append(0)
    return tuple(out)


def enumerate_loadouts(
    current: Sequence[Any],
    pool: Sequence[int],
    slots: int | None = None,
    dup_whitelist: Iterable[int] = (),
    allow_dup_counts: dict[int, int] | None = None,
) -> list[tuple[int, ...]]:
    """枚举「当前装备 + 单格替换」，并对白名单装备放开重复。

    current        当前穿的装备（长度决定格数；含 0 表示空格）
    pool           可选装备 id
    slots          格数，默认 len(current)
    dup_whitelist  允许同名占多格的 id（和 `panel/allow_dup_items.json` 对齐）
    allow_dup_counts  id -> 拥有件数；不传则只有「当前已穿 >=2 件」的才允许重复
    """
    cur = list(_norm(current))
    n = int(slots) if slots is not None else (len(cur) or 6)

    # 补齐/截断到 n 格
    cur = (cur + [0] * n)[:n]

    white = {int(x) for x in dup_whitelist}
    counts = dict(allow_dup_counts or {})

    def max_allowed(item: int) -> int:
        """这件装备最多能同时占几格。

        · 已经在身上穿了 k 件的，至少保留 k（不能因为枚举把人家的装备弄丢）
        · 白名单装备：如果确实拥有 >=2 件（明确给了数量，或当前就穿着 >=2），
          允许到「拥有数」
        · 其余装备：最多 1 件
        """
        worn = cur.count(item)
        if item in white:
            owned = counts.get(item, worn)
            return max(worn, int(owned))
        return max(worn, 1)

    combos: set[tuple[int, ...]] = {tuple(cur)}
    pool_ids = [int(x) for x in pool]

    for slot in range(n):
        for item in pool_ids:
            cand = list(cur)
            cand[slot] = item
            if cand.count(item) > max_allowed(item):
                continue          # 非白名单不许靠替换凑出重复
            combos.add(tuple(cand))

    # 双持：白名单 + 确实拥有多件
    for item in white:
        owned = counts.get(item)
        if owned is None:
            owned = cur.count(item)
        if owned < 2 or cur.count(item) >= owned:
            continue
        for slot in range(n):
            if cur[slot] == item:
                continue
            cand = list(cur)
            cand[slot] = item
            if cand.count(item) > max_allowed(item):
                continue
            combos.add(tuple(cand))

    return sorted(combos)


# --------------------------------------------------------------------- 评估


def actor_view(actor: GameActor) -> ActorView:
    """把 GameActor 的字段喂给 EnemyProperty 认识的 ActorView。"""
    data: dict[str, Any] = {}
    for key in ActorView.FIELDS:
        value = getattr(actor, key, None)
        if value is not None:
            data[key] = value
    return ActorView(data, src=actor)


def evaluate(
    state: State,
    eid: int,
    evid: int,
    equips: Sequence[Any],
) -> Candidate:
    """算一个组合。未实现的分支不抛出去，而是记在 `error` 里。"""
    eq = _norm(equips)
    try:
        actor = GameActor(state, equips=list(eq))
        prop = EnemyProperty(state, eid, evid, battlesw=True, actor=actor_view(actor))
        prop.cal_enemy()
        return Candidate(
            equips=eq,
            damage=prop.got_damage(),
            spcost=prop.got_spcost(),
            havedamage=prop.have_damage(),
            nowin=prop.got_nowin(),
            turncount=prop.turncount,
        )
    except NotImplementedError as exc:
        # 预期的「这条分支还没复刻」——上层应该把它当「暂时算不了」
        return Candidate(equips=eq, error="未实现：%s" % (str(exc),))
    except Exception as exc:                                  # noqa: BLE001
        # 非预期异常：可能是实现里的 bug。前缀带 BUG: 以便和「未实现」区分，
        # 避免所有组合都被静默跳过、上层只看到一个空的 ranked。
        return Candidate(equips=eq, error="BUG: %s: %s" % (type(exc).__name__, exc))


def best_loadout(
    state: State,
    eid: int,
    evid: int,
    pool: Sequence[int] | None = None,
    slots: int | None = None,
    current: Sequence[Any] | None = None,
    dup_whitelist: Iterable[int] = (),
    allow_dup_counts: dict[int, int] | None = None,
    combos: Iterable[Sequence[Any]] | None = None,
    max_hp: int | None = None,
) -> OptimizeResult:
    """对一只怪求最优配装。

    pool/current 都不传时，用快照/存档里角色当前的装备当基准，
    并只枚举「当前装备 + 单格替换」——这正好是已经在 `test_scan` 里
    79/79 验证过的范围。

    `max_hp` 用来过滤「会被打死」的组合（damage >= max_hp）。不传就不过滤。
    """
    cur = list(_norm(current)) if current is not None else None
    if cur is None:
        try:
            actor = state.actor()
            cur = list(_norm(actor.attrs.get("equip_id") or actor.attrs.get("equips") or []))
        except Exception:                                      # noqa: BLE001
            cur = [0] * int(slots or 6)

    if combos is None:
        if pool:
            combos = enumerate_loadouts(
                cur, pool, slots=slots,
                dup_whitelist=dup_whitelist,
                allow_dup_counts=allow_dup_counts,
            )
        else:
            combos = [tuple(cur)]

    result = OptimizeResult(eid=eid, evid=evid)
    cur_key = tuple(cur)

    for combo in combos:
        cand = evaluate(state, eid, evid, combo)
        if combo == cur_key:
            result.current = cand
        if not cand.ok:
            result.skipped.append(cand)
            continue
        if max_hp is not None and cand.damage >= max_hp:
            # 用 replace 造一个新对象塞进 skipped —— 不能就地改 cand，
            # 因为 cand 可能已经被 result.current 引用（当前装备恰好会被打死时）。
            result.skipped.append(replace(
                cand, error="会被打死（damage %d >= 生命 %d）" % (cand.damage, max_hp)))
            continue
        result.ranked.append(cand)

    result.ranked.sort(key=sort_key)
    result.best = result.ranked[0] if result.ranked else None
    return result


@dataclass
class IterativeResult:
    """迭代式多格搜索的结果。"""

    start: tuple[int, ...]
    final: tuple[int, ...]
    steps: list[Candidate] = field(default_factory=list)
    rounds: int = 0

    @property
    def improved(self) -> bool:
        return self.final != self.start

    def summary(self) -> str:
        lines = ["起点 %s" % (list(self.start),)]
        for cand in self.steps:
            lines.append("  -> %s" % cand)
        lines.append("终点 %s（%d 轮）" % (list(self.final), self.rounds))
        return "\n".join(lines)


def best_loadout_iterative(
    state: State,
    eid: int,
    evid: int,
    pool: Sequence[int] | None = None,
    slots: int | None = None,
    current: Sequence[Any] | None = None,
    max_rounds: int = 3,
    **kwargs: Any,
) -> IterativeResult:
    """迭代式多格搜索：每轮在当前最优点上再做一次「单格替换」，直到不再变好。

    为什么这样做而不是全排列：
      6 格 × 20 件的全排是 6 万组，每组跑一遍 `EnemyProperty` 太慢。
      但「配装」的目标函数基本是单调的——一次只换一件，如果换了变好就保留、
      再继续换下一件，通常 2~3 轮就收敛。代价是可能停在局部最优，不保证全局。

    参数和 `best_loadout` 一致，额外的 `max_rounds` 限制最多迭代几轮
    （默认 3；每轮 55 组左右，3 轮 ≈ 165 次计算）。

    返回 `IterativeResult`，`steps` 是每一轮选出的候选，`final` 是终点配装。
    要拿终点的详细数值，对它再调一次 `evaluate` 即可。
    """
    cur = _norm(current) if current is not None else None
    if cur is None:
        try:
            actor = state.actor()
            cur = _norm(actor.attrs.get("equip_id") or actor.attrs.get("equips") or [])
        except Exception:                                      # noqa: BLE001
            cur = tuple([0] * int(slots or 6))

    result = IterativeResult(start=tuple(cur), final=tuple(cur))
    for _ in range(max(int(max_rounds), 1)):
        res = best_loadout(
            state, eid, evid, pool=pool, slots=slots, current=cur, **kwargs)
        if res.best is None or res.best.equips == result.final:
            break
        result.steps.append(res.best)
        result.final = res.best.equips
        cur = res.best.equips
        result.rounds += 1
    return result
