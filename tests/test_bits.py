# -*- coding: utf-8 -*-
"""`src/core/bits.py` 单元测试。

对应用例：TC-01 / TC-19 / TC-20 / TC-21 用到的位串，以及字长、越界等模块自身边界。
用例来源：`docs/Test_Case_Matrix.md`

负责人：李昆鹏
"""

import pytest

from src.core import bits as B
from helpers import assert_bits, parse_bits


# ---------------------------------------------------------------- 字长与区间

def test_supported_widths():
    """只支持 4 / 8 / 16 三种字长。"""
    assert B.SUPPORTED_WIDTHS == (4, 8, 16)


@pytest.mark.parametrize(
    "width, expected",
    [(4, (-8, 7)), (8, (-128, 127)), (16, (-32768, 32767))],
)
def test_value_range(width, expected):
    """补码能表示的闭区间：[-2^(n-1), 2^(n-1)-1]。"""
    assert B.value_range(width) == expected


def test_value_range_rejects_unsupported_width():
    """非法字长必须报错，不能静默返回。"""
    with pytest.raises(ValueError):
        B.value_range(7)


# ---------------------------------------------------------------- 整数 → 位串

def test_to_bits_tc01_all_zero():
    """TC-01：0 的补码是全零。"""
    assert_bits(B.to_bits(0, 8), "0000 0000")


def test_to_bits_tc02_pos_operands():
    """TC-02：100 与 50 的补码（正数补码等于原码）。"""
    assert_bits(B.to_bits(100, 8), "0110 0100")
    assert_bits(B.to_bits(50, 8), "0011 0010")


def test_to_bits_tc19_negative():
    """TC-19：-5 的补码是 1111 1011。"""
    assert_bits(B.to_bits(-5, 8), "1111 1011")


def test_to_bits_tc20_min_value():
    """TC-20：8 位最小数 -128 的补码是 1000 0000。"""
    assert_bits(B.to_bits(-128, 8), "1000 0000")


def test_to_bits_tc21_max_value():
    """TC-21：127 的补码是 0111 1111（符号位为 0）。"""
    assert_bits(B.to_bits(127, 8), "0111 1111")


def test_to_bits_other_widths():
    """4 位与 16 位的最小值同样是"符号位 1、其余全 0"。"""
    assert_bits(B.to_bits(-8, 4), "1000")
    assert_bits(B.to_bits(-32768, 16), "1000 0000 0000 0000")
    assert_bits(B.to_bits(-1, 16), "1111 1111 1111 1111")


@pytest.mark.parametrize("value", [128, -129, 1000])
def test_to_bits_out_of_range(value):
    """越界必须报错——(待确认) 异常类型接口未冻结，ValueError / OverflowError 都接受。

    建议张家昂统一成 OverflowError，与 represent.to_twos_complement 保持一致。
    """
    with pytest.raises((ValueError, OverflowError)):
        B.to_bits(value, 8)


# ---------------------------------------------------------------- 位串 → 整数

@pytest.mark.parametrize(
    "literal, expected",
    [
        ("0000 0000", 0),        # TC-01
        ("1111 1011", -5),       # TC-19
        ("1000 0000", -128),     # TC-20
        ("0111 1111", 127),      # TC-21
        ("1111 1111", -1),
        ("1000", -8),            # TC-11，4 位
    ],
)
def test_from_bits(literal, expected):
    """补码位串反解成带符号真值。"""
    assert B.from_bits(parse_bits(literal)) == expected


def test_from_bits_roundtrip():
    """to_bits 与 from_bits 必须互逆。"""
    for width in B.SUPPORTED_WIDTHS:
        lo, hi = B.value_range(width)
        for value in (lo, lo + 1, -1, 0, 1, hi):
            assert B.from_bits(B.to_bits(value, width)) == value


# ---------------------------------------------------------------- 符号位与取反

def test_sign_bit():
    """符号位就是最高位。"""
    assert B.sign_bit(parse_bits("1000 0000")) == 1
    assert B.sign_bit(parse_bits("0111 1111")) == 0


def test_invert_includes_sign_bit_tc19():
    """TC-19：求补第一步是**连同符号位**整体取反，-5 的补码取反得 0000 0100。"""
    assert_bits(B.invert(parse_bits("1111 1011")), "0000 0100")


def test_invert_is_involution():
    """取反两次回到原值。"""
    original = parse_bits("0110 0100")
    assert B.invert(B.invert(original)) == original


# ---------------------------------------------------------------- 补位 / 截断

def test_pad_or_trim_length():
    """pad_or_trim 至少要保证长度等于目标字长。

    (待确认) 符号扩展的具体语义尚未冻结，确认后在此补充等值断言。
    """
    assert len(B.pad_or_trim(parse_bits("0111"), 8)) == 8
    assert len(B.pad_or_trim(parse_bits("0111 1111 1111 1111"), 8)) == 8
    # 长度本来就对时必须原样返回
    assert B.pad_or_trim(parse_bits("1111 1011"), 8) == parse_bits("1111 1011")


# ---------------------------------------------------------------- 合法性校验

@pytest.mark.parametrize(
    "value, expected",
    [
        ([0, 0, 0, 0], True),
        ([1, 0, 1, 1], True),
        ([0, 2], False),
        ([-1, 0], False),
        ([], False),
    ],
)
def test_is_valid_bits(value, expected):
    """只有 0/1 组成的非空序列才算合法位串。"""
    assert B.is_valid_bits(value) is expected
