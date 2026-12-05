# -*- coding: utf-8 -*-
"""`src/core/overflow.py` 单元测试（三种溢出判定必须互相印证）。

对应用例：TC-02 / TC-03 / TC-04 / TC-05 / TC-06 / TC-15 / TC-16 等
背景：`Project_Requirements_and_Design.md` 第 9 节

负责人：李昆鹏
"""

import pytest

from src.core import adders as A
from src.core import overflow as O
from helpers import parse_bits


def _detect(a: str, b: str):
    """先做加法拿到结果与 C_n，再交给溢出判定。"""
    sum_bits, _columns, c_out = A.add(parse_bits(a), parse_bits(b))
    report = O.detect(parse_bits(a), parse_bits(b), sum_bits, c_out)
    return report, c_out


def _assert_report(report, expect_overflowed: bool, expect_c_out: int, expect_c_sign_in: int):
    """统一检查：结论、两个进位、三方法一致。"""
    assert report.overflowed is expect_overflowed
    assert report.c_out == expect_c_out
    assert report.c_sign_in == expect_c_sign_in
    assert report.consistent is True, "三种判定方法结论不一致，实现有 Bug"
    assert len(report.method_results) == 3, "三种方法都要有文字结论"
    for name, verdict, detail in report.method_results:
        assert isinstance(name, str) and name
        assert isinstance(verdict, bool)
        assert verdict is expect_overflowed, f"{name} 的结论与最终结论不一致"
        assert isinstance(detail, str) and detail


# ---------------------------------------------------------------- 溢出的情形

def test_tc02_pos_plus_pos_overflow():
    """TC-02：正 + 正 = 负，C8 = 0、C7 = 1，正溢。"""
    report, c_out = _detect("0110 0100", "0011 0010")
    _assert_report(report, True, c_out, 1)


def test_tc03_neg_plus_neg_overflow():
    """TC-03：负 + 负 = 正，C8 = 1、C7 = 0，负溢。"""
    report, c_out = _detect("1001 1100", "1100 1110")
    _assert_report(report, True, c_out, 0)


def test_tc04_upper_boundary_overflow():
    """TC-04：127 + 1 撞上上边界。"""
    report, c_out = _detect("0111 1111", "0000 0001")
    _assert_report(report, True, c_out, 1)


def test_tc05_lower_boundary_overflow():
    """TC-05：-128 + -1 撞下边界。"""
    report, c_out = _detect("1000 0000", "1111 1111")
    _assert_report(report, True, c_out, 0)


def test_tc13_sign_bit_flip_overflow():
    """TC-13：64 + 64 = -128，符号位被翻转。"""
    report, c_out = _detect("0100 0000", "0100 0000")
    _assert_report(report, True, c_out, 1)


def test_tc16_carry_chain_overflow():
    """TC-16：120 + 10 连续进位后符号位翻转。"""
    report, c_out = _detect("0111 1000", "0000 1010")
    _assert_report(report, True, c_out, 1)


# ---------------------------------------------------------------- 不溢出的情形

def test_tc15_both_carries_but_no_overflow():
    """TC-15（关键陷阱）：C8 = C7 = 1，V = 1 ⊕ 1 = 0，**不溢出**。

    凡是把"有进位"当成"溢出"的实现，都会在这条上翻车。
    """
    report, c_out = _detect("1111 1011", "1111 1010")
    _assert_report(report, False, c_out, 1)


def test_tc06_opposite_signs_no_overflow():
    """TC-06：异号相加，两个进位都是 1，不溢出。"""
    report, c_out = _detect("1111 1011", "0000 1100")
    _assert_report(report, False, c_out, 1)


def test_tc07_subtraction_no_overflow():
    """TC-07：100 - 50 转成加法后不溢出。"""
    report, c_out = _detect("0110 0100", "1100 1110")
    _assert_report(report, False, c_out, 1)


def test_tc01_zero_no_overflow():
    """TC-01：全零基线。"""
    report, c_out = _detect("0000 0000", "0000 0000")
    _assert_report(report, False, c_out, 0)


def test_tc09_min_value_plus_zero_no_overflow():
    """TC-09：-128 + 0 不溢出，结果仍是 -128。"""
    report, c_out = _detect("1000 0000", "0000 0000")
    _assert_report(report, False, c_out, 0)


# ---------------------------------------------------------------- 三种方法一致性

@pytest.mark.parametrize(
    "a, b",
    [
        ("0000 0000", "0000 0000"),   # TC-01
        ("0110 0100", "0011 0010"),   # TC-02
        ("1001 1100", "1100 1110"),   # TC-03
        ("0111 1111", "0000 0001"),   # TC-04
        ("1000 0000", "1111 1111"),   # TC-05
        ("1111 1011", "0000 1100"),   # TC-06
        ("0110 0100", "1100 1110"),   # TC-07
        ("1000 0000", "0000 0000"),   # TC-09
        ("0100 0000", "0100 0000"),   # TC-13
        ("0000 0001", "1111 1111"),   # TC-14
        ("1111 1011", "1111 1010"),   # TC-15
        ("0111 1000", "0000 1010"),   # TC-16
    ],
)
def test_three_methods_agree(a, b):
    """单符号位 / 双符号位 / 操作数符号法，三种方法的结论必须一致。

    这是本项目教学价值的核心：三个角度算同一次运算，答案只能有一个。
    """
    report, _ = _detect(a, b)
    verdicts = {verdict for _name, verdict, _detail in report.method_results}
    assert verdicts == {report.overflowed}
    assert report.consistent is True


def test_validate_consistent_accepts_good_report():
    """一致性校验函数对正常报告不应抛异常。"""
    report, _ = _detect("1111 1011", "1111 1010")
    assert O.validate_consistent(report) is None
