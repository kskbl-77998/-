# -*- coding: utf-8 -*-
"""`src/core/represent.py` 单元测试（四码互转）。

对应用例：TC-17 ~ TC-22
背景：`Project_Requirements_and_Design.md` 6.5 节

负责人：李昆鹏
"""

import pytest

from src.core import represent as R
from helpers import assert_bits


# ---------------------------------------------------------------- 正向用例

def test_tc17_zero_codes():
    """TC-17：0 的原码 / 反码 / 补码都是全零，移码是 1000 0000。"""
    codes = R.four_codes(0, 8)
    assert codes["true"] == 0
    assert_bits(codes["sign_magnitude"], "0000 0000")
    assert_bits(codes["ones"], "0000 0000")
    assert_bits(codes["twos"], "0000 0000")
    assert_bits(codes["offset"], "1000 0000")


def test_tc18_negative_zero():
    """TC-18：Python 的 int 不区分 ±0，故真正被断言的是"补码唯一"。

    -0 的原码 1000 0000 属于符号位层面的表示，界面上由四码对照表单独展示；
    这里能验证的是：+0 的补码只有一种表示，且移码与补码只差符号位。
    """
    assert R.to_twos_complement(0, 8) == R.to_twos_complement(-0, 8) == [0] * 8
    assert_bits(R.to_sign_magnitude(0, 8), "0000 0000")
    # 移码 = 补码符号位取反
    twos = R.to_twos_complement(0, 8)
    offset = R.to_offset_binary(0, 8)
    assert offset[0] == 1 - twos[0]
    assert offset[1:] == twos[1:]


def test_tc19_minus_five_codes():
    """TC-19：-5 的四码，也是设计文档图 1 的算例。"""
    codes = R.four_codes(-5, 8)
    assert codes["true"] == -5
    assert_bits(codes["sign_magnitude"], "1000 0101")
    assert_bits(codes["ones"], "1111 1010")
    assert_bits(codes["twos"], "1111 1011")
    assert_bits(codes["offset"], "0111 1011")


def test_tc21_max_value_codes():
    """TC-21：127 是正数，原码 / 反码 / 补码三者相同，移码最高位翻转。"""
    codes = R.four_codes(127, 8)
    assert_bits(codes["sign_magnitude"], "0111 1111")
    assert_bits(codes["ones"], "0111 1111")
    assert_bits(codes["twos"], "0111 1111")
    assert_bits(codes["offset"], "1111 1111")


def test_tc22_minus_one_16bit():
    """TC-22：16 位下 -1 的补码是全 1，16 位全 1 即 -1。"""
    codes = R.four_codes(-1, 16)
    assert_bits(codes["sign_magnitude"], "1000 0000 0000 0001")
    assert_bits(codes["ones"], "1111 1111 1111 1110")
    assert_bits(codes["twos"], "1111 1111 1111 1111")
    assert_bits(codes["offset"], "0111 1111 1111 1111")


# ---------------------------------------------------------------- 特例：最小数

def test_tc20_min_value_has_no_sign_magnitude():
    """TC-20：-2^(n-1) 没有原码与反码，必须返回 None 而不是编一个出来。"""
    codes = R.four_codes(-128, 8)
    assert codes["sign_magnitude"] is None
    assert codes["ones"] is None
    assert_bits(codes["twos"], "1000 0000")
    assert_bits(codes["offset"], "0000 0000")


def test_min_value_none_direct_calls():
    """单独调用两个转换函数也要返回 None。"""
    assert R.to_sign_magnitude(-128, 8) is None
    assert R.to_ones_complement(-128, 8) is None
    # 4 位下的最小值 -8 同理
    assert R.to_sign_magnitude(-8, 4) is None
    assert R.to_ones_complement(-8, 4) is None


# ---------------------------------------------------------------- 结构约定

def test_four_codes_keys():
    """four_codes 的返回结构是界面与测试的共同契约。"""
    codes = R.four_codes(-5, 8)
    assert set(codes) == {"true", "sign_magnitude", "ones", "twos", "offset"}


def test_sign_magnitude_magnitude_bits():
    """原码除符号位之外就是绝对值的二进制。"""
    bits = R.to_sign_magnitude(-5, 8)
    assert bits[0] == 1
    assert bits[1:] == [0, 0, 0, 0, 1, 0, 1]


def test_ones_complement_is_inverted_sign_magnitude():
    """正数三码相同；反码等于原码除符号位外逐位取反。"""
    for value in (-5, -100, -1):
        sm = R.to_sign_magnitude(value, 8)
        ones = R.to_ones_complement(value, 8)
        assert ones[0] == sm[0]
        assert ones[1:] == [1 - b for b in sm[1:]]


# ---------------------------------------------------------------- 越界

@pytest.mark.parametrize("value", [128, -129])
def test_to_twos_complement_out_of_range(value):
    """补码转换越界必须抛 OverflowError。"""
    with pytest.raises(OverflowError):
        R.to_twos_complement(value, 8)


@pytest.mark.parametrize("value", [128, -129])
def test_to_sign_magnitude_out_of_range(value):
    """原码 / 反码越界也必须抛异常（不超过字长能表示的范围）。"""
    with pytest.raises((ValueError, OverflowError)):
        R.to_sign_magnitude(value, 8)
