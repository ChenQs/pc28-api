"""导出历史开奖为 CSV，并做一次大小/单双占比核对。

    python examples/export_csv.py                 # 写到 draws.csv
    python examples/export_csv.py -o out.csv -n 1000
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pc28 import PC28Client, summarize  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("-o", "--output", default="draws.csv")
    ap.add_argument("-n", "--limit", type=int, default=500, help="导出条数，上限 5000")
    args = ap.parse_args()

    with PC28Client() as client:
        # 优先用服务端导出的 CSV，字段由服务端保证，避免本地映射出错。
        text = client.export_csv_text(limit=max(1, min(5000, args.limit)))
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"已写入 {args.output}（{len(text.splitlines()) - 1} 行数据）")

        draws = client.history(limit=min(500, args.limit))
        stats = summarize(draws)

    print()
    print(f"近 {stats['count']} 期（{stats['first_issue']} ~ {stats['last_issue']}）")
    print(f"平均和值 {stats['avg_sum']}")
    for name, key in (("大小", "size"), ("单双", "parity"), ("组合", "combo")):
        parts = "　".join(f"{k} {v} ({v / stats['count'] * 100:.2f}%)" for k, v in stats[key].items())
        print(f"{name}　{parts}")


if __name__ == "__main__":
    main()
