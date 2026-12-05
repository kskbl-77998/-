# -*- coding: utf-8 -*-
"""`src/core/negate.py` 单元测试（求补：取反加一）。

对应用例：TC-19（-5 求补）、TC-20 / TC-10（最小数无相反数）
背景：`docs/algorithm_notes.md`

负责人：李昆鹏
"""

import pytest

from src.core import negate as N
from helpers import assert_bits, fmt_bits, parse_bits


def test_negate_positive_to_negative():
    """5 求补得 -5：0000 0101 → 1111 1011。"""
    result = N.negate(parse_bits("0000 0101"))
    assert result is not None
    assert_bits(result[0], "1111 1011")


def test_negate_tc19_negative_to_positive():
    """TC-19：-5 求补得 5。"""
    result = N.negate(parse_bits("1111 1011"))
    assert result is not None
    assert_bits(result[0], "0000 0101")


def test_negate_zero_is_zero():
    """0 的相反数还是 0（进位链会一路进位到符号位之外）。"""
    result = N.negate(parse_bits("0000 0000"))
    assert result is not None
    assert_bits(result[0], "0000 0000")


def test_tc20_min_value_has_no_opposite():
    """TC-20 / TC-10 核心：8 位 -128 没有相反数，必须返回 None。

    这条是"不能静默算错"的底线——返回 1000 0000 就等于把 -128 当成 +128 了。
    """
    assert N.negate(parse_bits("1000 0000")) is None
    # 4 位下的最小值 -8 同理
    assert N.negate(parse_bits("1000")) is None


def test_negate_returns_three_parts():
    """返回 (结果位串, 进位链, 步骤 trace) 三段，长度与字长对得上。"""
    result = N.negate(parse_bits("0000 0101"))
    assert isinstance(result, tuple) and len(result) == 3

    bits, carry_chain, trace = result
    assert len(bits) == 8
    assert len(carry_chain) == 8
    assert isinstance(trace, list) and trace, "trace 不能为空，界面要拿它做逐位动画"


def test_negate_trace_shape():
    """trace 每项都要有 index / phase / col / detail，界面才算得出高亮。

    phase 只能是求补的两个阶段：invert（取反）与 add_one（末位加一）。
    """
    _, _, trace = N.negate(parse_bits("1111 1011"))
    allowed = {"invert", "add_one"}
    for i, item in enumerate(trace, start=1):
        assert set(item) >= {"index", "phase", "col", "detail"}
        assert item["phase"] in allowed
        assert item["index"] == i, "trace 的 index 应从 1 开始连续递增"
        assert isinstance(item["detail"], str) and item["detail"].strip()


def test_negate_twice_is_identity():
    """连续求补两次回到原值（最小数除外，它本来就无相反数）。"""
    for literal in ("0000 0101", "1111 1011", "0000 0001", "0111 1111"):
        once = N.negate(parse_bits(literal))
        assert once is not None
        twice = N.negate(once[0])
        assert twice is not None
        assert fmt_bits(twice[0]) == fmt_bits(parse_bits(literal))
