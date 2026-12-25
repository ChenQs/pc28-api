"""命令行入口：python -m pc28 <命令>

    python -m pc28 latest                 # 最新一期
    python -m pc28 history -n 20          # 最近 20 期
    python -m pc28 calc 1,2,3,...         # 本地算法算三球
    python -m pc28 stats --dim sum        # 和值分布
    python -m pc28 dragon                 # 当前长龙
    python -m pc28 omit                   # 遗漏榜
    python -m pc28 export -o draws.csv    # 导出 CSV
    python -m pc28 status                 # 采集器状态
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .client import DEFAULT_BASE_URL, PC28APIError, PC28Client, summarize
from .engine import PC28Error, parse_numbers


def _emit(payload: object, as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    if isinstance(payload, list):
        for row in payload:
            print(row)
    else:
        print(payload)


def cmd_latest(client: PC28Client, args: argparse.Namespace) -> int:
    draw = client.latest()
    if args.json:
        _emit(_draw_dict(draw), True)
        return 0
    print(f"期号   {draw.issue}")
    print(f"时间   {draw.opened_at}")
    print(f"三球   {draw.ball1} + {draw.ball2} + {draw.ball3} = {draw.sum}")
    print(f"属性   {draw.size} / {draw.parity} / {draw.combo} / {draw.shape}")
    return 0


def cmd_history(client: PC28Client, args: argparse.Namespace) -> int:
    if args.total and args.total > args.limit:
        draws = list(client.iter_history(total=args.total, page_size=args.limit))
    else:
        draws = client.history(limit=args.limit)
    if args.json:
        _emit([_draw_dict(d) for d in draws], True)
        return 0
    print(f"{'期号':<10}{'时间':<21}{'三球':<10}{'和值':<6}{'大小':<7}{'单双':<7}组合")
    for d in draws:
        print(
            f"{d.issue:<10}{d.opened_at:<21}"
            f"{d.ball1}-{d.ball2}-{d.ball3:<6}{d.sum:<6}{d.size:<7}{d.parity:<7}{d.combo}"
        )
    if args.summary:
        print()
        print(json.dumps(summarize(draws), ensure_ascii=False, indent=2))
    return 0


def cmd_calc(client: PC28Client, args: argparse.Namespace) -> int:
    try:
        parsed = parse_numbers(" ".join(args.numbers))
    except ValueError as exc:
        print(f"号码解析失败：{exc}", file=sys.stderr)
        return 2

    if args.remote:
        raw = client.calc(parsed)
        # 服务端 /api/calc 用 num1..num3 命名，本地算法用 ball1..ball3，这里统一成后者。
        result = {
            "ball1": raw.get("num1"),
            "ball2": raw.get("num2"),
            "ball3": raw.get("num3"),
            "sum": raw.get("sum"),
            "size": raw.get("size"),
            "parity": raw.get("parity"),
            "combo": raw.get("combo"),
            "shape": raw.get("shape"),
        }
    else:
        local = client.local_calc(parsed)
        result = local.as_dict()

    if args.json:
        _emit(result, True)
        return 0
    print(f"三球   {result['ball1']} + {result['ball2']} + {result['ball3']} = {result['sum']}")
    print(f"属性   {result['size']} / {result['parity']} / {result['combo']} / {result['shape']}")
    return 0


def cmd_stats(client: PC28Client, args: argparse.Namespace) -> int:
    payload = client.trend(dim=args.dim, window=args.window)
    if args.json:
        _emit(payload, True)
        return 0
    print(f"维度 {payload.get('name')}　窗口 {payload.get('window')} 期")
    print(f"{'取值':<14}{'次数':<8}{'占比':<10}当前连出")
    for item in payload.get("items") or ():
        ratio = item.get("ratio") or 0
        print(
            f"{str(item.get('label')):<14}{item.get('count'):<8}"
            f"{ratio * 100:>6.2f}%   {item.get('last_streak')}"
        )
    return 0


def cmd_dragon(client: PC28Client, args: argparse.Namespace) -> int:
    items = client.dragon(window=args.window)
    if args.json:
        _emit(items, True)
        return 0
    if not items:
        print(f"近 {args.window} 期内没有达到最小长度的长龙。")
        return 0
    for item in items:
        print(json.dumps(item, ensure_ascii=False))
    return 0


def cmd_omit(client: PC28Client, args: argparse.Namespace) -> int:
    payload = client.stats_omit(window=args.window)
    if args.json:
        _emit(payload, True)
        return 0
    print(f"遗漏窗口 {payload.get('window')} 期")
    for dim in payload.get("dimensions") or ():
        name = dim.get("name")
        ranked = sorted(dim.get("items") or (), key=lambda x: x.get("omit") or 0, reverse=True)
        top = ranked[: args.top]
        cells = "  ".join(f"{i.get('label')}={i.get('omit')}" for i in top)
        print(f"{name:<12}{cells}")
    return 0


def cmd_export(client: PC28Client, args: argparse.Namespace) -> int:
    text = client.export_csv_text(limit=args.limit)
    if args.output == "-":
        sys.stdout.write(text)
        return 0
    with open(args.output, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    rows = text.count("\n")
    print(f"已写入 {args.output}（约 {rows} 行）")
    return 0


def cmd_status(client: PC28Client, args: argparse.Namespace) -> int:
    _emit(client.status(), True)
    return 0


def _draw_dict(draw) -> dict:
    return {
        "issue": draw.issue,
        "opened_at": draw.opened_at,
        "ball1": draw.ball1,
        "ball2": draw.ball2,
        "ball3": draw.ball3,
        "sum": draw.sum,
        "size": draw.size,
        "parity": draw.parity,
        "combo": draw.combo,
        "shape": draw.shape,
        "keno_numbers": list(draw.keno_numbers),
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="pc28",
        description="加拿大 PC28 开奖数据命令行工具（数据源 pc2f.cc）",
    )
    p.add_argument("--base-url", default=DEFAULT_BASE_URL, help="接口地址，默认 https://pc2f.cc")
    p.add_argument("--timeout", type=float, default=10.0, help="单次请求超时秒数")
    p.add_argument("--json", action="store_true", help="以 JSON 输出")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("latest", help="最新一期开奖").set_defaults(func=cmd_latest)

    h = sub.add_parser("history", help="历史开奖记录")
    h.add_argument("-n", "--limit", type=int, default=20, help="每页条数，上限 500")
    h.add_argument("-t", "--total", type=int, default=0, help="总共拉取多少期（超过 500 自动翻页）")
    h.add_argument("--summary", action="store_true", help="附带占比汇总")
    h.set_defaults(func=cmd_history)

    c = sub.add_parser("calc", help="把 20 个 Keno 号码算成三球")
    c.add_argument("numbers", nargs="+", help="20 个 1-80 的号码，逗号或空格分隔")
    c.add_argument("--remote", action="store_true", help="改用服务端计算而非本地算法")
    c.set_defaults(func=cmd_calc)

    s = sub.add_parser("stats", help="维度分布")
    s.add_argument("--dim", default="sum", help="sum/size/parity/combo/dragon_tiger/tail")
    s.add_argument("-w", "--window", type=int, default=100, help="统计窗口期数")
    s.set_defaults(func=cmd_stats)

    d = sub.add_parser("dragon", help="当前长龙")
    d.add_argument("-w", "--window", type=int, default=100, help="扫描窗口期数")
    d.set_defaults(func=cmd_dragon)

    o = sub.add_parser("omit", help="遗漏榜")
    o.add_argument("-w", "--window", type=int, default=100, help="统计窗口期数")
    o.add_argument("--top", type=int, default=5, help="每个维度展示前几名")
    o.set_defaults(func=cmd_omit)

    e = sub.add_parser("export", help="导出历史 CSV")
    e.add_argument("-o", "--output", default="-", help="输出文件，默认打印到标准输出")
    e.add_argument("-n", "--limit", type=int, default=5000, help="导出条数，上限 5000")
    e.set_defaults(func=cmd_export)

    sub.add_parser("status", help="采集器状态").set_defaults(func=cmd_status)

    # --json 既是全局开关（pc28 --json latest），也能写在子命令后面
    # （pc28 latest --json）。default=SUPPRESS 保证写在前面时不被子解析器覆盖。
    for sp in sub.choices.values():
        sp.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="以 JSON 输出")

    return p


def _force_utf8_output() -> None:
    """把标准输出/错误切到 UTF-8。

    输出里会带中文（属性、说明）。在非 UTF-8 的终端或重定向到文件时，
    print 会抛 UnicodeEncodeError（Windows 的 cp1252 控制台最常见），
    这里统一改成 UTF-8 + replace，宁可显示 ? 也不让整条命令崩掉。
    """
    for stream in (sys.stdout, sys.stderr):
        encoding = (getattr(stream, "encoding", "") or "").lower()
        if encoding.replace("_", "-") in ("utf-8", "utf8"):
            continue
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass


def main(argv: Sequence[str] | None = None) -> int:
    _force_utf8_output()
    parser = build_parser()
    args = parser.parse_args(argv)
    client = PC28Client(base_url=args.base_url, timeout=args.timeout)
    try:
        return args.func(client, args)
    except PC28APIError as exc:
        print(f"接口错误：{exc}", file=sys.stderr)
        return 1
    except PC28Error as exc:
        print(f"算法错误：{exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
