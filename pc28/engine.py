"""加拿大 PC28 核心算法（纯标准库，无第三方依赖）。

算法：BCLC Keno 每期开出 20 个号码（1-80），升序排列后按三组固定位置
取和值的个位，得到三球；三球相加即和值，范围 0-27。

    球1 = 第 2/5/8/11/14/17 位之和的个位
    球2 = 第 3/6/9/12/15/18 位之和的个位
    球3 = 第 4/7/10/13/16/19 位之和的个位

位置均为 1 基下标，对应升序后的索引 1、4、7、10、13、16 等。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

KENO_MIN = 1
KENO_MAX = 80
KENO_COUNT = 20

# 三球各自取用的升序位置，1 基。
BALL_POSITIONS: tuple[tuple[int, ...], ...] = (
    (2, 5, 8, 11, 14, 17),
    (3, 6, 9, 12, 15, 18),
    (4, 7, 10, 13, 16, 19),
)

# 大小：0-13 小，14-27 大。
SMALL_MAX_SUM = 13

# 单球三态：极 / 边 / 中。
_EXTREME = frozenset({0, 1, 8, 9})
_EDGE = frozenset({2, 3, 6, 7})


class PC28Error(ValueError):
    """号码不合法时抛出。"""


@dataclass(frozen=True)
class Result:
    """一次 PC28 计算的完整结果。"""

    numbers: tuple[int, ...]
    sorted_numbers: tuple[int, ...]
    digits: tuple[int, int, int]
    sum: int
    size: str
    parity: str
    combo: str
    shape: str

    @property
    def ball1(self) -> int:
        return self.digits[0]

    @property
    def ball2(self) -> int:
        return self.digits[1]

    @property
    def ball3(self) -> int:
        return self.digits[2]

    def as_dict(self) -> dict:
        return {
            "ball1": self.ball1,
            "ball2": self.ball2,
            "ball3": self.ball3,
            "sum": self.sum,
            "size": self.size,
            "parity": self.parity,
            "combo": self.combo,
            "shape": self.shape,
        }


def size_of(total: int) -> str:
    """和值划大小：<=13 为 small，其余 big。"""
    return "small" if total <= SMALL_MAX_SUM else "big"


def parity_of(total: int) -> str:
    """和值划单双。"""
    return "even" if total % 2 == 0 else "odd"


def combo_of(digits: Sequence[int]) -> str:
    """判定三球组合类型，优先级：豹子 > 对子 > 顺子 > 杂六。

    顺子只认升序连续（0-1-2 … 7-8-9 共 8 组），循环顺（8-9-0、9-0-1）归杂六。
    """
    a, b, c = sorted(digits)
    if a == c:
        return "leopard"
    if a == b or b == c:
        return "pair"
    if b == a + 1 and c == b + 1:
        return "straight"
    return "mixed"


def classify_ball(n: int) -> str:
    """单球归入 极 / 边 / 中。"""
    if n in _EXTREME:
        return "极"
    if n in _EDGE:
        return "边"
    return "中"


def shape_of(digits: Sequence[int]) -> str:
    """按球序输出三态组合，如 "极极边"。"""
    return "".join(classify_ball(d) for d in digits)


def calculate(numbers: Sequence[int]) -> Result:
    """将 20 个 Keno 号码转换为三球、和值与派生属性。

    >>> calculate([2, 7, 13, 14, 22, 25, 28, 31, 36, 42,
    ...            43, 44, 49, 51, 54, 59, 65, 66, 67, 76]).sum
    26
    """
    numbers = tuple(numbers)
    if len(numbers) != KENO_COUNT:
        raise PC28Error(f"keno number count must be {KENO_COUNT}, got {len(numbers)}")
    for n in numbers:
        if not isinstance(n, int):
            raise PC28Error(f"keno number must be int, got {type(n).__name__}")
        if n < KENO_MIN or n > KENO_MAX:
            raise PC28Error(f"keno number out of range [{KENO_MIN},{KENO_MAX}]: {n}")

    ordered = tuple(sorted(numbers))
    digits = tuple(sum(ordered[p - 1] for p in positions) % 10 for positions in BALL_POSITIONS)
    total = sum(digits)

    return Result(
        numbers=numbers,
        sorted_numbers=ordered,
        digits=digits,  # type: ignore[arg-type]
        sum=total,
        size=size_of(total),
        parity=parity_of(total),
        combo=combo_of(digits),
        shape=shape_of(digits),
    )


def parse_numbers(raw: str) -> tuple[int, ...]:
    """把 "1,2,3" / "1 2 3" / "1;2;3" 解析成整数元组。"""
    out: list[int] = []
    for token in raw.replace(";", ",").replace("\t", ",").replace("\n", ",").replace(" ", ",").split(","):
        token = token.strip()
        if token:
            out.append(int(token))
    return tuple(out)
