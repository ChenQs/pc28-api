"""最小示例：读取最新一期并打印。

    python examples/latest.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pc28 import PC28Client  # noqa: E402


def main() -> None:
    with PC28Client() as client:
        draw = client.latest()

    print(f"期号 {draw.issue}　{draw.opened_at}")
    print(f"三球 {draw.ball1} + {draw.ball2} + {draw.ball3} = {draw.sum}")
    print(f"大小 {draw.size}　单双 {draw.parity}　组合 {draw.combo}　形态 {draw.shape}")
    print(f"原始 20 个 Keno 号码：{', '.join(map(str, draw.keno_numbers))}")


if __name__ == "__main__":
    main()
