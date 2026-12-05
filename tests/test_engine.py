# -*- coding: utf-8 -*-
"""`src/core/engine.py` 编排层测试：端到端跑通用例矩阵。

对应用例：TC-01 ~ TC-16（TC-10 是"必须报错"的反例）
用例来源：`docs/Test_Case_Matrix.md` 第一节

负责人：李昆鹏
"""

import pytest

from src.core import engine as E
from src.core import models as M
from helpers import assert_bits


# ---------------------------------------------------------------- 用例表
# 每一项就是 `docs/Test_Case_Matrix.md` 的一行，逐字抄下来。
# machine = 结果补码反解出的机器真值，math = 数学上正确的真值。
CASES = {
    "TC-01": dict(width=8, op="+", x=0, y=0, x_bits="0000 0000", y_bits="0000 0000", neg_y_bits=None, result="0000 0000", c_out=0, c_sign_in=0, overflowed=False, machine=0, math=0),
    "TC-02": dict(width=8, op="+", x=100, y=50, x_bits="0110 0100", y_bits="0011 0010", neg_y_bits=None, result="1001 0110", c_out=0, c_sign_in=1, overflowed=True, machine=-106, math=150),
    "TC-03": dict(width=8, op="+", x=-100, y=-50, x_bits="1001 1100", y_bits="1100 1110", neg_y_bits=None, result="0110 1010", c_out=1, c_sign_in=0, overflowed=True, machine=106, math=-150),
    "TC-04": dict(width=8, op="+", x=127, y=1, x_bits="0111 1111", y_bits="0000 0001", neg_y_bits=None, result="1000 0000", c_out=0, c_sign_in=1, overflowed=True, machine=-128, math=128),
    "TC-05": dict(width=8, op="+", x=-128, y=-1, x_bits="1000 0000", y_bits="1111 1111", neg_y_bits=None, result="0111 1111", c_out=1, c_sign_in=0, overflowed=True, machine=127, math=-129),
    "TC-06": dict(width=8, op="+", x=-5, y=12, x_bits="1111 1011", y_bits="0000 1100", neg_y_bits=None, result="0000 0111", c_out=1, c_sign_in=1, overflowed=False, machine=7, math=7),
    "TC-07": dict(width=8, op="-", x=100, y=50, x_bits="0110 0100", y_bits="0011 0010", neg_y_bits="1100 1110", result="0011 0010", c_out=1, c_sign_in=1, overflowed=False, machine=50, math=50),
    "TC-08": dict(width=8, op="-", x=-128, y=1, x_bits="1000 0000", y_bits="0000 0001", neg_y_bits="1111 1111", result="0111 1111", c_out=1, c_sign_in=0, overflowed=True, machine=127, math=-129),
    "TC-09": dict(width=8, op="+", x=-128, y=0, x_bits="1000 0000", y_bits="0000 0000", neg_y_bits=None, result="1000 0000", c_out=0, c_sign_in=0, overflowed=False, machine=-128, math=-128),
    "TC-11": dict(width=4, op="+", x=7, y=1, x_bits="0111", y_bits="0001", neg_y_bits=None, result="1000", c_out=0, c_sign_in=1, overflowed=True, machine=-8, math=8),
    "TC-12": dict(width=16, op="+", x=32767, y=1, x_bits="0111 1111 1111 1111", y_bits="0000 0000 0000 0001", neg_y_bits=None, result="1000 0000 0000 0000", c_out=0, c_sign_in=1, overflowed=True, machine=-32768, math=32768),
    "TC-13": dict(width=8, op="+", x=64, y=64, x_bits="0100 0000", y_bits="0100 0000", neg_y_bits=None, result="1000 0000", c_out=0, c_sign_in=1, overflowed=True, machine=-128, math=128),
    "TC-14": dict(width=8, op="+", x=1, y=-1, x_bits="0000 0001", y_bits="1111 1111", neg_y_bits=None, result="0000 0000", c_out=1, c_sign_in=1, overflowed=False, machine=0, math=0),
    "TC-15": dict(width=8, op="+", x=-5, y=-6, x_bits="1111 1011", y_bits="1111 1010", neg_y_bits=None, result="1111 0101", c_out=1, c_sign_in=1, overflowed=False, machine=-11, math=-11),
    "TC-16": dict(width=8, op="+", x=120, y=10, x_bits="0111 1000", y_bits="0000 1010", neg_y_bits=None, result="1000 0010", c_out=0, c_sign_in=1, overflowed=True, machine=-126, math=130),
}


def _check(tc: str) -> M.Scenario:
    """按用例表里的期望逐项核对一个 Scenario。"""
    case = CASES[tc]
    sc = E.build_scenario(case["x"], case["y"], case["op"], case["width"])

    assert sc.width == case["width"]
    assert sc.op == case["op"]
    assert sc.x_true == case["x"]
    assert sc.y_true == case["y"]

    assert_bits(sc.x_bits, case["x_bits"], f"{tc} [X]补")
    assert_bits(sc.y_bits, case["y_bits"], f"{tc} [Y]补")
    if case["neg_y_bits"] is None:
        assert sc.neg_y_bits is None, f"{tc} 是加法，neg_y_bits 必须为 None"
    else:
        assert_bits(sc.neg_y_bits, case["neg_y_bits"], f"{tc} [−Y]补")

    assert_bits(sc.result_bits, case["result"], f"{tc} 结果 S")
    assert len(sc.columns) == case["width"], f"{tc} 逐列明细长度应等于字长"

    assert sc.overflow.overflowed is case["overflowed"], f"{tc} 溢出结论错了"
    assert sc.overflow.c_out == case["c_out"], f"{tc} C_n 错了"
    assert sc.overflow.c_sign_in == case["c_sign_in"], f"{tc} C_(n-1) 错了"
    assert sc.overflow.consistent is True, f"{tc} 三种判定不一致"

    assert sc.machine_value == case["machine"], f"{tc} 机器真值错了"
    assert sc.math_value == case["math"], f"{tc} 数学真值错了"
    return sc


# ---------------------------------------------------------------- 逐条用例

def test_tc01_zero_plus_zero():
    """TC-01：全零基线。"""
    _check("TC-01")


def test_tc02_pos_plus_pos_overflow():
    """TC-02：100 + 50，正 + 正 = 负，典型正溢。"""
    _check("TC-02")


def test_tc03_neg_plus_neg_overflow():
    """TC-03：-100 + -50，负 + 负 = 正，典型负溢。"""
    _check("TC-03")


def test_tc04_upper_boundary_overflow():
    """TC-04：127 + 1，上边界溢出。"""
    _check("TC-04")


def test_tc05_lower_boundary_overflow():
    """TC-05：-128 + -1，下边界溢出。"""
    _check("TC-05")


def test_tc06_opposite_signs_no_overflow():
    """TC-06：-5 + 12，异号相加必不溢出。"""
    _check("TC-06")


def test_tc07_subtraction_becomes_addition():
    """TC-07：100 - 50，减法转 [X]补 + [−Y]补。"""
    _check("TC-07")


def test_tc08_subtraction_overflow():
    """TC-08：-128 - 1，减法溢出。"""
    _check("TC-08")


def test_tc09_min_value_plus_zero():
    """TC-09：-128 + 0，特殊值原样保留。"""
    _check("TC-09")


def test_tc11_four_bit_overflow():
    """TC-11：4 位下 7 + 1 = -8。"""
    _check("TC-11")


def test_tc12_sixteen_bit_overflow():
    """TC-12：16 位下 32767 + 1 = -32768。"""
    _check("TC-12")


def test_tc13_sign_bit_flip():
    """TC-13：64 + 64，符号位翻转。"""
    _check("TC-13")


def test_tc14_result_zero():
    """TC-14：1 + -1 = 0，结果为 0 时符号位为 0。"""
    _check("TC-14")


def test_tc15_two_carries_no_overflow():
    """TC-15：-5 + -6，C8 = C7 = 1 但不溢出。"""
    _check("TC-15")


def test_tc16_carry_chain_overflow():
    """TC-16：120 + 10，连续进位后符号位翻转。"""
    _check("TC-16")


# ---------------------------------------------------------------- 反例

def test_tc10_no_opposite_must_raise():
    """TC-10：0 - (-128) 求补越界，必须报错而不是静默给出 128。

    (待确认) 异常类型：engine.InputError 继承 ValueError，
    这里放宽到 ValueError，马子尊若改成专用异常也能过。
    """
    with pytest.raises(ValueError) as excinfo:
        E.build_scenario(0, -128, "-", 8)
    assert "相反数" in str(excinfo.value), "错误信息要说清是「该数无相反数」，不要只报一句非法输入"


@pytest.mark.parametrize(
    "x, y, op, width",
    [
        (128, 0, "+", 8),      # 超出 8 位上界
        (-129, 0, "+", 8),     # 超出 8 位下界
        (0, 200, "+", 8),
        (0, 0, "*", 8),        # 运算符非法
        (0, 0, "+", 7),        # 字长非法
    ],
)
def test_invalid_input_raises_input_error(x, y, op, width):
    """所有非法输入都必须抛 InputError（界面据此在状态栏提示，而不是崩）。"""
    with pytest.raises(E.InputError):
        E.build_scenario(x, y, op, width)


# ---------------------------------------------------------------- 步骤序列

def test_steps_structure():
    """步骤序列要能被界面逐条播放：编号连续、有标题和解释、首尾阶段固定。"""
    sc = _check("TC-02")
    steps = sc.steps
    assert steps, "steps 不能为空，界面要靠它做单步播放"
    assert [s.index for s in steps] == list(range(1, len(steps) + 1))
    assert steps[0].phase == M.PHASE_LOAD, "第一步应该是载入操作数"
    assert steps[-1].phase == M.PHASE_RESULT, "最后一步应该是结论"
    for s in steps:
        assert s.title.strip()
        assert s.detail.strip()
        assert isinstance(s.highlight, list)
        assert s.column is None or isinstance(s.column, int)


def test_steps_of_subtraction_contain_negate_phases():
    """减法要多出求补两步：取反 + 末位加一。"""
    sc = _check("TC-07")
    phases = {s.phase for s in sc.steps}
    assert M.PHASE_NEGATE in phases
    assert M.PHASE_INVERT in phases
    assert M.PHASE_ADD_ONE in phases
    assert M.PHASE_ADD in phases


def test_steps_of_addition_has_no_negate_phase():
    """加法不应该出现求补阶段。"""
    sc = _check("TC-02")
    phases = {s.phase for s in sc.steps}
    assert M.PHASE_INVERT not in phases
    assert M.PHASE_ADD_ONE not in phases


# ---------------------------------------------------------------- 输入解析

@pytest.mark.parametrize(
    "text, width, base, expected",
    [
        ("-5", 8, "dec", -5),
        ("100", 8, "dec", 100),
        ("-128", 8, "dec", -128),
        ("11111011", 8, "bin", -5),
        ("1000 0000", 8, "bin", -128),
    ],
)
def test_parse_operand_ok(text, width, base, expected):
    """十进制真值与补码位串两种输入方式都要支持。"""
    assert E.parse_operand(text, width, base) == expected


@pytest.mark.parametrize("text", ["", "   ", "abc", "12x", "200", "-129"])
def test_parse_operand_rejects_bad_input(text):
    """空串、非法字符、超范围都要报 InputError。"""
    with pytest.raises(E.InputError):
        E.parse_operand(text, 8)
