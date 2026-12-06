"""纯外置面板：读 dsh_next.txt，显示在置顶小窗口里。

用法：
    pythonw overlay.py          # 启动
    pythonw overlay.py --off    # 关闭
"""

import json
import os
import signal
import sys
import time

try:
    import tkinter as tk
    from tkinter import font as tkfont
except ImportError:
    tk = None

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

GAME = os.environ.get('MOTA_GAME') or r'C:\Users\wsc\Desktop\MagicTower'
NEXT = os.path.join(GAME, 'dsh_next.txt')
PID = os.path.join(HERE, 'overlay.pid')

COLORS = {
    'H': '#7fd4ff',
    'M': '#ffffff',
    'S': '#ffe58a',
    'G': '#ffc06b',
    'D': '#9fd6a0',
    'R': '#404040',
    'P': '#606060',
}
VERDICT_COLORS = {
    0: '#8fe38f',
    1: '#8fe38f',
    2: '#ffcf5c',
    3: '#ff9d5c',
    4: '#ff6b6b',
    5: '#8fd6ff',
}


def read_lines():
    """读面板文本；读失败返回 None（上层保留上一帧，避免整窗变空白）。"""
    try:
        with open(NEXT, encoding='utf-8', errors='replace') as f:
            return [ln.rstrip('\n') for ln in f]
    except OSError:
        return None


class Overlay:
    def __init__(self, root):
        self.root = root
        root.overrideredirect(True)
        root.attributes('-topmost', True)
        try:
            root.attributes('-alpha', 0.86)
        except tk.TclError:
            pass
        root.configure(bg='#101418')
        sw = root.winfo_screenwidth()
        sh = root.winfo_screenheight()
        w, h = 480, min(600, int(sh * 0.66))
        root.geometry('%dx%d+%d+%d' % (w, h, sw - w - 24, 80))

        f_name = tkfont.Font(family='Microsoft YaHei', size=10)
        f_body = tkfont.Font(family='Microsoft YaHei', size=9)

        self.frame = tk.Frame(root, bg='#101418')
        self.frame.pack(fill='both', expand=True, padx=6, pady=6)
        self.text = tk.Text(self.frame, wrap='char', bg='#101418', fg='#ffffff',
                            bd=0, highlightthickness=0, font=f_body,
                            padx=4, pady=2, spacing1=1, spacing3=1)
        self.text.pack(fill='both', expand=True)
        self.text.tag_configure('H', foreground=COLORS['H'], font=f_name)
        self.text.tag_configure('M', foreground=COLORS['M'], font=f_name)
        self.text.tag_configure('S', foreground=COLORS['S'])
        self.text.tag_configure('G', foreground=COLORS['G'])
        self.text.tag_configure('D', foreground=COLORS['D'])
        self.text.tag_configure('R', foreground=COLORS['R'])
        for k, c in VERDICT_COLORS.items():
            self.text.tag_configure('V%d' % k, foreground=c)
        self.text.configure(state='disabled')

        # 拖动
        self._drag = None
        for wgt in (root, self.frame, self.text):
            wgt.bind('<Button-1>', self._start_drag)
            wgt.bind('<B1-Motion>', self._do_drag)
            wgt.bind('<Button-3>', lambda e: self.root.destroy())

        self.last = None
        self._tick()

    def _start_drag(self, e):
        self._drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def _do_drag(self, e):
        if self._drag:
            self.root.geometry('+%d+%d' % (e.x_root - self._drag[0], e.y_root - self._drag[1]))

    def _render(self, lines):
        self.text.configure(state='normal')
        self.text.delete('1.0', 'end')
        for ln in lines:
            _stripped = ln.strip()
            if _stripped in ('R', 'P'):
                if _stripped == 'R':
                    _tail2 = self.text.get('end-3c', 'end-1c')
                    if not _tail2.endswith('\n\n'):
                        self.text.insert('end', '\n', 'R')
                continue
            if '|' not in ln:
                continue
            kind, rest = ln.split('|', 1)
            if kind == 'R':
                self.text.insert('end', '\n\n', 'R')
                continue
            if kind == 'M':
                parts = rest.split('|')
                name = parts[0] if parts else ''
                dmg = parts[1] if len(parts) > 1 else ''
                verdict = parts[2] if len(parts) > 2 else ''
                ci = parts[3] if len(parts) > 3 else '0'
                suffix = parts[4] if len(parts) > 4 else ''
                self.text.insert('end', '%s' % name, 'M')
                if dmg:
                    self.text.insert('end', '  ' + dmg, 'V%s' % ci)
                if verdict:
                    self.text.insert('end', '  ' + verdict, 'V%s' % ci)
                if suffix:
                    self.text.insert('end', '  ' + suffix, 'P')
                self.text.insert('end', '\n')
            elif kind == 'G':
                parts = rest.split('|')
                label = parts[1] if len(parts) > 1 else ''
                dmg = parts[2] if len(parts) > 2 else ''
                gap = parts[3] if len(parts) > 3 else ''
                ci = parts[4] if len(parts) > 4 else '0'
                self.text.insert('end', label, 'G')
                if dmg:
                    self.text.insert('end', '  ' + dmg, 'V%s' % ci)
                if gap:
                    self.text.insert('end', '  (' + gap + ')', 'V%s' % ci)
                self.text.insert('end', '\n')
            else:
                tag = kind if kind in COLORS else 'S'
                if kind in ('H', 'P'):
                    try:
                        _tail2 = self.text.get('end-3c', 'end-1c')
                    except tk.TclError:
                        _tail2 = ''
                    if self.text.get('1.0', 'end-1c').strip() and not _tail2.endswith('\n\n'):
                        self.text.insert('end', '\n')
                self.text.insert('end', rest + '\n', tag)
        self.text.configure(state='disabled')

    def _tick(self):
        lines = read_lines()
        if lines is None:
            # 读失败保留上一帧；live.py 是 .tmp + os.replace 原子写，正常不会读到半行
            self.root.after(400, self._tick)
            return
        sig = '\n'.join(lines)
        if sig != self.last:
            self.last = sig
            self._render(lines)
        self.root.after(400, self._tick)


def _single_instance():
    """用命名互斥体保证只开一个窗口。"""
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.CreateMutexW(None, False, 'MotaOverlaySingleInstance')
        if k32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
            return None
        return h
    except Exception:
        return True


def _kill_existing():
    """--off：结束已运行的窗口；pid 失效或没有权限时静默跳过。"""
    try:
        with open(PID, encoding='ascii') as f:
            pid = int(f.read().strip())
    except (OSError, ValueError):
        return
    if pid <= 0:
        return
    try:
        # Windows 上 os.kill(pid, SIGTERM) 等价 TerminateProcess
        os.kill(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError):
        pass
    except OSError:
        pass


def main():
    if '--off' in sys.argv:
        # --off 必须在抢互斥体之前处理：已有实例时抢不到互斥体会直接 return，
        # 后面的 --off 分支永远走不到，也就关不掉窗口
        _kill_existing()
        try:
            os.remove(PID)
        except OSError:
            pass
        return 0
    if tk is None:
        print('缺少 tkinter')
        return 1
    _mutex = _single_instance()
    if _mutex is None:
        return 0
    root = tk.Tk()
    Overlay(root)
    with open(PID, 'w', encoding='ascii') as f:
        f.write(str(os.getpid()))
    root.mainloop()
    try:
        os.remove(PID)
    except OSError:
        pass
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
