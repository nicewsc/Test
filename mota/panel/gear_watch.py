"""监听游戏状态变化，自动重算最优配装并写出 dsh_gear.txt。"""

import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import live  # noqa: E402
import gear_calc  # noqa: E402

LOG = os.path.join(HERE, 'gear_watch.log')
STATE = os.path.join(live.GAME, 'dsh_state.json')


BEAT = os.path.join(live.IO, 'watch_beat.txt')


def beat():
    try:
        open(BEAT, 'w').write('%.0f' % time.time())
    except OSError:
        pass


def log(msg):
    line = time.strftime('%H:%M:%S ') + str(msg)
    print(line, flush=True)
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass


def _sig_parts(st, with_hp):
    parts = [
        str(st.get("map")),
        str(st.get("x")),
        str(st.get("y")),
        str(st.get("equips")),
        str(st.get("slots")),
        str(st.get("combo")),
        str(sorted(st.get("weapons") or [])),
        str(sorted(st.get("armors") or [])),
        str(int(st.get("atk") or 0)),
        str(int(st.get("defv") or 0)),
        str(int(float(st.get("armor") or 0) * 1000)),
        str(int(float(st.get("miss") or 0) * 1000)),
        str(int(float(st.get("atkspeed") or 0) * 100)),
        str(int(float(st.get("hprecover") or 0) * 10)),
        str(int(float(st.get("sprecover") or 0) * 10)),
        str(int(float(st.get("vampire") or 0) * 100)),
        str(int(float(st.get("skilldam") or 0) * 100)),
        str(int(float(st.get("armorbreak") or 0) * 1000)),
        str(int(float(st.get("prshield") or 0) * 1000)),
        str(int(float(st.get("rshield") or 0) * 1000)),
        str(int(st.get("level") or 0)),
    ]
    if with_hp:
        _mh = int(st.get("maxhp") or 0)
        _b = max(5, _mh // 500)
        parts.append(str(int(st.get("hp") or 0) // _b))
        parts.append(str(int(st.get("maxhp") or 0) // 50))
    return hashlib.md5("|".join(parts).encode("utf-8")).hexdigest()


def signature(st):
    if not st:
        return None
    return _sig_parts(st, True)


def hp_signature(st):
    if not st:
        return None
    return _sig_parts(st, True)


def state_age():
    try:
        return time.time() - os.path.getmtime(STATE)
    except Exception:
        return 9999.0


def main():
    log('监听启动')
    last_sig = None
    last_hp = None
    last_run = 0.0
    last_pos = None  # periodic 兜底
    last_nomob_sig = None
    last_nomob_until = 0.0
    while True:
        beat()
        try:
            if state_age() < 30:
                _flag = os.path.join(live.IO, 'force_refresh.flag')
                if os.path.exists(_flag):
                    try:
                        os.remove(_flag)
                    except OSError:
                        pass
                    last_sig = None
                    last_nomob_until = 0.0
                st = live.read_state()
                sig = signature(st)
                hsig = hp_signature(st)
                _pos = (st.get('map'), st.get('x'), st.get('y'))
                if _pos != last_pos:
                    last_pos = _pos
                    time.sleep(0.2)
                    continue
                # 当前伤害独立刷新：只在「会影响伤害的输入」变化时才重算。
                # 之前每秒都算一次（9 只怪 → 每秒 9 次求值），求值端点被塞满，
                # 超时就退回别的来源，表现就是「伤害会飘」。
                try:
                    if time.time() - globals().get('_last_emit', 0) > 1.0:
                        _esig = (st.get('map'), tuple(st.get('equips') or []),
                                 st.get('level'), st.get('atk'), st.get('defv'),
                                 st.get('slots'), st.get('x'), st.get('y'))
                        if _esig != globals().get('_emit_sig'):
                            globals()['_emit_sig'] = _esig
                            globals()['_last_emit'] = time.time()
                            _ev = gear_calc.monster_events(st)
                            _cur = [int(x) for x in (st.get('equips') or [])]
                            _sl = int(st.get('slots') or 2)
                            if _ev:
                                gear_calc._emit_current(st, _ev, _cur, _sl)
                except Exception:
                    pass
                if time.time() - last_run > 30 and not os.path.exists(
                        os.path.join(live.IO, 'calc.lock')):
                    try:
                        import calc_server
                        calc_server.suspend()
                    except Exception:
                        pass
                if time.time() - last_run > 120:
                    last_sig = None
                # 没怪是合法空结果，不记 last_sig（来怪后签名一变还要算），只短冷却
                _nomob_cool = (
                    sig == last_nomob_sig and time.time() < last_nomob_until)
                # 结果仍有效（签名没变且上次刷新成功）时定期 touch 一次结果文件：
                # live.py 的 gear_file_line 有 120 秒时效，长时间站着不动会把好结果丢掉，
                # 面板就退化成「当前已最优」。签名没变 ⇒ 结果确实仍然有效。
                try:
                    if (last_sig and sig == last_sig
                            and time.time() - globals().get('_last_touch', 0) > 30):
                        _out = os.path.join(live.IO, 'dsh_gear.txt')
                        if os.path.exists(_out):
                            os.utime(_out, None)
                            globals()['_last_touch'] = time.time()
                except OSError:
                    pass
                if sig and sig != last_sig and not _nomob_cool:
                    # 防抖、refresh、cross_exact 都可能耗时数十秒，前后各喂一次心跳，
                    # 避免 watchdog 因 watch_beat.txt 超过 300 秒而杀掉本进程
                    beat()
                    # 防抖：等状态稳定 1.2 秒再算，避免连续换装触发多次计算
                    _stable_sig = sig
                    _stable_at = time.time()
                    _deadline = _stable_at + 6.0
                    while time.time() < _deadline:
                        time.sleep(0.3)
                        _st2 = live.read_state()
                        _s2 = signature(_st2)
                        if _s2 != _stable_sig:
                            _stable_sig = _s2
                            _stable_at = time.time()
                            continue
                        if time.time() - _stable_at >= 1.2:
                            break
                    beat()
                    st2 = live.read_state()
                    if signature(st2) != _stable_sig:
                        continue
                    sig = _stable_sig
                    log('refresh start map=%s' % st.get('map'))
                    beat()
                    try:
                        rows = gear_calc.refresh(quiet=True)
                        log('refresh done rows=%d' % len(rows or []))
                    except Exception as exc:
                        log('refresh error: %s' % exc)
                        rows = []
                    beat()
                    last_run = time.time()
                    try:
                        import cross_exact
                        mid_now = st.get('map')
                        if mid_now != globals().get('_last_cross_map') or time.time() - globals().get('_last_cross_at', 0) > 120:
                            beat()
                            cross_exact.main()
                            beat()
                            globals()['_last_cross_map'] = mid_now
                            globals()['_last_cross_at'] = time.time()
                    except Exception:
                        pass
                    if rows:
                        last_sig = sig
                        log('已更新 %d 条最优' % len(rows))
                    elif os.path.exists(os.path.join(gear_calc.IO, 'calc.lock')):
                        log('另一计算进行中，稍后重试')
                    else:
                        _nomob = False
                        try:
                            _nomob = not gear_calc.monster_events(st2)
                        except Exception:
                            _nomob = False
                        if _nomob:
                            last_nomob_sig = sig
                            last_nomob_until = time.time() + 8.0
                            log('当前地图没有怪物，8 秒后再看')
                        else:
                            log('计算失败（无结果）')
            else:
                last_sig = None
                last_hp = None
                last_nomob_until = 0.0
        except Exception as exc:
            log('错误：%s' % exc)
        time.sleep(0.2)


if __name__ == '__main__':
    main()
