# -*- coding: utf-8 -*-
"""测试公用小工具：位串字面量 ↔ 位列表，以及带可读报错的断言。

位串一律按 b7…b0 书写，**最左边是符号位**，与 `docs/Test_Case_Matrix.md` 一致。

负责人：李昆鹏
"""

from typing import Iterable, List


def parse_bits(text: str) -> List[int]:
    """把字面量 `"1001 0110"` 转成 `[1, 0, 0, 1, 0, 1, 1, 0]`。空格会被忽略。"""
    digits = [c for c in text if c in "01"]
    if not digits:
        raise ValueError(f"位串字面量不合法：{text!r}")
    return [int(c) for c in digits]


def fmt_bits(bits: Iterable[int]) -> str:
    """把位列表格式化成 `"1001 0110"`，每 4 位空一格，方便肉眼对齐。"""
    text = "".join(str(int(b)) for b in bits)
    return " ".join(text[i:i + 4] for i in range(0, len(text), 4))


def assert_bits(actual, expected: str, note: str = "") -> None:
    """断言位列表与位串字面量相等，失败时打印左右对齐的对比信息。

    >>> assert_bits([1, 1, 1, 1, 1, 0, 1, 1], "1111 1011")
    """
    exp = parse_bits(expected)
    got = list(actual)
    prefix = f"{note}：" if note else ""
    assert got == exp, f"{prefix}期望 {fmt_bits(exp)}，实际 {fmt_bits(got)}"
