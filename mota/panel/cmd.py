"""给游戏内指令通道发命令：python cmd.py "gold:+615" "var:385=800" """

import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import live  # noqa: E402

IO = getattr(live, 'IO', r'C:\Users\wsc\Desktop\MagicTower\helper\io')


def send(commands):
    tok = live.ensure_cmd_token()
    if not tok:
        print('无法创建令牌文件')
        return 1
    if not commands:
        print('用法: python cmd.py "gold:+615" "var:385=800"')
        return 2
    path = os.path.join(IO, 'dsh_cmd.txt')
    # 原子写：先写临时文件再替换，避免游戏侧轮询到半行命令
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='ascii') as f:
        f.write('TOKEN ' + tok + '\n' + '\n'.join(commands))
    # 游戏侧可能正打开 dsh_cmd.txt（读完才删），替换会短暂失败，重试几次
    last = None
    for _ in range(6):
        try:
            os.replace(tmp, path)
            last = None
            break
        except OSError as exc:
            last = exc
            time.sleep(0.05)
    if last is not None:
        try:
            os.remove(tmp)
        except OSError:
            pass
        print('写入命令失败：%s' % last)
        return 1
    print('已写入 %d 条命令（token 前缀已加）' % len(commands))
    return 0


if __name__ == '__main__':
    raise SystemExit(send(sys.argv[1:]))
