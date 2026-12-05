"""给游戏内指令通道发命令：python cmd.py "gold:+615" "var:385=800" """

import os
import sys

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
    with open(path, 'w', encoding='ascii') as f:
        f.write('TOKEN ' + tok + '\n' + '\n'.join(commands))
    print('已写入 %d 条命令（token 前缀已加）' % len(commands))
    return 0


if __name__ == '__main__':
    raise SystemExit(send(sys.argv[1:]))
