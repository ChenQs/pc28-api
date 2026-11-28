"""pc2f.cc 开奖数据 API 的 Python 客户端（纯标准库，无第三方依赖）。"""

from __future__ import annotations

import csv
import io
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Iterable, Iterator, Sequence

from .engine import Result, calculate, parse_numbers

DEFAULT_BASE_URL = "https://pc2f.cc"
DEFAULT_TIMEOUT = 10.0
DEFAULT_USER_AGENT = "pc28-api-python/1.0 (+https://pc2f.cc/docs.html)"

# /api/trend/{dim} 支持的维度名。
TREND_DIMENSIONS = ("sum", "size", "parity", "combo", "dragon_tiger", "tail")


class PC28APIError(RuntimeError):
    """接口返回非 2xx，或响应体不是合法 JSON。"""

    def __init__(self, message: str, status: int | None = None, url: str | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.url = url


@dataclass(frozen=True)
class Draw:
    """一期开奖记录。"""

    issue: str
    opened_at: str
    opened_at_ms: int
    ball1: int
    ball2: int
    ball3: int
    sum: int
    size: str
    parity: str
    combo: str
    shape: str
    keno_numbers: tuple[int, ...] = field(default_factory=tuple)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Draw":
        return cls(
            issue=str(raw.get("issue", "")),
            opened_at=raw.get("opened_at", ""),
            opened_at_ms=int(raw.get("opened_at_ms") or 0),
            ball1=int(raw.get("ball1") or 0),
            ball2=int(raw.get("ball2") or 0),
            ball3=int(raw.get("ball3") or 0),
            sum=int(raw.get("sum") or 0),
            size=raw.get("size", ""),
            parity=raw.get("parity", ""),
            combo=raw.get("combo", ""),
            shape=raw.get("shape", ""),
            keno_numbers=tuple(raw.get("keno_numbers") or ()),
        )

    @property
    def digits(self) -> tuple[int, int, int]:
        return (self.ball1, self.ball2, self.ball3)

    @property
    def big(self) -> bool:
        return self.size == "big"

    @property
    def odd(self) -> bool:
        return self.parity == "odd"


class PC28Client:
    """pc2f.cc 开奖数据 API 客户端。

    >>> with PC28Client() as c:
    ...     print(c.latest().sum)          # doctest: +SKIP
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        user_agent: str = DEFAULT_USER_AGENT,
        retries: int = 2,
        retry_backoff: float = 0.5,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.user_agent = user_agent
        self.retries = max(0, retries)
        self.retry_backoff = retry_backoff

    # ---- 传输层 ----

    def _get(self, path: str, params: dict[str, Any] | None = None) -> bytes:
        url = self.base_url + path
        clean = {k: v for k, v in (params or {}).items() if v is not None}
        if clean:
            url += "?" + urllib.parse.urlencode(clean)

        last_exc: Exception | None = None
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(
                url,
                headers={"User-Agent": self.user_agent, "Accept": "application/json"},
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return resp.read()
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", "replace")[:200]
                last_exc = PC28APIError(f"HTTP {exc.code} for {url}: {body}", exc.code, url)
                # 4xx 是请求本身的问题，重试无意义。
                if 400 <= exc.code < 500:
                    raise last_exc from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                last_exc = PC28APIError(f"request failed for {url}: {exc}", None, url)

            if attempt < self.retries:
                time.sleep(self.retry_backoff * (2**attempt))

        assert last_exc is not None
        raise last_exc

    def _get_json(self, path: str, params: dict[str, Any] | None = None) -> Any:
        raw = self._get(path, params)
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise PC28APIError(f"invalid JSON from {path}: {raw[:120]!r}") from exc

    # ---- 接口 ----

    def index(self) -> dict[str, Any]:
        """GET /api —— 站点信息与全部端点清单。"""
        return self._get_json("/api")

    def latest(self) -> Draw:
        """GET /api/latest —— 最新一期完整记录。"""
        return Draw.from_dict(self._get_json("/api/latest"))

    def result(self) -> dict[str, Any]:
        """GET /api/result —— 极简结果，只有期号、三球与和值。"""
        return self._get_json("/api/result")

    def raw(self) -> dict[str, Any]:
        """GET /api/raw —— 最新一期的 20 个原始 Keno 号码。"""
        return self._get_json("/api/raw")

    def status(self) -> dict[str, Any]:
        """GET /api/status —— 采集器与开奖节奏状态。"""
        return self._get_json("/api/status")

    def history(self, limit: int = 50, before_issue: int | None = None) -> list[Draw]:
        """GET /api/history —— 历史记录，按时间倒序；limit 上限 500。"""
        payload = self._get_json(
            "/api/history",
            {"limit": max(1, min(500, limit)), "before_issue": before_issue},
        )
        return [Draw.from_dict(item) for item in payload.get("items") or ()]

    def iter_history(
        self,
        total: int = 500,
        page_size: int = 500,
        max_pages: int | None = None,
    ) -> Iterator[Draw]:
        """按 before_issue 翻页，逐期吐出历史记录，用于拉取超过 500 期。"""
        remaining = total
        before: int | None = None
        pages = 0
        while remaining > 0:
            if max_pages is not None and pages >= max_pages:
                return
            batch = self.history(limit=min(page_size, remaining), before_issue=before)
            if not batch:
                return
            for draw in batch:
                yield draw
            remaining -= len(batch)
            pages += 1
            try:
                before = int(batch[-1].issue)
            except (TypeError, ValueError):
                return

    def calc(self, numbers: Sequence[int] | str, issue: str | None = None) -> dict[str, Any]:
        """GET /api/calc —— 提交 20 个 Keno 号码，由服务端计算三球。"""
        if isinstance(numbers, str):
            nums = parse_numbers(numbers)
        else:
            nums = tuple(numbers)
        return self._get_json(
            "/api/calc",
            {"numbers": ",".join(str(n) for n in nums), "issue": issue},
        )

    def stats_omit(self, window: int = 100) -> dict[str, Any]:
        """GET /api/stats/omit —— 各维度当前遗漏与历史最大遗漏。"""
        return self._get_json("/api/stats/omit", {"window": window})

    def stats_today(self) -> dict[str, Any]:
        """GET /api/stats/today —— 今日已开各维度计数。"""
        return self._get_json("/api/stats/today")

    def dragon(self, window: int = 100) -> list[dict[str, Any]]:
        """GET /api/dragon —— 当前进行中的长龙。"""
        payload = self._get_json("/api/dragon", {"window": window})
        return payload.get("items") or []

    def trend(self, dim: str = "sum", window: int = 100) -> dict[str, Any]:
        """GET /api/trend/{dim} —— 某维度的窗口内分布。

        dim 取值见 TREND_DIMENSIONS。
        """
        if dim not in TREND_DIMENSIONS:
            raise PC28APIError(
                f"unknown dimension {dim!r}, expected one of {', '.join(TREND_DIMENSIONS)}"
            )
        return self._get_json(f"/api/trend/{dim}", {"window": window})

    def export_csv(self, limit: int = 5000) -> list[dict[str, str]]:
        """GET /api/export.csv —— 导出历史数据为字典列表（时间正序）。"""
        raw = self._get("/api/export.csv", {"limit": limit})
        text = raw.decode("utf-8-sig")
        return list(csv.DictReader(io.StringIO(text)))

    def export_csv_text(self, limit: int = 5000) -> str:
        """同上，但直接返回 CSV 文本，便于落盘。"""
        return self._get("/api/export.csv", {"limit": limit}).decode("utf-8-sig")

    # ---- 便捷方法 ----

    def local_calc(self, numbers: Sequence[int] | str) -> Result:
        """不请求服务端，用本地算法把 20 个号码算成三球。"""
        nums = parse_numbers(numbers) if isinstance(numbers, str) else tuple(numbers)
        return calculate(nums)

    def history_rows(self, limit: int = 50) -> list[list[str]]:
        """把历史记录转成二维表，便于直接喂给表格工具。"""
        columns = ["issue", "opened_at", "ball1", "ball2", "ball3", "sum", "size", "parity", "combo", "shape"]
        rows: list[list[str]] = [columns]
        for draw in self.history(limit=limit):
            rows.append(
                [
                    draw.issue,
                    draw.opened_at,
                    str(draw.ball1),
                    str(draw.ball2),
                    str(draw.ball3),
                    str(draw.sum),
                    draw.size,
                    draw.parity,
                    draw.combo,
                    draw.shape,
                ]
            )
        return rows

    # ---- 上下文管理 ----

    def __enter__(self) -> "PC28Client":
        return self

    def __exit__(self, *exc_info: object) -> None:
        return None


def summarize(draws: Iterable[Draw]) -> dict[str, Any]:
    """对一批记录做基础汇总，返回计数与占比。"""
    items = list(draws)
    if not items:
        return {"count": 0}

    def tally(attr: str) -> dict[str, int]:
        out: dict[str, int] = {}
        for d in items:
            key = str(getattr(d, attr))
            out[key] = out.get(key, 0) + 1
        return dict(sorted(out.items()))

    n = len(items)
    return {
        "count": n,
        "first_issue": items[0].issue,
        "last_issue": items[-1].issue,
        "size": tally("size"),
        "parity": tally("parity"),
        "combo": tally("combo"),
        "sum": tally("sum"),
        "avg_sum": round(sum(d.sum for d in items) / n, 3),
    }
