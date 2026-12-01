# -*- coding: utf-8 -*-
"""步骤日志面板：按 Step 序列逐条显示，自动滚动到当前行。

负责人：聂莹莹（分支 feature/ui-layout）
"""

import tkinter as tk
from tkinter import ttk

from .. import theme


class StepPanel(tk.Frame):
    """日志列表。

    每条步骤占两行：序号+标题一行、中文说明一行。
    ``goto(index)`` 会给整条记录打上高亮 tag 并滚动到可见位置。
    """

    def __init__(self, master, **kwargs):
        super().__init__(master, bg=theme.COLORS["panel"], **kwargs)

        self.text = tk.Text(
            self, wrap=tk.WORD, bd=0, padx=10, pady=8,
            font=theme.ui_font(master, "small"),
            bg=theme.COLORS["panel"], fg=theme.COLORS["text"],
            insertwidth=0, cursor="arrow",
        )
        self.scroll = ttk.Scrollbar(self, command=self.text.yview)
        self.text.configure(yscrollcommand=self.scroll.set, state=tk.DISABLED)

        self.scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.text.tag_configure("cur", background=theme.COLORS["primary_light"])
        self.text.tag_configure("title", foreground=theme.COLORS["ink_navy"],
                                font=theme.ui_font(master, "small", bold=True))
        self.text.tag_configure("num", foreground=theme.COLORS["muted"])

        self._lines = {}        # 步骤序号 → 起始行号

    # ------------------------------------------------------------ 对外
    def load(self, steps):
        """载入步骤序列，展示到第 0 步。

        Args:
            steps: Step 列表。
        """
        self.text.configure(state=tk.NORMAL)
        self.text.delete("1.0", "end")
        self._lines.clear()

        for st in steps:
            line = int(self.text.index("end-1c").split(".")[0])
            self._lines[st.index] = line
            self.text.insert("end", f"{st.index:>2}. ", ("num",))
            self.text.insert("end", f"{st.title}\n", ("title",))
            self.text.insert("end", f"     {st.detail}\n\n")

        self.text.configure(state=tk.DISABLED)
        self.text.yview_moveto(0)

    def goto(self, index):
        """高亮并滚动到第 index 步（从 1 开始）。"""
        self.text.tag_remove("cur", "1.0", "end")
        line = self._lines.get(index)
        if line is None:
            return
        # 一条记录占 3 行（标题、说明、空行），整体高亮
        self.text.tag_add("cur", f"{line}.0", f"{line + 3}.0")
        self.text.see(f"{line}.0")

    def clear(self):
        self.text.configure(state=tk.NORMAL)
        self.text.delete("1.0", "end")
        self.text.insert("end", "等待输入…\n")
        self.text.configure(state=tk.DISABLED)
        self._lines.clear()
