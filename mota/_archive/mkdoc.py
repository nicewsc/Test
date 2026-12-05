import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
r = subprocess.run([sys.executable, os.path.join(HERE, "story.py")],
                   capture_output=True, text=True, encoding="utf-8")
fence = "`" * 3
head = ("# 剧情推进顺序（由数据推导）\n\n"
        "> 规则：无门传送直接可达；受限传送需对应开关；开关在其所在图可达时被触发。\n\n")
with open(os.path.join(HERE, "out", "story_order.md"), "w", encoding="utf-8") as f:
    f.write(head + fence + "\n" + r.stdout + fence + "\n")
print("written", len(r.stdout))
