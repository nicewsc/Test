# -*- coding: utf-8 -*-
"""dsh-pet-watch - long-lived loop.

capture screen -> ask a vision model for one short line -> POST it to
dsh-pet's /dsh-pet-7340/broadcast so the pet shows it in its bubble.

Started and supervised by index.js; safe to run by hand for debugging:

    python watch_loop.py --interval 12 --base http://127.0.0.1:52051
"""
import argparse
import base64
import ctypes
import io
import json
import os
import random
import re
import signal
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import ImageGrab

DEFAULT_PERSONA = (
    "你是一只趴在桌面上的 Q 版小鲸鱼。看一眼这张屏幕截图，直接说一句不超过 25 字的中文吐槽，"
    "口语、俏皮、可以损一点但要可爱。不要分析、不要罗列备选、不要引号，只输出那句话。"
)

# Two-step: what the user is DOING, then (implicitly) what is happening ON
# screen. The comment must describe the latter, otherwise every reply is the
# useless "你在看视频" family.
SCENE_RULE = (
    "两步判断。第一步，用户此刻在做什么，从这些里挑一个：\n"
    "playing（自己在玩游戏）、watching-game（在看游戏视频或直播）、"
    "watching-show（在看番剧/影视/短视频）、watching-talk（在看聊天/访谈/讲解/课程）、"
    "coding（写代码或终端）、chatting（聊天）、drawing（绘画/设计）、"
    "browsing（浏览网页/阅读）、other。\n"
    "第二步，说一句话：必须针对画面里**正在发生的事**——谁在做什么、发生了什么、"
    "有什么具体细节（角色、地图、按钮、字幕、战况都行），不要只说「你在看视频」这种空话。\n"
    "另外给这一帧打一个 0-10 的整数 intensity：它有多值得说。0 = 静态页面/菜单/发呆，"
    "5 = 普通，10 = 高能画面/满屏弹幕/精彩操作。\n"
    "再用一句不超过 20 字的话写 gist：这一帧画面正在发生什么（谁在做什么、到了哪一步），"
    "留给下一轮的你看，用来串起前后文。\n"
    '只输出一个 JSON 对象：{"scene":"watching-game","comment":"这句话","intensity":7,'
    '"gist":"画面在发生什么"}，不要别的文字。'
)

# Every name must exist in dsh-pet's assets/webm. A missing name is a silent
# no-op on their side, so keep this list conservative.
SCENE_ANIMS = {
    "playing": ["玩游戏气急败坏", "原地蹲下玩玩具汽车"],
    "watching-game": ["玩游戏气急败坏", "悠闲哼歌"],
    "watching-show": ["悠闲哼歌", "吃白饭"],
    "watching-talk": ["轻快记录", "摇扇纳凉"],
    "coding": ["写代码"],
    "chatting": ["轻快记录", "摇扇纳凉"],
    "drawing": ["整体换装试色", "照镜子"],
    "browsing": ["轻快记录", "晨间刷牙"],
}

STOP = threading.Event()


def log(*parts):
    print(*parts, flush=True)


def _stop(_signum, _frame):
    STOP.set()


def read_key():
    env = os.environ.get("DEEPSEEK_API_KEY")
    if env and env.strip():
        return env.strip()
    path = os.path.join(os.path.expanduser("~"), ".dsh", ".credentials.yaml")
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if "DEEPSEEK_API_KEY" in line:
                return line.split(":", 1)[1].strip()
    raise SystemExit("DEEPSEEK_API_KEY not found in env or ~/.dsh/.credentials.yaml")


def grab(max_side):
    image = ImageGrab.grab(all_screens=True).convert("RGB")
    image.thumbnail((max_side, max_side))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=80)
    return base64.b64encode(buffer.getvalue()).decode(), image.size, len(buffer.getvalue())


def ask(key, b64, prompt, model, max_tokens):
    body = {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": "data:image/jpeg;base64," + b64,
                            "detail": "low",
                        },
                    },
                ],
            }
        ],
        "max_tokens": max_tokens,
        "temperature": 1.2,
    }
    request = urllib.request.Request(
        "https://api.deepseek.com/v1/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + key,
        },
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        payload = json.loads(response.read().decode("utf-8"))
    choice = payload["choices"][0]
    message = choice["message"]
    text = (message.get("content") or "").strip()
    return text, choice.get("finish_reason"), payload.get("usage", {})


def speak(base, pet, text):
    # dsh-pet 0.4.x requires `surface` on /broadcast; without it the route
    # answers 200 with ok:false and nothing is ever drawn ("surface 必填").
    # `any` matches whatever display mode the pet is configured for.
    url = (
        base.rstrip("/")
        + "/dsh-pet-7340/broadcast?pet="
        + urllib.parse.quote(pet)
        + "&surface=any"
    )
    request = urllib.request.Request(
        url,
        data=json.dumps({"text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not (isinstance(result, dict) and result.get("ok") is True):
        log("  气泡写入被拒绝: %s" % json.dumps(result, ensure_ascii=False)[:200])
    return result


def play_anim(base, pet, name):
    """Ask dsh-pet to play one named action; a bad name fails silently there."""
    try:
        url = base.rstrip("/") + "/dsh-pet-7340/anim?pet=" + urllib.parse.quote(pet)
        request = urllib.request.Request(
            url,
            data=json.dumps({"name": name}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=8) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as error:  # noqa: BLE001
        return {"ok": False, "error": str(error)}


def parse_reply(raw):
    """Return (scene, comment, intensity).

    The model is asked for JSON, but a bare sentence must still work: treat any
    reply without a usable object as `other` plus the whole text. `intensity` is
    None when absent, so callers can tell "0" from "not reported".
    """
    text = (raw or "").strip()
    if not text:
        return "other", "", None, ""

    def to_intensity(value):
        if isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            return max(0, min(10, int(value)))
        if isinstance(value, str) and value.strip().isdigit():
            return max(0, min(10, int(value.strip())))
        return None

    def from_object(candidate):
        try:
            obj = json.loads(candidate)
        except Exception:  # noqa: BLE001
            return None
        if isinstance(obj, dict):
            comment = str(obj.get("comment") or "").strip()
            if comment:
                return (
                    str(obj.get("scene") or "other"),
                    comment,
                    to_intensity(obj.get("intensity")),
                    str(obj.get("gist") or "").strip()[:60],
                )
        return None

    direct = from_object(text)
    if direct:
        return direct

    # Tolerate code fences and leading prose around the object.
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        nested = from_object(match.group(0))
        if nested:
            return nested

    return "other", text, None, ""


def memory_block(recent, limit):
    """Render the last few lines the pet said, as a do-not-repeat instruction."""
    if limit <= 0 or not recent:
        return ""
    lines = recent[-limit:]
    return "你刚才说过这些，不要重复，也不要用不同说法讲同一件事：\n" + "\n".join(
        "- " + line for line in lines
    )


def observations_block(seen, limit):
    """Render what the pet saw in the last few frames, so it can follow the arc."""
    if limit <= 0 or not seen:
        return ""
    lines = seen[-limit:]
    numbered = "\n".join("%d. %s" % (i + 1, line) for i, line in enumerate(lines))
    return "你刚才看到的（越往下越近）：\n" + numbered


_BROWSER_PROCS = {
    "msedge.exe",
    "chrome.exe",
    "firefox.exe",
    "brave.exe",
    "opera.exe",
    "vivaldi.exe",
}


def _window_title(user32, hwnd):
    length = user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value.strip()


def _window_process(user32, kernel32, hwnd):
    pid = ctypes.c_ulong()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if not pid.value:
        return ""
    handle = kernel32.OpenProcess(0x1000, False, pid.value)  # QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(260)
        size = ctypes.c_ulong(260)
        if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return buf.value.rsplit("\\", 1)[-1].lower()
    finally:
        kernel32.CloseHandle(handle)
    return ""


_TITLE_TAILS = (
    "\u200b",
    " 和另外",
    " - Microsoft Edge",
    " - Microsoft​ Edge",
    " - Google Chrome",
    " - Mozilla Firefox",
    " - 个人",
    " - Profile ",
)


def clean_title(raw):
    """Strip browser chrome: tab counts, profile names, zero-width joiners."""
    text = raw or ""
    changed = True
    while changed:
        changed = False
        for tail in _TITLE_TAILS:
            index = text.find(tail)
            if index > 0:
                text = text[:index]
                changed = True
    return text.strip()[:150]


def browser_title():
    """Title of the visible browser window, focused or not.

    Focus is not attention: the user may be typing in DSH while a stream keeps
    playing behind it. Prefer the focused browser, else the first visible one.
    """
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32

        focused = user32.GetForegroundWindow()
        if focused and _window_process(user32, kernel32, focused) in _BROWSER_PROCS:
            found = _window_title(user32, focused)
            if found:
                return clean_title(found)

        hits = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def visit(hwnd, _param):
            if user32.IsWindowVisible(hwnd):
                if _window_process(user32, kernel32, hwnd) in _BROWSER_PROCS:
                    text = _window_title(user32, hwnd)
                    if text:
                        hits.append(text)
                        return False
            return True

        user32.EnumWindows(visit, 0)
        return clean_title(hits[0]) if hits else ""
    except Exception:  # noqa: BLE001 - non-Windows or no permission
        return ""


def foreground_process():
    """Executable name of the focused window's process, lowercased."""
    try:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""
        return _window_process(user32, kernel32, hwnd)
    except Exception:  # noqa: BLE001
        return ""


def current_context_title():
    """What the user is attending to right now.

    A visible browser does not mean the user is watching it: games and editors
    own the focus. Only when DSH itself is focused does a background stream
    still count, because that is the one case where the user is conversing with
    the pet while a video plays behind it.
    """
    focused = foreground_title()
    process = foreground_process()

    if process in _BROWSER_PROCS:
        return focused

    if "deepseek harness" in focused.lower() or "dsh" in process:
        return browser_title() or focused

    return focused


def foreground_title():
    """Title of the window the user is actually looking at.

    Platform-agnostic on purpose: a Bilibili tab, a Douyu tab, a game, or the
    IDE all answer "what is the user doing right now" without knowing anything
    about the site. Returns '' when it cannot be read.
    """
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return ""
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return ""
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        return buf.value.strip()[:150]
    except Exception:  # noqa: BLE001 - non-Windows or no permission
        return ""


def read_page_context(port):
    """Ask the plugin for the tab title the browser extension last reported."""
    try:
        url = "http://127.0.0.1:%d/dsh-pet-watch/context" % port
        with urllib.request.urlopen(url, timeout=3) as response:
            data = json.loads(response.read().decode("utf-8"))
        if isinstance(data, dict) and data.get("title"):
            return data
    except Exception:  # noqa: BLE001 - context is optional
        pass
    return None


def read_anim(base, pet):
    """Return (counter, name) of the pet's last requested action, or (None, None).

    dsh-pet writes this leaf only when someone plays an action on purpose, so a
    changing counter means the user just asked for one. It does not describe
    what is currently playing.
    """
    try:
        url = base.rstrip("/") + "/dsh-pet-7340/state"
        with urllib.request.urlopen(url, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        leaf = (payload.get("pets") or {}).get(pet) or {}
        anim = leaf.get("anim") or {}
        data = anim.get("data")
        name = data.get("name") if isinstance(data, dict) else None
        return anim.get("counter"), name
    except Exception:  # noqa: BLE001 - a missing state must not kill the loop
        return None, None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=float, default=12)
    parser.add_argument("--pet", default="main")
    parser.add_argument("--base", default="http://127.0.0.1:52051")
    parser.add_argument("--persona", default="")
    parser.add_argument("--max-side", type=int, default=1280)
    parser.add_argument("--model", default="deepseek-flash")
    parser.add_argument("--anim-cooldown", type=float, default=25.0)
    parser.add_argument("--speak-chance", type=float, default=45.0)
    parser.add_argument("--max-silence", type=float, default=60.0)
    parser.add_argument("--scene-anims", type=int, default=1)
    parser.add_argument("--memory", type=int, default=5)
    parser.add_argument("--danmaku-port", type=int, default=7788)
    parser.add_argument("--game-anims", type=int, default=1)
    args = parser.parse_args()

    persona = args.persona.strip() or DEFAULT_PERSONA
    key = read_key()

    signal.signal(signal.SIGINT, _stop)
    try:
        signal.signal(signal.SIGTERM, _stop)
    except (ValueError, AttributeError):
        pass

    log(
        "loop start: interval=%.1fs pet=%s base=%s model=%s"
        % (args.interval, args.pet, args.base, args.model)
    )

    last_text = ""
    last_anim = None
    last_spoke_at = time.time()
    cooldown_until = 0.0
    recent = []
    observations = []
    last_page_title = ""
    effective_chance = args.speak_chance
    while not STOP.is_set():
        started = time.time()
        try:
            # dsh-pet plays a whisper animation on every say, which cancels
            # whatever action the user started. Back off while they are using one.
            counter, anim_name = read_anim(args.base, args.pet)
            if counter is not None:
                if last_anim is None:
                    last_anim = counter
                elif counter != last_anim:
                    last_anim = counter
                    cooldown_until = time.time() + args.anim_cooldown
                    log("检测到点播动作 %s，暂停 %.0f 秒" % (anim_name or "?", args.anim_cooldown))
            if time.time() < cooldown_until:
                log("动作播放中，跳过本轮（剩 %.0fs）" % (cooldown_until - time.time()))
                STOP.wait(max(0.5, args.interval - (time.time() - started)))
                continue

            # Speak rhythm: skip this sample by chance, but never past max silence.
            silent_for = time.time() - last_spoke_at
            forced = args.max_silence > 0 and silent_for >= args.max_silence
            if not forced and random.random() * 100.0 >= effective_chance:
                log("本轮不说（概率 %.0f%%，已沉默 %.0fs）" % (effective_chance, silent_for))
                STOP.wait(max(0.5, args.interval - (time.time() - started)))
                continue

            b64, size, nbytes = grab(args.max_side)
            prompt = persona + "\n\n" + SCENE_RULE
            page = read_page_context(args.danmaku_port)
            title = current_context_title()
            if not title and page:
                title = str(page.get("title", ""))[:120]
            if title:
                if title != last_page_title:
                    last_page_title = title
                    log("当前窗口: " + title)
                prompt = prompt + "\n\n你正在看的窗口标题：" + title
            seen = observations_block(observations, args.memory)
            if seen:
                prompt = prompt + "\n\n" + seen
            memory = memory_block(recent, args.memory)
            if memory:
                prompt = prompt + "\n\n" + memory
            text, finish, usage = ask(key, b64, prompt, args.model, 2000)
            if not text and finish == "length":
                text, finish, usage = ask(key, b64, prompt, args.model, 3000)
            scene, comment, intensity, gist = parse_reply(text)
            if gist:
                observations.append(gist)
                if len(observations) > 40:
                    observations = observations[-40:]
            stamp = time.strftime("%H:%M:%S")
            if comment and comment != last_text:
                result = speak(args.base, args.pet, comment)
                last_text = comment
                last_spoke_at = time.time()
                recent.append(comment)
                if len(recent) > 40:
                    recent = recent[-40:]
                log(
                    "[%s] (%s, i=%s) %s  -> %s"
                    % (
                        stamp,
                        scene,
                        intensity if intensity is not None else "?",
                        comment,
                        result,
                    )
                )
                if args.scene_anims and scene in SCENE_ANIMS:
                    if scene == "playing" and not args.game_anims:
                        log("  游戏场景，按设置跳过动作（只说话）")
                    else:
                        # dsh-pet polls `say` about once a second and starts its
                        # whisper clip then; waiting avoids being overwritten.
                        time.sleep(1.2)
                        anim = random.choice(SCENE_ANIMS[scene])
                        played = play_anim(args.base, args.pet, anim)
                        log("  场景动作 %s -> %s %s" % (scene, anim, played))
                        # Our own /anim write bumps the same counter a user click
                        # does; consume it so the next round does not go into
                        # avoidance for an action we started ourselves.
                        fresh, _ = read_anim(args.base, args.pet)
                        if fresh is not None:
                            last_anim = fresh
            elif comment:
                log("[%s] 重复，跳过" % stamp)
            else:
                log("[%s] 空回复 finish=%s" % (stamp, finish))

            # Adaptive cadence: a hot frame raises the chance next round, a quiet
            # one lowers it. A base of 100 means "always", so leave it alone.
            if intensity is not None and args.speak_chance < 100:
                effective_chance = max(
                    10.0, min(95.0, args.speak_chance + (intensity - 5) * 8.0)
                )
                log("  intensity=%s -> 下轮概率 %.0f%%" % (intensity, effective_chance))
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", "replace")[:200]
            log("http error %s: %s" % (error.code, body))
        except Exception as error:  # noqa: BLE001 - the loop must survive anything
            log("error: %s: %s" % (type(error).__name__, error))

        STOP.wait(max(0.5, args.interval - (time.time() - started)))


if __name__ == "__main__":
    main()
