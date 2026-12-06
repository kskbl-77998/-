# -*- coding: utf-8 -*-
"""主窗口：布局、事件绑定、交互状态机。

界面只负责「把 Scenario 画出来」，所有计算都在 src/core 里。

状态机：
    IDLE ──生成──► READY ──单步/播放──► RUNNING ──走完──► DONE
      ▲              │                    │                │
      └──── 重置 ────┴────────────────────┴────────────────┘

负责人：聂莹莹
"""

import tkinter as tk
from tkinter import ttk

from ..core.engine import InputError, build_scenario, parse_operand
from ..core.models import (PHASE_ADD, PHASE_ADD_ONE, PHASE_INVERT,
                           PHASE_NEGATE, PHASE_RESULT, Scenario)
from ..core.represent import four_codes
from . import theme
from .widgets.bit_grid import BitGrid
from .widgets.controls import ControlPanel
from .widgets.number_line import NumberLine
from .widgets.step_panel import StepPanel

# 交互状态
STATE_IDLE = "IDLE"
STATE_READY = "READY"
STATE_RUNNING = "RUNNING"
STATE_DONE = "DONE"
STATE_ERROR = "ERROR"

NEGATE_PHASES = (PHASE_NEGATE, PHASE_INVERT, PHASE_ADD_ONE)


class ComplementApp:
    """补码模拟器主窗口。"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.state = STATE_IDLE
        self.scenario = None          # type: Scenario | None
        self.step_index = 0           # 当前播放到第几步（1 起）
        self.timer = None             # 自动播放的定时器（同一时刻只能有一个）

        theme.init_style(root)
        self._init_window()
        self._init_status()           # 先占底部，避免被 expand 的主区挤掉
        self._init_layout()
        self._bind_keys()

    # ------------------------------------------------------------ 窗口
    def _init_window(self) -> None:
        """设置窗口尺寸与最小尺寸。"""
        self.root.geometry(
            f"{theme.SIZES['window_w']}x{theme.SIZES['window_h']}"
        )
        self.root.minsize(theme.SIZES["min_w"], theme.SIZES["min_h"])
        self.root.configure(bg=theme.COLORS["bg"])

    # ------------------------------------------------------------ 布局
    def _init_layout(self) -> None:
        self._build_header()

        main = tk.Frame(self.root, bg=theme.COLORS["bg"])
        main.pack(fill=tk.BOTH, expand=True, padx=theme.SIZES["pad"],
                  pady=(0, theme.SIZES["gap"]))

        self.controls = ControlPanel(
            main,
            on_generate=self._on_generate,
            on_step=self._on_step,
            on_auto=self._on_auto,
            on_width_change=self._on_width_changed,
        )
        self.controls.pack(side=tk.LEFT, fill=tk.Y, padx=(0, theme.SIZES["gap"]))

        self._build_right(main)
        self._build_center(main)      # 最后 pack，才能吸收剩余空间

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=theme.COLORS["header"],
                          height=theme.SIZES["header_h"])
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        tk.Label(
            header,
            text="补码模拟器 · 加减运算与溢出判定",
            font=theme.ui_font(self.root, "title", bold=True),
            fg="#FFFFFF", bg=theme.COLORS["header"],
        ).pack(side=tk.LEFT, padx=24)

        self.lbl_width = tk.Label(
            header, text="8 位 · 二进制",
            font=theme.ui_font(self.root, "subtitle"),
            fg="#9FB0C4", bg=theme.COLORS["header"],
        )
        self.lbl_width.pack(side=tk.RIGHT, padx=24)

    def _card(self, parent, title, height=None, expand=False, side=None):
        """白色卡片：标题 + 内容区。"""
        card = tk.Frame(parent, bg=theme.COLORS["panel"], bd=1, relief=tk.SOLID)
        if height:
            card.configure(height=height)
            card.pack(side=side or tk.TOP, fill=tk.X, pady=(0, theme.SIZES["gap"]))
            card.pack_propagate(False)
        else:
            card.pack(fill=tk.BOTH, expand=expand, pady=(0, theme.SIZES["gap"]))

        head = tk.Frame(card, bg=theme.COLORS["panel"])
        head.pack(fill=tk.X, padx=12, pady=(8, 2))
        tk.Label(head, text=title, font=theme.ui_font(self.root, "section", bold=True),
                 fg=theme.COLORS["ink_navy"], bg=theme.COLORS["panel"]).pack(side=tk.LEFT)
        extra = tk.Label(head, text="", font=theme.ui_font(self.root, "small"),
                         fg=theme.COLORS["muted"], bg=theme.COLORS["panel"])
        extra.pack(side=tk.RIGHT)

        body = tk.Frame(card, bg=theme.COLORS["panel"])
        body.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 6))
        return body, extra

    def _build_center(self, parent: tk.Frame) -> None:
        center = tk.Frame(parent, bg=theme.COLORS["bg"])
        center.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 先把上下两块「固定高度」的卡片 pack 掉，中间那块再吃剩余空间。
        # 如果最后才 pack 数轴，窗口一矮它就会被挤掉（Issue #9）。
        body, self.lbl_codes = self._card(center, "① 四码对照", height=210)
        self.codes_grid = BitGrid(body, cell_w=52, cell_h=28, gap=6, band=0, row_gap=6)
        self.codes_grid.pack(fill=tk.BOTH, expand=True)
        self.codes_grid.clear("生成后显示 X 的原码 / 反码 / 补码 / 移码")

        body, _ = self._card(center, "③ 数轴与表示范围", height=150, side=tk.BOTTOM)
        self.number_line = NumberLine(body, height=82)
        self.number_line.pack(fill=tk.BOTH, expand=True)

        body, self.lbl_add = self._card(center, "② 逐位加法与进位链")
        self.add_grid = BitGrid(body, cell_w=58, cell_h=42, gap=8, band=46)
        self.add_grid.pack(fill=tk.BOTH, expand=True)
        self.add_grid.clear("生成后显示逐列相加过程")

    def _build_right(self, parent: tk.Frame) -> None:
        right = tk.Frame(parent, bg=theme.COLORS["panel"],
                         width=theme.SIZES["right_w"], bd=1, relief=tk.SOLID)
        right.pack(side=tk.RIGHT, fill=tk.Y, padx=(theme.SIZES["gap"], 0))
        right.pack_propagate(False)

        tk.Label(right, text="④ 步骤日志",
                 font=theme.ui_font(self.root, "section", bold=True),
                 fg=theme.COLORS["ink_navy"], bg=theme.COLORS["panel"]).pack(
            anchor="w", padx=12, pady=(10, 4))

        # 溢出卡片先占住底部，否则日志区 expand 会把它挤出窗口
        self._build_overflow_card(right)

        self.steps = StepPanel(right)
        self.steps.pack(fill=tk.BOTH, expand=True, padx=(12, 4), pady=(0, 8))
        self.steps.clear()

    def _build_overflow_card(self, parent):
        card = tk.Frame(parent, bg=theme.COLORS["panel"],
                        highlightbackground=theme.COLORS["border"],
                        highlightthickness=1)
        card.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=(0, 10))
        # 高度交给内容决定：16 位时 "C16 = 0  C15 = 1  V = ..." 会换行，
        # 固定高度会让最后两行叠在一起（Issue #9）。

        tk.Label(card, text="⑤ 溢出判定",
                 font=theme.ui_font(self.root, "section", bold=True),
                 fg=theme.COLORS["ink_navy"], bg=theme.COLORS["panel"]).pack(
            anchor="w", padx=10, pady=(8, 2))

        self.lbl_verdict = tk.Label(
            card, text="等待生成", anchor="w",
            font=theme.ui_font(self.root, "body", bold=True),
            fg=theme.COLORS["muted"], bg=theme.COLORS["panel"])
        self.lbl_verdict.pack(fill=tk.X, padx=10)

        self.lbl_methods = tk.Label(
            card, text="", anchor="w", justify=tk.LEFT,
            font=theme.ui_font(self.root, "small"),
            fg=theme.COLORS["muted"], bg=theme.COLORS["panel"],
            wraplength=286)
        self.lbl_methods.pack(fill=tk.X, padx=10, pady=(4, 0))

        self.lbl_values = tk.Label(
            card, text="", anchor="w", justify=tk.LEFT,
            font=theme.ui_font(self.root, "small"),
            fg=theme.COLORS["text"], bg=theme.COLORS["panel"],
            wraplength=286)
        self.lbl_values.pack(fill=tk.X, padx=10, pady=(4, 0))

    def _init_status(self) -> None:
        footer = tk.Frame(self.root, bg="#EFF2F6", height=theme.SIZES["footer_h"])
        footer.pack(fill=tk.X, side=tk.BOTTOM)
        footer.pack_propagate(False)

        self.lbl_status = tk.Label(
            footer, text="状态：就绪　｜　输入两个操作数后点「生成 / 重置」",
            font=theme.ui_font(self.root, "small"),
            fg=theme.COLORS["muted"], bg="#EFF2F6")
        self.lbl_status.pack(side=tk.LEFT, padx=16)

        tk.Label(footer, text="← →  单步　｜　空格  播放/暂停　｜　R  重置",
                 font=theme.ui_font(self.root, "small"),
                 fg="#9AA8BA", bg="#EFF2F6").pack(side=tk.RIGHT, padx=16)

    # ------------------------------------------------------------ 交互
    def _bind_keys(self) -> None:
        self.root.bind("<Right>", lambda e: (self._step_forward(), "break")[1])
        self.root.bind("<Left>", lambda e: (self._step_back(), "break")[1])
        self.root.bind("<space>", lambda e: (self._on_auto(), "break")[1])
        self.root.bind("<Key-r>", lambda e: (self._on_reset(), "break")[1])
        self.root.bind("<Key-R>", lambda e: (self._on_reset(), "break")[1])

    def _set_status(self, text: str, color: str = None) -> None:
        self.lbl_status.configure(text=f"状态：{text}",
                                  fg=color or theme.COLORS["muted"])

    def _set_state(self, state: str) -> None:
        self.state = state
        locked = (state == STATE_RUNNING)
        self.controls.set_enabled(not locked)
        step_state = "disabled" if (self.scenario is None or state == STATE_RUNNING) else "normal"
        self.controls.btn_step.configure(state=step_state)

    # ------------------------------------------------------------ 生成
    def _on_generate(self) -> None:
        self._stop_auto()
        width, xs, ys, op = self.controls.read()
        self.controls.clear_error()

        # 逐字段解析，谁错就描红谁（Issue #10）
        x = y = None
        problems = []
        try:
            x = parse_operand(xs, width)
        except InputError as exc:
            problems.append(("x", str(exc)))
        try:
            y = parse_operand(ys, width)
        except InputError as exc:
            problems.append(("y", str(exc)))

        if problems:
            for field, _msg in problems:
                self.controls.mark_error(field)
            msg = "；".join(f"{'X' if f == 'x' else 'Y'}：{m}" for f, m in problems)
            self._clear_view(keep_errors=True)
            self._set_state(STATE_ERROR)
            self._set_status(f"输入有误　{msg}", theme.COLORS["danger"])
            return

        try:
            sc = build_scenario(x, y, op, width)
        except (InputError, ValueError) as exc:
            # 语义错误（如 0 −(−128) 无相反数）：不指向具体输入框，只清画面
            self._clear_view()
            self._set_state(STATE_ERROR)
            self._set_status(f"无法计算：{exc}", theme.COLORS["danger"])
            return

        self.scenario = sc
        self.step_index = 1

        self.lbl_width.configure(text=f"{width} 位 · 二进制")
        self._render_codes(sc)
        self.steps.load(sc.steps)
        self._render_overflow(sc)
        self._render_step()
        self._set_state(STATE_READY)
        self._set_status(
            f"已生成　｜　{x} {op} {y} = {sc.math_value}"
            f"（机器值 {sc.machine_value}）　｜　共 {len(sc.steps)} 步")

    def _on_width_changed(self) -> None:
        """切换字长后必须清空画面：旧结果的位宽与新字长不一致（Issue #10）。"""
        self._stop_auto()
        width = self.controls.var_width.get()
        self._clear_view()
        self._set_state(STATE_IDLE)
        self.lbl_width.configure(text=f"{width} 位 · 二进制")
        self._set_status(
            f"已切换到 {width} 位　｜　请重新点「生成 / 重置」", theme.COLORS["warning"])

    def _render_codes(self, sc) -> None:
        codes = four_codes(sc.x_true, sc.width)
        rows = [
            ("原码", codes["sign_magnitude"]),
            ("反码", codes["ones"]),
            ("补码", codes["twos"]),
            ("移码", codes["offset"]),
        ]
        self.codes_grid.render(rows, sign_warn=True)
        self.lbl_codes.configure(text=f"X = {sc.x_true}")

    def _render_overflow(self, sc) -> None:
        rep = sc.overflow
        if rep.overflowed:
            self.lbl_verdict.configure(text="V = 1　发生溢出，结果不可信",
                                       fg=theme.COLORS["danger"])
        else:
            self.lbl_verdict.configure(text="V = 0　未溢出，结果可信",
                                       fg=theme.COLORS["success"])

        lines = [f"· {name}：{'溢出' if value else '正常'}"
                 for name, value, _text in rep.method_results]
        self.lbl_methods.configure(text="\n".join(lines),
                                   fg=theme.COLORS["muted"])

        self.lbl_values.configure(
            text=(f"机器结果 {sc.machine_value}　｜　数学结果 {sc.math_value}\n"
                  f"C{sc.width} = {rep.c_out}　C{sc.width - 1} = {rep.c_sign_in}　"
                  f"V = C{sc.width} ⊕ C{sc.width - 1} = {int(rep.overflowed)}"))

    # ------------------------------------------------------------ 渲染一帧
    def _render_step(self) -> None:
        sc = self.scenario
        if not sc:
            return
        self.step_index = max(1, min(self.step_index, len(sc.steps)))
        step = sc.steps[self.step_index - 1]

        self.controls.set_step_text(step.title, step.detail)
        self.steps.goto(self.step_index)
        rows, carry_bits, column = self._grid_payload(step)
        self.add_grid.render(rows, highlight=step.highlight,
                             carry_bits=carry_bits, column=column)
        self.number_line.render(sc.width, sc.machine_value,
                                sc.overflow.overflowed, sc.math_value)

    def _grid_payload(self, step):
        """决定当前这一步网格该显示哪几行、哪些进位、高亮哪一列。"""
        sc = self.scenario
        addend = sc.neg_y_bits if sc.neg_y_bits is not None else sc.y_bits

        # 求补阶段：显示 [Y]补 → 取反 → [−Y]补
        if sc.neg_y_bits is not None and step.phase in NEGATE_PHASES:
            inverted = [1 - b for b in sc.y_bits]
            rows = [("[Y]补", sc.y_bits), ("取反", inverted), ("[−Y]补", sc.neg_y_bits)]
            return rows, set(), step.column

        # 加法阶段：显示 [X]补 / 加数 / [S]补
        if step.phase == PHASE_RESULT:
            done = {col.index for col in sc.columns}
        else:
            done = {s.column for s in sc.steps[:self.step_index]
                    if s.phase == PHASE_ADD and s.column is not None}

        cout = {col.index: col.cout for col in sc.columns}
        carry_bits = {b for b in done if cout.get(b) == 1}

        addend_label = "[−Y]补" if sc.neg_y_bits is not None else "[Y]补"
        rows = [("[X]补", sc.x_bits), (addend_label, addend), ("[S]补", sc.result_bits)]
        return rows, carry_bits, (step.column if step.phase == PHASE_ADD else None)

    # ------------------------------------------------------------ 播放
    def _on_step(self) -> None:
        self._step_forward()

    def _step_forward(self) -> None:
        if not self.scenario:
            self._set_status("请先点「生成 / 重置」", theme.COLORS["warning"])
            return
        self._stop_auto()
        if self.step_index >= len(self.scenario.steps):
            self._set_status("已经是最后一步了", theme.COLORS["warning"])
            return
        self.step_index += 1
        self._render_step()
        if self.step_index >= len(self.scenario.steps):
            self._set_state(STATE_DONE)
            self._set_status("演示结束　｜　按 R 重置", theme.COLORS["success"])
        else:
            self._set_state(STATE_READY)
            self._set_status(f"第 {self.step_index} / {len(self.scenario.steps)} 步")

    def _step_back(self) -> None:
        if not self.scenario or self.step_index <= 1:
            return
        self._stop_auto()
        self.step_index -= 1
        self._render_step()
        self._set_state(STATE_READY)
        self._set_status(f"第 {self.step_index} / {len(self.scenario.steps)} 步")

    def _on_auto(self) -> None:
        if not self.scenario:
            self._set_status("请先点「生成 / 重置」", theme.COLORS["warning"])
            return
        if self.state == STATE_RUNNING:
            self._stop_auto()
            self._set_status(f"已暂停在第 {self.step_index} 步")
            self._set_state(STATE_READY)
            return
        if self.step_index >= len(self.scenario.steps):
            self.step_index = 1
            self._render_step()
        self._set_state(STATE_RUNNING)
        self.controls.set_playing(True)
        self._set_status("自动播放中……", theme.COLORS["primary"])
        self._tick()

    def _tick(self) -> None:
        self.timer = None
        if self.state != STATE_RUNNING or not self.scenario:
            return
        if self.step_index >= len(self.scenario.steps):
            self._stop_auto()
            self._set_state(STATE_DONE)
            self._set_status("演示结束　｜　按 R 重置", theme.COLORS["success"])
            return
        self.step_index += 1
        self._render_step()
        self.timer = self.root.after(
            int(self.controls.delay_seconds() * 1000), self._tick)

    def _stop_auto(self) -> None:
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.controls.set_playing(False)

    # ------------------------------------------------------------ 重置
    def _clear_view(self, keep_errors: bool = False) -> None:
        """把三个网格、日志、结论卡全部清空（重置 / 生成失败 / 切换字长共用）。

        Args:
            keep_errors: 为 True 时保留输入框的红色描红（输入错误场景下要一直亮着，
                         直到用户改对为止）。
        """
        self.scenario = None
        self.step_index = 0
        self.codes_grid.clear("生成后显示 X 的原码 / 反码 / 补码 / 移码")
        self.add_grid.clear("生成后显示逐列相加过程")
        self.number_line.clear()
        self.steps.clear()
        self.lbl_codes.configure(text="")
        self.lbl_verdict.configure(text="等待生成", fg=theme.COLORS["muted"])
        self.lbl_methods.configure(text="")
        self.lbl_values.configure(text="")
        self.controls.set_step_text("等待生成…", "输入两个操作数后点「生成 / 重置」。")
        if not keep_errors:
            self.controls.clear_error()

    def _on_reset(self) -> None:
        self._stop_auto()
        self._clear_view()
        self._set_state(STATE_IDLE)
        self._set_status("已重置　｜　输入两个操作数后点「生成 / 重置」")

    def run(self) -> None:
        self.root.mainloop()
