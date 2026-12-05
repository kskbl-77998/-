# -*- coding: utf-8 -*-
"""`src/core/adders.py` 单元测试（逐列全加器与进位链）。

对应用例：TC-01 ~ TC-16 的加法部分
背景：`docs/algorithm_notes.md` 第 2 节

负责人：李昆鹏
"""

import pytest

from src.core import adders as A
from helpers import assert_bits, parse_bits


def _add(a: str, b: str):
    """按字面量调用 add，返回 (sum_bits, columns, c_out)。"""
    return A.add(parse_bits(a), parse_bits(b))


def _check_full_adder(a: int, b: int, cin: int) -> tuple:
    """教材上的全加器真值：S = A⊕B⊕Cin，Cout = AB + (A⊕B)Cin。"""
    s = a ^ b ^ cin
    cout = (a & b) | ((a ^ b) & cin)
    return s, cout


# ---------------------------------------------------------------- 用例矩阵

def test_tc01_zero_plus_zero():
    """TC-01：0 + 0 = 0，两位进位都是 0。"""
    sum_bits, columns, c_out = _add("0000 0000", "0000 0000")
    assert_bits(sum_bits, "0000 0000")
    assert c_out == 0
    assert columns[-2].cout == 0


def test_tc02_pos_plus_pos_overflow():
    """TC-02：100 + 50 = 1001 0110，C8 = 0、C7 = 1。"""
    sum_bits, columns, c_out = _add("0110 0100", "0011 0010")
    assert_bits(sum_bits, "1001 0110")
    assert c_out == 0
    assert columns[-2].cout == 1, "最高数值位向符号位的进位 C7 应为 1"


def test_tc03_neg_plus_neg_overflow():
    """TC-03：-100 + -50 = 0110 1010，C8 = 1、C7 = 0。"""
    sum_bits, columns, c_out = _add("1001 1100", "1100 1110")
    assert_bits(sum_bits, "0110 1010")
    assert c_out == 1
    assert columns[-2].cout == 0


def test_tc04_upper_boundary():
    """TC-04：127 + 1 = 1000 0000，进位上溢。"""
    sum_bits, _, c_out = _add("0111 1111", "0000 0001")
    assert_bits(sum_bits, "1000 0000")
    assert c_out == 0


def test_tc05_lower_boundary():
    """TC-05：-128 + -1 = 0111 1111，进位溢出。"""
    sum_bits, _, c_out = _add("1000 0000", "1111 1111")
    assert_bits(sum_bits, "0111 1111")
    assert c_out == 1


def test_tc07_subtraction_as_addition():
    """TC-07：100 - 50 实际做的是 0110 0100 + 1100 1110 = 0011 0010。"""
    sum_bits, _, c_out = _add("0110 0100", "1100 1110")
    assert_bits(sum_bits, "0011 0010")
    assert c_out == 1


def test_tc09_min_value_plus_zero():
    """TC-09：-128 + 0 = -128（1000 0000 原样保留）。"""
    sum_bits, _, c_out = _add("1000 0000", "0000 0000")
    assert_bits(sum_bits, "1000 0000")
    assert c_out == 0


def test_tc15_two_carries_no_overflow():
    """TC-15（最容易被写错的一条）：-5 + -6 = 1111 0101，C8 = C7 = 1。

    两个进位都是 1 时 C8 ⊕ C7 = 0，不溢出——把溢出判成"有进位就溢出"的实现会挂在这。
    """
    sum_bits, columns, c_out = _add("1111 1011", "1111 1010")
    assert_bits(sum_bits, "1111 0101")
    assert c_out == 1
    assert columns[-2].cout == 1


def test_tc16_carry_chain_flips_sign():
    """TC-16：120 + 10 = 1000 0010，进位一路传到符号位。"""
    sum_bits, _, c_out = _add("0111 1000", "0000 1010")
    assert_bits(sum_bits, "1000 0010")
    assert c_out == 0


# ---------------------------------------------------------------- 结构不变量

@pytest.mark.parametrize(
    "a, b",
    [
        ("0000 0000", "0000 0000"),
        ("0110 0100", "0011 0010"),
        ("1111 1011", "1111 1010"),
        ("1000 0000", "1111 1111"),
        ("0111 1111", "0000 0001"),
    ],
)
def test_column_invariants(a, b):
    """每一列都必须满足全加器真值，且进位链首尾正确。

    这是不依赖具体数值的结构性检查：即使我手写的期望值有错，这条也能兜住。
    """
    a_bits, b_bits = parse_bits(a), parse_bits(b)
    sum_bits, columns, c_out = _add(a, b)

    assert len(sum_bits) == 8
    assert len(columns) == 8, "columns 的长度必须等于字长"

    cin = 0
    for i, col in enumerate(columns):
        assert col.index == i, "columns 从 b0 开始，index 依次递增"
        # 位列表索引 0 是符号位，这里 i 是位序号，所以取反着取
        assert col.a == a_bits[-1 - i]
        assert col.b == b_bits[-1 - i]
        assert col.cin == cin, f"第 {i} 列的进位没有从低位传上来"
        s, carry = _check_full_adder(col.a, col.b, col.cin)
        assert col.s == s
        assert col.cout == carry
        assert sum_bits[-1 - i] == s
        cin = col.cout

    assert cin == c_out, "最高列向外的进位必须等于返回的 C_n"


def test_add_length_mismatch():
    """两个操作数字长不一致必须报错，不允许悄悄截断。"""
    with pytest.raises((ValueError, AssertionError)):
        A.add(parse_bits("0111"), parse_bits("0111 1111"))


# ---------------------------------------------------------------- 末位加一

def test_add_one_plain():
    """0000 0100 + 1 = 0000 0101，只有最低位有进位。"""
    bits, chain = A.add_one(parse_bits("0000 0100"))
    assert_bits(bits, "0000 0101")
    assert len(chain) == 8


def test_add_one_all_ones_wraps():
    """全 1 加一会一路进位并丢掉最外层进位，得全零。"""
    bits, _ = A.add_one(parse_bits("1111 1111"))
    assert_bits(bits, "0000 0000")


def test_add_one_zero():
    """0 + 1 = 1。"""
    bits, _ = A.add_one(parse_bits("0000 0000"))
    assert_bits(bits, "0000 0001")
