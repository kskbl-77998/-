# -*- coding: utf-8 -*-
"""数轴控件：显示补码可表示区间，结果越界时红点跳出。

负责人：聂莹莹（分支 feature/canvas-render）
"""

import tkinter as tk

from .. import theme

COLOR_PANEL = theme.COLORS["panel"]
COLOR_TEXT = theme.COLORS["text"]
COLOR_MUTED = theme.COLORS["muted"]
COLOR_PRIMARY = theme.COLORS["primary"]
COLOR_DANGER = theme.COLORS["danger"]


class NumberLine(tk.Frame):
    """数值区间数轴。"""

    def __init__(self, master, height=92, **kwargs):
        super().__init__(master, bg=COLOR_PANEL, **kwargs)
        self.canvas = tk.Canvas(self, height=height, bg=COLOR_PANEL,
                                highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._draw())
        self._data = None

    # ------------------------------------------------------------ 对外
    def render(self, width, value, overflowed=False, math_value=None):
        """重绘数轴。

        Args:
            width: 字长，决定区间 [−2^(n−1), 2^(n−1)−1]。
            value: 机器结果的真值（一定落在区间内）。
            overflowed: 是否溢出；溢出时在越界一侧画红色向外箭头。
            math_value: 数学结果，用于说明「应该等于多少」。
        """
        self._data = {
            "width": width,
            "value": value,
            "overflowed": overflowed,
            "math_value": math_value,
        }
        self._draw()

    def clear(self):
        self._data = None
        self._draw()

    # ------------------------------------------------------------ 绘制
    def _draw(self):
        c = self.canvas
        c.delete("all")

        w = c.winfo_width()
        h = int(c.winfo_height())
        if w <= 1:
            return

        if not self._data:
            c.create_text(w / 2, h / 2, text="数轴：生成后显示结果落点",
                          fill=COLOR_MUTED, font=theme.ui_font(self, "small"))
            return

        n = self._data["width"]
        lo, hi = -(1 << (n - 1)), (1 << (n - 1)) - 1
        left, right = 46, w - 46
        y = min(h - 20, h // 2 + 10)

        def to_x(v):
            """真值 → 画布 x 坐标（线性映射）。"""
            return left + (v - lo) / (hi - lo) * (right - left)

        # 轴线
        c.create_line(left - 12, y, right + 12, y, fill=COLOR_MUTED, width=2)

        # 刻度：两端 + 三个等分点
        step = 1 if n == 4 else (64 if n == 8 else 16384)
        ticks = [lo] + [lo + step * k for k in (1, 2, 3)] + [hi]
        seen = set()
        for v in ticks:
            if v in seen or v < lo or v > hi:
                continue
            seen.add(v)
            x = to_x(v)
            c.create_line(x, y - 5, x, y + 5, fill=COLOR_MUTED, width=2)
            c.create_text(x, y + 16, text=str(v), fill=COLOR_MUTED,
                          font=(theme.FONT_MONO, 8))

        # 结果落点
        v = self._data["value"]
        x = to_x(v)
        c.create_oval(x - 6, y - 6, x + 6, y + 6,
                      fill=COLOR_DANGER if self._data["overflowed"] else COLOR_PRIMARY,
                      outline="")
        result_label = c.create_text(
            x, y - 14, text=f"机器结果 {v}", anchor="s",
            fill=COLOR_DANGER if self._data["overflowed"] else COLOR_PRIMARY,
            font=theme.ui_font(self, "small", bold=True))
        # 结果靠近两端时（如 16 位的 −32768），文字会顶出画布，往里挪一点（Issue #9）
        _clamp_text(c, result_label, w)

        # 溢出：箭头画在越界那一侧；文字统一放到画布顶部居中，
        # 避免和「机器结果」挤在一起（Issue #9）
        if self._data["overflowed"]:
            math_v = self._data["math_value"]
            to_right = math_v > hi
            base_x = right if to_right else left
            tip_x = base_x + (26 if to_right else -26)
            c.create_line(base_x, y - 22, tip_x, y - 22,
                          fill=COLOR_DANGER, width=2,
                          arrow="last", arrowshape=(8, 9, 3))
            overflow_label = c.create_text(
                w / 2, 3, text=f"数学结果 {math_v}（越界）",
                anchor="n", fill=COLOR_DANGER,
                font=(theme.FONT_UI, 8))
            _clamp_text(c, overflow_label, w)


def _clamp_text(canvas, item, width, margin=4):
    """把越界的文字水平挪回画布内。"""
    box = canvas.bbox(item)
    if not box:
        return
    if box[0] < margin:
        canvas.move(item, margin - box[0], 0)
    elif box[2] > width - margin:
        canvas.move(item, (width - margin) - box[2], 0)
