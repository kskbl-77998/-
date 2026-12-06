# -*- coding: utf-8 -*-
"""控制条：字长选择、操作数输入、运算选择、播放控制。

负责人：聂莹莹（分支 feature/ui-layout）
"""

import tkinter as tk
from tkinter import ttk

from .. import theme


class ControlPanel(tk.Frame):
    """左侧参数与播放控制。

    对外只暴露四个动作（生成 / 单步 / 自动 / 重置）与三个读取方法，
    具体怎么算交给 app.py，这里不碰算法。
    """

    def __init__(self, master, on_generate=None, on_step=None, on_auto=None,
                 on_reset=None, on_width_change=None, **kwargs):
        super().__init__(master, bg=theme.COLORS["primary_light"], **kwargs)
        self.configure(width=theme.SIZES["left_w"])
        self.pack_propagate(False)

        self.on_generate = on_generate
        self.on_step = on_step
        self.on_auto = on_auto
        self.on_reset = on_reset
        self.on_width_change = on_width_change

        self.var_width = tk.IntVar(value=8)
        self.var_op = tk.StringVar(value="+")
        self.var_x = tk.StringVar(value="-5")
        self.var_y = tk.StringVar(value="12")
        self.var_delay = tk.DoubleVar(value=0.8)

        self._inputs = []          # 播放中需要禁用的控件
        self._build_scroll_area()
        self._build()

    def _build_scroll_area(self):
        """左栏内容放进可滚动 Canvas。

        窗口变矮时（如 1024×768）左栏内容会超出可视高度，
        固定布局会把「当前步骤」压成一条缝（Issue #9）；滚动是通用解法。
        """
        self._canvas = tk.Canvas(self, bg=theme.COLORS["primary_light"],
                                 highlightthickness=0, bd=0)
        self._scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL,
                                        command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=self._scrollbar.set)

        self._scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self._canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.inner = tk.Frame(self._canvas, bg=theme.COLORS["primary_light"])
        self._win = self._canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_inner_configure)
        self._canvas.bind("<Configure>", self._on_canvas_configure)

    def _on_inner_configure(self, _event=None):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self._canvas.itemconfigure(self._win, width=event.width)

    # ------------------------------------------------------------ 构建
    def _build(self):
        bg = theme.COLORS["primary_light"]
        root = self.inner          # 所有控件挂在可滚动的 inner 上

        tk.Label(root, text="① 参数与输入",
                 font=theme.ui_font(self.master, "section", bold=True),
                 fg=theme.COLORS["primary"], bg=bg).pack(
            anchor="w", padx=16, pady=(12, 8))

        # ---- 字长 ----
        row = tk.Frame(root, bg=bg)
        row.pack(fill=tk.X, padx=16, pady=(0, 6))
        tk.Label(row, text="字长", width=8, anchor="w",
                 font=theme.ui_font(self.master, "body"),
                 fg=theme.COLORS["muted"], bg=bg).pack(side=tk.LEFT)
        for w in (4, 8, 16):
            rb = ttk.Radiobutton(row, text=f"{w} 位", value=w,
                                 variable=self.var_width, command=self._on_width_change)
            rb.pack(side=tk.LEFT, padx=(0, 4))
            self._inputs.append(rb)

        # ---- 操作数 ----
        self.entry_x = self._entry_row("操作数 X", self.var_x)
        self.entry_y = self._entry_row("操作数 Y", self.var_y)

        # ---- 运算 ----
        row = tk.Frame(root, bg=bg)
        row.pack(fill=tk.X, padx=16, pady=(2, 8))
        tk.Label(row, text="运算", width=8, anchor="w",
                 font=theme.ui_font(self.master, "body"),
                 fg=theme.COLORS["muted"], bg=bg).pack(side=tk.LEFT)
        for value, text in (("+", "加  +"), ("-", "减  −")):
            rb = ttk.Radiobutton(row, text=text, value=value, variable=self.var_op)
            rb.pack(side=tk.LEFT, padx=(0, 6))
            self._inputs.append(rb)

        # ---- 动作按钮 ----
        self.btn_generate = ttk.Button(root, text="生成 / 重置",
                                       command=self._generate)
        self.btn_generate.pack(fill=tk.X, padx=16, pady=(6, 4))

        self.btn_step = ttk.Button(root, text="单步执行  →", command=self._step)
        self.btn_step.pack(fill=tk.X, padx=16, pady=4)

        self.btn_auto = ttk.Button(root, text="▶  自动播放", command=self._auto)
        self.btn_auto.pack(fill=tk.X, padx=16, pady=(4, 10))

        # ---- 速度 ----
        row = tk.Frame(root, bg=bg)
        row.pack(fill=tk.X, padx=16, pady=(0, 10))
        tk.Label(row, text="速度", width=8, anchor="w",
                 font=theme.ui_font(self.master, "body"),
                 fg=theme.COLORS["muted"], bg=bg).pack(side=tk.LEFT)
        scale = ttk.Scale(row, from_=0.2, to=2.0, variable=self.var_delay,
                          command=lambda _v: self._update_delay_label())
        scale.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.lbl_delay = tk.Label(row, text="0.8 s", width=6, anchor="e",
                                  font=theme.ui_font(self.master, "small"),
                                  fg=theme.COLORS["muted"], bg=bg)
        self.lbl_delay.pack(side=tk.LEFT)

        # ---- 示例库 ----
        tk.Label(root, text="示例库", anchor="w",
                 font=theme.ui_font(self.master, "small"),
                 fg=theme.COLORS["muted"], bg=bg).pack(fill=tk.X, padx=16, pady=(2, 4))
        grid = tk.Frame(root, bg=bg)
        grid.pack(fill=tk.X, padx=16)
        examples = [
            ("100 + 50（溢出）", 100, 50, "+"),
            ("−5 + 12", -5, 12, "+"),
            ("127 + 1（溢出）", 127, 1, "+"),
            ("100 − 50", 100, 50, "-"),
        ]
        for i, (text, x, y, op) in enumerate(examples):
            b = tk.Button(grid, text=text, relief=tk.FLAT, bd=0,
                          bg=theme.COLORS["panel"], fg=theme.COLORS["text"],
                          activebackground=theme.COLORS["primary_light"],
                          font=theme.ui_font(self.master, "small"),
                          cursor="hand2",
                          command=lambda x=x, y=y, op=op: self.load_example(x, y, op))
            b.grid(row=i // 2, column=i % 2, sticky="ew", padx=(0, 4), pady=2, ipady=3)
            self._inputs.append(b)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        # ---- 当前步骤说明 ----
        tk.Label(root, text="② 当前步骤", anchor="w",
                 font=theme.ui_font(self.master, "section", bold=True),
                 fg=theme.COLORS["warning"], bg=bg).pack(fill=tk.X, padx=16, pady=(14, 4))

        box = tk.Frame(root, bg=theme.COLORS["warning_light"])
        box.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 14))
        self.lbl_step_title = tk.Label(
            box, text="等待生成…", anchor="w", justify=tk.LEFT,
            font=theme.ui_font(self.master, "body", bold=True),
            fg=theme.COLORS["warning"], bg=theme.COLORS["warning_light"],
            wraplength=300)
        self.lbl_step_title.pack(fill=tk.X, padx=10, pady=(8, 2))

        self.lbl_step_detail = tk.Label(
            box, text="输入两个操作数后点「生成 / 重置」。",
            anchor="w", justify=tk.LEFT,
            font=theme.ui_font(self.master, "small"),
            fg=theme.COLORS["text"], bg=theme.COLORS["warning_light"],
            wraplength=300)
        self.lbl_step_detail.pack(fill=tk.X, padx=10, pady=(0, 8))

    def _entry_row(self, label, var):
        bg = theme.COLORS["primary_light"]
        row = tk.Frame(self.inner, bg=bg)      # 必须挂在可滚动容器里
        row.pack(fill=tk.X, padx=16, pady=(0, 6))
        tk.Label(row, text=label, width=8, anchor="w",
                 font=theme.ui_font(self.master, "body"),
                 fg=theme.COLORS["muted"], bg=bg).pack(side=tk.LEFT)
        entry = ttk.Entry(row, textvariable=var, font=theme.ui_font(self.master, "body"))
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._inputs.append(entry)
        return entry

    # ------------------------------------------------------------ 事件
    def _generate(self):
        if self.on_generate:
            self.on_generate()

    def _step(self):
        if self.on_step:
            self.on_step()

    def _auto(self):
        if self.on_auto:
            self.on_auto()

    def _on_width_change(self):
        # 切换字长时，把超范围的示例值夹回范围内
        lo, hi = (-(1 << (self.var_width.get() - 1)), (1 << (self.var_width.get() - 1)) - 1)
        for var in (self.var_x, self.var_y):
            try:
                v = int(var.get())
            except ValueError:
                continue
            var.set(str(max(lo, min(hi, v))))
        # 通知主窗口：旧结果的位宽已经和新字长不符，必须清空（Issue #10）
        if self.on_width_change:
            self.on_width_change()

    def _update_delay_label(self):
        self.lbl_delay.configure(text=f"{self.var_delay.get():.1f} s")

    # ------------------------------------------------------------ 对外
    def read(self):
        """读取当前输入，返回 (width, x_text, y_text, op)。"""
        return (self.var_width.get(), self.var_x.get(),
                self.var_y.get(), self.var_op.get())

    def delay_seconds(self):
        return max(0.2, min(2.0, float(self.var_delay.get())))

    # ---- 输入错误描红（Issue #10）----
    def mark_error(self, which: str):
        """把某个输入框标红。

        Args:
            which: "x" 或 "y"。
        """
        entry = self.entry_x if which == "x" else self.entry_y
        entry.configure(style="Error.TEntry")

    def clear_error(self):
        """清除两个输入框的红色标记。"""
        for entry in (self.entry_x, self.entry_y):
            entry.configure(style="TEntry")

    def set_enabled(self, enabled: bool):
        """RUNNING 状态下禁用输入，避免播放中数据被改。"""
        state = "normal" if enabled else "disabled"
        for w in self._inputs:
            try:
                w.configure(state=state)
            except tk.TclError:
                pass

    def set_playing(self, playing: bool):
        self.btn_auto.configure(text="⏸  暂停" if playing else "▶  自动播放")

    def set_step_text(self, title: str, detail: str):
        self.lbl_step_title.configure(text=title)
        self.lbl_step_detail.configure(text=detail)

    def load_example(self, x, y, op="+"):
        """示例库按钮：填好输入并直接生成。"""
        self.var_x.set(str(x))
        self.var_y.set(str(y))
        self.var_op.set(op)
        # 若当前字长装不下，自动切到 8 位
        lo, hi = (-(1 << (self.var_width.get() - 1)), (1 << (self.var_width.get() - 1)) - 1)
        if not (lo <= x <= hi and lo <= y <= hi):
            self.var_width.set(8)
        self._generate()
