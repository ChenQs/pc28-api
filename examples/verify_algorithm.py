"""用真实开奖数据反验本地 PC28 算法。

拉取最近若干期，把每期的 20 个 Keno 号码用本地算法重算一遍，
与接口返回的三球、和值、大小单双、组合、形态逐项比对。

    python examples/verify_algorithm.py            # 默认 200 期
    python examples/verify_algorithm.py -n 500     # 最多 500 期
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pc28 import PC28Client, calculate  # noqa: E402

FIELDS = ("ball1", "ball2", "ball3", "sum", "size", "parity", "combo", "shape")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("-n", "--count", type=int, default=200, help="验证期数，上限 500")
    ap.add_argument("--base-url", default="https://pc2f.cc")
    args = ap.parse_args()

    count = max(1, min(500, args.count))
    with PC28Client(base_url=args.base_url) as client:
        draws = client.history(limit=count)

    checked = 0
    skipped = 0
    mismatches: list[tuple[str, str, object, object]] = []

    for draw in draws:
        if len(draw.keno_numbers) != 20:
            skipped += 1
            continue

        local = calculate(draw.keno_numbers).as_dict()
        remote = {
            "ball1": draw.ball1,
            "ball2": draw.ball2,
            "ball3": draw.ball3,
            "sum": draw.sum,
            "size": draw.size,
            "parity": draw.parity,
            "combo": draw.combo,
            "shape": draw.shape,
        }
        for field in FIELDS:
            if local[field] != remote[field]:
                mismatches.append((draw.issue, field, local[field], remote[field]))
        checked += 1

    print(f"样本 {len(draws)} 期，已核验 {checked} 期，跳过 {skipped} 期（缺少 20 个原始号码）")
    if checked:
        print(f"字段比对 {checked * len(FIELDS)} 项，不一致 {len(mismatches)} 项")

    if mismatches:
        for issue, field, local_v, remote_v in mismatches[:20]:
            print(f"  期号 {issue} 字段 {field}：本地 {local_v!r} ≠ 接口 {remote_v!r}")
        return 1

    print("本地算法与接口数据完全一致。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
