# -*- coding: utf-8 -*-
"""位网格控件：一排位方块 + 列高亮 + 进位弧形箭头。

负责人：聂莹莹（分支 feature/canvas-render）

设计成**通用控件**：一次传入若干行 (标签, 位列表)，由它负责排版与绘制。
这样「四码对照」（4 行）和「逐位加法」（3 行）可以共用同一份绘制代码。

绘制要点：
    1. 位方块等宽等距，数字用等宽字体，垂直水平居中；
    2. 符号位（最左一格）永远红色描边；
    3. 当前列淡蓝底 + 加粗边框；
    4. 进位箭头用 create_line(smooth=True) 画二次曲线，方向向左。
"""

import tkinter as tk

from .. import theme

COLOR_PANEL = theme.COLORS["panel"]
COLOR_TEXT = theme.COLORS["text"]
COLOR_MUTED = theme.COLORS["muted"]
COLOR_PRIMARY = theme.COLORS["primary"]
COLOR_PRIMARY_L = theme.COLORS["primary_light"]
COLOR_DANGER = theme.COLORS["danger"]
COLOR_DANGER_L = theme.COLORS["danger_light"]
COLOR_BORDER = theme.COLORS["border"]
COLOR_EMPTY = "#F4F6F9"


class BitGrid(tk.Frame):
    """位网格。

    Args:
        cell_w: 单个位方块的最大宽度（空间不够时会自动缩小）。
        cell_h: 位方块高度。
        gap: 方块间距。
        band: 顶部「进位箭头带」的高度；0 表示不画箭头带。
    """

    def __init__(self, master, cell_w=56, cell_h=40, gap=8, band=0,
                 row_gap=10, **kwargs):
        super().__init__(master, bg=COLOR_PANEL, **kwargs)
        self.base_cell_w = cell_w
        self.cell_h = cell_h
        self.gap = gap
        self.band = band
        self.row_gap = row_gap

        self.canvas = tk.Canvas(self, bg=COLOR_PANEL, highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._draw())

        self._data = None
        self._empty_text = "尚未生成，请点击左侧「生成 / 重置」"

    # ------------------------------------------------------------ 对外
    def render(self, rows, highlight=(), carry_bits=(), column=None,
               sign_warn=True):
        """重绘。

        Args:
            rows: [(标签, 位列表)]；位列表为 None 时该行画成「不可表示」。
            highlight: 需要高亮的**位序号**集合（0 为最低位）。
            carry_bits: 需要画进位箭头的位序号集合（该位的进位输出为 1）。
            column: 当前正在计算的位序号，用于整列高亮。
            sign_warn: 是否把最高位当符号位描红。
        """
        self._data = {
            "rows": list(rows),
            "highlight": set(highlight or ()),
            "carry_bits": set(carry_bits or ()),
            "column": column,
            "sign_warn": sign_warn,
        }
        self._draw()

    def clear(self, text=None):
        self._data = None
        self._empty_text = text or "尚未生成"
        self._draw()

    # ------------------------------------------------------------ 绘制
    def _draw(self):
        c = self.canvas
        c.delete("all")

        w, h = c.winfo_width(), c.winfo_height()
        if w <= 1 or h <= 1:
            return

        if not self._data:
            c.create_text(w / 2, h / 2, text=self._empty_text,
                          fill=COLOR_MUTED, font=theme.ui_font(self, "small"))
            return

        rows = self._data["rows"]
        n = next((len(bits) for _, bits in rows if bits), 0)
        if not n:
            return

        label_w = 64
        pad = 6
        avail = max(80, w - 2 * pad - label_w)

        # 先按默认间距算；放不下就依次收缩间距（16 位 + 窄窗口时会发生，Issue #9）
        gap = self.gap
        cw = (avail - (n - 1) * gap) / n
        for g in (self.gap, 6, 4, 2):
            candidate = (avail - (n - 1) * g) / n
            gap, cw = g, candidate
            if candidate >= 14:
                break
        cw = max(8, min(self.base_cell_w, cw))
        total_w = n * cw + (n - 1) * gap
        x0 = pad + label_w + max(0, (avail - total_w) / 2)

        row_top = 6 + (self.band or 0)
        row_gap = self.row_gap

        # 高度不够时等比缩小格子，而不是让内容被裁掉（Issue #9）。
        # 底部留 16px 给 b7…b0 的位号。
        avail_h = h - row_top - 16
        cell_h = min(self.cell_h, (avail_h - (len(rows) - 1) * row_gap) / len(rows))
        cell_h = max(12, cell_h)

        def center_x(col):
            return x0 + col * (cw + gap) + cw / 2

        # ---- 进位箭头带 ----
        if self.band:
            self._draw_carries(n, x0, cw, gap, row_top)

        # ---- 各行 ----
        font_size = max(8, int(min(cell_h * 0.46, cw * 0.55)))
        for r, (label, bits) in enumerate(rows):
            y = row_top + r * (cell_h + row_gap)
            c.create_text(x0 - 10, y + cell_h / 2, text=label, anchor="e",
                          fill=COLOR_MUTED, font=theme.ui_font(self, "small"))

            for col in range(n):
                x = x0 + col * (cw + gap)
                self._draw_cell(x, y, cw, cell_h, col, bits, n, font_size)

        # ---- 位序号（画在最后一行下方）----
        last_bottom = row_top + len(rows) * (cell_h + row_gap) - row_gap
        # 格子很窄时（16 位 + 窄窗口），位号会挤成一串，隔几个标一次
        idx_font = (theme.FONT_MONO, max(6, min(8, int(cw * 0.45))))
        every = 1 if (cw + gap) >= 24 else (2 if (cw + gap) >= 14 else 4)
        for col in range(n):
            bit = n - 1 - col
            if every > 1 and bit % every != 0:
                continue
            c.create_text(center_x(col), last_bottom + 14, text=f"b{bit}",
                          fill=COLOR_MUTED, font=idx_font)

    def _draw_cell(self, x, y, cw, cell_h, col, bits, n, font_size):
        """画一格。

        注意两种“编号”的区别：
            col          画布上的列号，0 是最左边（符号位）
            bit = n-1-col 逻辑位序号，0 是最低位 b0
        位列表 ``bits`` 的下标是 col（索引 0 为符号位）。
        """
        c = self.canvas
        bit = n - 1 - col
        is_sign = (col == 0) and self._data["sign_warn"]
        is_hl = (bit in self._data["highlight"]) or (bit == self._data["column"])
        unavailable = bits is None

        if unavailable:
            fill, outline, width = COLOR_EMPTY, COLOR_BORDER, 1
        elif is_sign:
            fill, outline, width = COLOR_DANGER_L, COLOR_DANGER, 3
        elif is_hl:
            fill, outline, width = COLOR_PRIMARY_L, COLOR_PRIMARY, 3
        else:
            fill, outline, width = COLOR_PANEL, COLOR_PRIMARY, 1

        c.create_rectangle(x, y, x + cw, y + cell_h,
                           fill=fill, outline=outline, width=width)
        text = "—" if unavailable else str(bits[col])
        color = COLOR_MUTED if unavailable else COLOR_TEXT
        c.create_text(x + cw / 2, y + cell_h / 2, text=text,
                      fill=color, font=(theme.FONT_MONO, font_size, "bold"))

    def _draw_carries(self, n, x0, cw, gap, row_top):
        """在第 bit 位与第 bit+1 位之间画一条向左的弧线，标签为 C{bit+1}。"""
        c = self.canvas
        y_end = row_top - 6
        lift = 22
        apex = y_end - lift
        ctrl_y = 2 * apex - y_end
        show_label = (cw + gap) >= 40      # 16 位时太挤，只画箭头不标字

        for bit in sorted(self._data["carry_bits"]):
            if bit >= n - 1:
                continue
            src_col = n - 1 - bit          # 进位来自这一列
            dst_col = src_col - 1          # 送进左边一列
            if dst_col < 0:
                continue
            x_from = x0 + src_col * (cw + gap) + cw / 2 - 6
            x_to = x0 + dst_col * (cw + gap) + cw / 2 + 6
            mid = (x_from + x_to) / 2

            c.create_line(x_from, y_end, mid, ctrl_y, x_to, y_end,
                          smooth=True, width=2, fill=COLOR_PRIMARY,
                          arrow="last", arrowshape=(8, 9, 3))
            if show_label:
                c.create_text(mid, apex - 3, text=f"C{bit + 1}", anchor="s",
                              fill=COLOR_PRIMARY,
                              font=(theme.FONT_UI, 8, "bold"))
