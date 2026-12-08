"""GLM-5.3 独立审查器（直接调 Z.AI API，绕开 DSH 插件的 bug）。

## 为什么需要这个

DSH 的 `llm-pi-ai` 插件调 `glm-5.3` 一直失败（`glm-5.3-flash` 正常），但直接打
Z.AI 端点三个都返回 200。实测原因：两者都是**推理模型**，`max_tokens` 太小时
`reasoning_content` 会把额度吃满、`content` 是空的——插件大概探测时拿到空正文
就判模型不可用。

所以这里直接用 HTTP 调，`max_tokens` 给足。

## 用法

    # 审查当前工作区的改动（git diff + 未跟踪文件）
    python -m mota.core.tools.glm_review

    # 只审指定文件
    python -m mota.core.tools.glm_review --file mota/core/optimizer.py

    # 把任务背景一起发给它
    python -m mota.core.tools.glm_review --task "M4 单怪最优，目标是无伤优先+净蓝耗最小"

    # 只看输出不打印 token 用量
    python -m mota.core.tools.glm_review --quiet

API key 从 `ZAI_CODING_CN_API_KEY` 环境变量或 `~/.dsh/.credentials.yaml` 读，
**不会打印出来**。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

__all__ = ["main", "load_key", "call_glm", "build_prompt", "gather_diff"]

ENDPOINT = os.environ.get(
    "GLM_REVIEW_ENDPOINT",
    "https://api.z.ai/api/coding/paas/v4/chat/completions",
)
MODEL = os.environ.get("GLM_REVIEW_MODEL", "glm-5.3")

# 审查员的 system prompt：照「唱反调」的要求写，不要它夸代码。
SYSTEM_PROMPT = """你是一个极其保守的代码审查员。

规则：
1. 不要夸奖任何代码，不要总结优点。
2. 只找：会导致错误结果的问题、边界溢出、整数/浮点语义错、异常被吞、测试恒真、
   硬编码样本值、按 id 特判、数据损坏。
3. 每条问题必须给：`文件:行号` + 问题 + 建议的修法 + 严重度（阻断/中/低）。
4. 「阻断」只放会导致错误结果或数据损坏的；风格、命名、文档放「低」。
5. 如果确实没有问题，只输出一行 `LGTM`，不要编造问题。
6. 不要修改文件，不要建议「重构」这种超出范围的改动。
"""


def load_key() -> str | None:
    key = os.environ.get("ZAI_CODING_CN_API_KEY")
    if key:
        return key.strip()
    path = os.path.expanduser(r"~\.dsh\.credentials.yaml")
    if not os.path.exists(path):
        return None
    for line in open(path, encoding="utf-8", errors="replace"):
        if "ZAI" in line and ":" in line:
            value = line.partition(":")[2].strip().strip('"').strip("'")
            if value:
                return value
    return None


def _git(args: list[str]) -> str:
    try:
        out = subprocess.run(
            ["git"] + args, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60,
        )
        return out.stdout or ""
    except Exception:                                            # noqa: BLE001
        return ""


def gather_diff(files: list[str] | None = None, root: str = ".") -> str:
    """收集要审查的内容：git diff + 未跟踪文件全文。"""
    parts: list[str] = []
    if files:
        for name in files:
            path = os.path.join(root, name) if not os.path.isabs(name) else name
            if not os.path.exists(path):
                parts.append("### %s（文件不存在）" % name)
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                parts.append("### %s\n```\n%s\n```" % (name, f.read()))
        return "\n\n".join(parts)

    diff = _git(["diff", "HEAD"])
    if diff.strip():
        parts.append("### git diff（相对 HEAD）\n```diff\n%s\n```" % diff)

    # 未跟踪文件：git status --porcelain 里以 ?? 开头的
    status = _git(["status", "--porcelain"])
    for line in status.splitlines():
        if not line.startswith("?? "):
            continue
        name = line[3:].strip()
        if name.endswith("/") or "__pycache__" in name:
            continue
        path = os.path.join(root, name)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        if len(text) > 200_000:
            text = text[:200_000] + "\n...(截断)"
        parts.append("### 新增文件 %s\n```\n%s\n```" % (name, text))

    return "\n\n".join(parts)


def build_prompt(diff: str, task: str = "") -> list[dict]:
    user = []
    if task:
        user.append("任务背景：%s" % task)
    user.append("以下是待审查的改动：\n\n%s" % diff)
    user.append("请按 system prompt 的规则审查，只列问题，最后给一个 "
                "`verdict: pass` 或 `verdict: fail`。")
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "\n\n".join(user)},
    ]


def call_glm(messages: list[dict], key: str, model: str = MODEL,
             max_tokens: int = 16000, effort: str | None = "low",
             timeout: int = 300) -> dict:
    """调 GLM；返回 {'content', 'usage', 'elapsed', 'error'}。

    `effort` 是 `reasoning_effort`。实测结论（2026-12-08）：

        low      6 秒，推理 200~400 tokens，正文正常   ← 唯一实用的档位
        默认      151 秒，11998 tokens 全用在推理，正文出不来
        high      50 秒，4000 tokens 全用在推理，正文被截断
        medium    API 直接 400（不支持）

    `glm-5.3` 是「不推理到满足不罢休」的模型，做审查这种开放式任务会失控。
    所以默认用 low；需要更深时就别用这个模型，换 V4-Pro。
    """
    body = json.dumps({
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": 0.2,
        **( {"reasoning_effort": effort} if effort else {} ),
    }).encode("utf-8")
    req = urllib.request.Request(ENDPOINT, data=body, method="POST", headers={
        "Authorization": "Bearer " + key,
        "Content-Type": "application/json",
    })
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        return {"error": "HTTP %s: %s" % (exc.code, exc.read().decode("utf-8", "replace")[:400])}
    except Exception as exc:                                     # noqa: BLE001
        return {"error": "%s: %s" % (type(exc).__name__, exc)}

    try:
        choice = data["choices"][0]
        message = choice.get("message", {})
        content = (message.get("content") or "").strip()
        reasoning = message.get("reasoning_content") or ""
        return {
            "content": content,
            "reasoning_len": len(reasoning),
            "finish": choice.get("finish_reason"),
            "usage": data.get("usage", {}),
            "elapsed": time.time() - t0,
        }
    except (KeyError, IndexError, TypeError) as exc:
        return {"error": "响应格式异常：%s；raw=%s" % (exc, json.dumps(data)[:300])}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="glm_review", description="用 GLM-5.3 独立审查改动")
    parser.add_argument("--file", action="append", help="只审这个文件（可重复）")
    parser.add_argument("--task", default="", help="任务背景，会一起发给模型")
    parser.add_argument("--model", default=MODEL, help="默认 glm-5.3")
    parser.add_argument("--max-tokens", type=int, default=16000,
                        help="推理模型会先吃 reasoning，给足（默认 16000）")
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--effort", default="low",
                        help="reasoning_effort（low 是唯一实用档；默认 low）")
    parser.add_argument("--quiet", action="store_true", help="不打印用量")
    parser.add_argument("--dry-run", action="store_true", help="只打印 prompt 长度，不调 API")
    args = parser.parse_args(argv)

    key = load_key()
    if not key:
        print("找不到 ZAI_CODING_CN_API_KEY（环境变量或 ~/.dsh/.credentials.yaml）",
              file=sys.stderr)
        return 2

    diff = gather_diff(args.file, args.root)
    if not diff.strip():
        print("没有可审查的改动（git diff 为空、也没有未跟踪文件）")
        return 0

    messages = build_prompt(diff, args.task)
    if args.dry_run:
        print("prompt 长度：%d 字符" % sum(len(m["content"]) for m in messages))
        return 0

    print("# GLM 审查（model=%s，输入 %d 字符）" % (args.model, len(diff)), file=sys.stderr)
    result = call_glm(messages, key, args.model, args.max_tokens, args.effort)
    if "error" in result:
        print("调用失败：%s" % result["error"], file=sys.stderr)
        return 3

    print(result["content"] or "（模型没有输出正文，只有 reasoning）")
    if not args.quiet:
        usage = result.get("usage", {})
        print("\n---", file=sys.stderr)
        print("耗时 %.1fs  完成原因 %s  reasoning %d 字符  用量 %s"
              % (result.get("elapsed", 0), result.get("finish"),
                 result.get("reasoning_len", 0),
                 json.dumps(usage, ensure_ascii=False)),
              file=sys.stderr)
    return 0 if result["content"] else 4


if __name__ == "__main__":
    raise SystemExit(main())
