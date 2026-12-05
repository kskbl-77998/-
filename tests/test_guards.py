# -*- coding: utf-8 -*-
"""边界与防御性测试：非法输入、空输入、内部一致性断言。

这一组不属于 `docs/Test_Case_Matrix.md` 的 TC 编号（那 22 条测的是"算得对不对"），
它测的是"喂错东西会不会安静地算错"——比如传个空位串、传个字符串当位串。

补这组用例的直接原因：覆盖率报告显示
    bits.py 85% / adders.py 94% / overflow.py 95%
低于组内标准（见 `docs/Test_Case_Matrix.md` 第四节），
缺的就是这些"错误分支"从没被跑到。

负责人：李昆鹏
"""

import pytest

from src.core import adders as A
from src.core import bits as B
from src.core import engine as E
from src.core import negate as N
from src.core import overflow as O
from src.core.models import OverflowReport


# ---------------------------------------------------------------- bits

@pytest.mark.parametrize("bad", [[0, 2], [-1, 0], []])
def test_from_bits_rejects_bad_sequence(bad):
    """不是 0/1 组成的位串、或者空位串，解出来没有意义，必须报错。"""
    with pytest.raises(ValueError):
        B.from_bits(bad)


def test_sign_bit_rejects_empty():
    """空位串没有符号位。"""
    with pytest.raises(ValueError):
        B.sign_bit([])


@pytest.mark.parametrize("bad", [None, 5, 3.14])
def test_is_valid_bits_tolerates_non_sequence(bad):
    """传进来的根本不是序列（None、数字）时要返回 False，而不是把 TypeError 抛给界面。"""
    assert B.is_valid_bits(bad) is False


def test_to_string_and_from_string_roundtrip():
    """位列表 ↔ 字符串互转，供日志输出与用户输入解析。"""
    assert B.to_string([1, 0, 1]) == "101"
    assert B.from_string("101") == [1, 0, 1]
    assert B.from_string(" 0110 ") == [0, 1, 1, 0]


@pytest.mark.parametrize("bad", ["", "   ", "10a", "10 1"])
def test_from_string_rejects_bad_text(bad):
    """空串、含非 0/1 字符的串要抛 ValueError。"""
    with pytest.raises(ValueError):
        B.from_string(bad)


# ---------------------------------------------------------------- adders

def test_add_rejects_empty_operands():
    """空位串不能相加（长度相等但长度为 0，必须拦下来）。"""
    with pytest.raises(ValueError):
        A.add([], [])


def test_add_one_rejects_empty():
    """空位串没有"末位"。"""
    with pytest.raises(ValueError):
        A.add_one([])


# ---------------------------------------------------------------- negate

def test_negate_rejects_empty():
    """空位串不能求补。"""
    with pytest.raises(ValueError):
        N.negate([])


# ---------------------------------------------------------------- overflow

def test_validate_consistent_raises_on_inconsistent_report():
    """三种方法结论不一致时必须抛 AssertionError，并把每种方法的结论写进报错里。

    这是唯一能测到这条分支的办法：真实运算里三种方法永远一致，
    所以要手工造一个"坏"的报告出来喂给它。
    """
    bad = OverflowReport(
        overflowed=True,
        c_out=0,
        c_sign_in=1,
        method_results=[("单符号位", True, "V = 1"), ("双符号位", False, "正常"), ("操作数符号法", True, "同号得异号")],
        consistent=False,
    )
    with pytest.raises(AssertionError) as excinfo:
        O.validate_consistent(bad)
    message = str(excinfo.value)
    assert "不一致" in message
    assert "单符号位" in message and "双符号位" in message


# ---------------------------------------------------------------- engine 输入解析

def test_parse_operand_rejects_bad_width():
    """字长只支持 4 / 8 / 16。"""
    with pytest.raises(E.InputError):
        E.parse_operand("1", 7)


def test_parse_operand_bin_rejects_non_binary_chars():
    """按补码位串解析时，出现 0/1 以外的字符要报错。"""
    with pytest.raises(E.InputError):
        E.parse_operand("10a1", 8, "bin")


def test_parse_operand_bin_rejects_wrong_length():
    """位串位数必须正好等于字长，不能靠"看着像"就收下。"""
    with pytest.raises(E.InputError):
        E.parse_operand("101", 8, "bin")


def test_parse_operand_rejects_unknown_base():
    """只支持 dec 与 bin，其它进制不许静默按十进制处理。"""
    with pytest.raises(E.InputError):
        E.parse_operand("1", 8, "hex")


def test_parse_operand_bin_ignores_spaces_and_underscores():
    """界面上显示成 `1000 0000` 的位串要能直接粘回来解析。"""
    assert E.parse_operand("1000 0000", 8, "bin") == -128
    assert E.parse_operand("1000_0000", 8, "bin") == -128
