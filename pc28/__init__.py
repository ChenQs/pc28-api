"""pc28 —— 加拿大 PC28 开奖数据的 Python 客户端与本地算法实现。

数据源：https://pc2f.cc  （公开开奖数据接口，无需 API Key）

    >>> from pc28 import PC28Client
    >>> with PC28Client() as c:
    ...     draw = c.latest()
    ...     print(draw.issue, draw.ball1, draw.ball2, draw.ball3, draw.sum)
"""

from .client import (
    DEFAULT_BASE_URL,
    DEFAULT_TIMEOUT,
    TREND_DIMENSIONS,
    Draw,
    PC28APIError,
    PC28Client,
    summarize,
)
from .engine import (
    BALL_POSITIONS,
    KENO_COUNT,
    PC28Error,
    Result,
    calculate,
    classify_ball,
    combo_of,
    parse_numbers,
    parity_of,
    shape_of,
    size_of,
)

__version__ = "1.0.0"

__all__ = [
    "BALL_POSITIONS",
    "DEFAULT_BASE_URL",
    "DEFAULT_TIMEOUT",
    "Draw",
    "KENO_COUNT",
    "PC28APIError",
    "PC28Client",
    "PC28Error",
    "Result",
    "TREND_DIMENSIONS",
    "__version__",
    "calculate",
    "classify_ball",
    "combo_of",
    "parse_numbers",
    "parity_of",
    "shape_of",
    "size_of",
    "summarize",
]
