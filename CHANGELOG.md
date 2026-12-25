# 更新记录

## 1.1.1 — 2026-12-25

- CLI 输出强制 UTF-8（`errors="replace"`）：非 UTF-8 终端或把输出重定向到文件时，打印中文不再抛 `UnicodeEncodeError`（Windows cp1252 控制台下 `python -m pc28 latest` 直接崩）。
- `--json` 现在写在子命令后面也生效：`pc28 latest --json` 与 `pc28 --json latest` 等价（之前只认前者写在最前面）。

## 1.1.0 — 2026-12-25

首次发布到 PyPI：`pip install pc28-api`（<https://pypi.org/project/pc28-api/>），由 GitHub Actions 通过 Trusted Publishing 构建上传（`v*` tag 触发）。

### 发布与 CI

- `.github/workflows/publish.yml`：tag `v*` → 跑单测 → `python -m build` → `twine check` → 上传 PyPI（OIDC，无 token）。
- `.github/workflows/ci.yml`：Python 3.9–3.13 单测；固定 `ubuntu-22.04`（`ubuntu-latest` 已是 26.04，没有 3.9 的构建）。
- 修正 `pyproject.toml` 里 `API reference` 这个未加引号的 TOML 键（裸键不能含空格，`python -m build` 会直接报错）。
- README 加 PyPI / Python 版本 / CI 徽章。

### 修正（文档与接口对齐）

- 字段名按真实响应改正：`draw_time` → `opened_at` + `opened_at_ms`，`raw` → `keno_numbers`，`shape` 是中文字符串（`极` / `边` / `中` 按球序拼接，如 `中中中`），去掉不存在的 `tail` 字段。
- 澄清三球字段的两种叫法：`/api/latest`、`/api/history` 用 `ball1..3`，`/api/result`、`/api/calc` 用 `num1..3`。
- `/api/history` 的翻页参数是 `before_issue`，`page` 不生效（传 `page=2` 仍返回最新页）；`/api/calc` 的示例改为 `numbers=` 20 个逗号分隔号码。
- `/api/result`（最新一期极简结果，不是「按 issue 查一期的接口」）、`/api/raw`（只有 issue/time/号码）、`/api/status`（无 total count）的描述按实际响应改正。
- 数字更新：数据量 47,000 → 144,000+ 期，开奖间隔 5 分钟 → 210 秒（3.5 分钟）；验证输出 500 期 / 500 核验 / 0 跳过 / 4,000 项比对 0 不一致。
- `docs/dataset.html` 示例 `iter_history(limit=...)` → `iter_history(total=...)`（原写法会 TypeError）。

### 新增

- `docs/llms.txt`（LLM 索引）与 `docs/llms-full.txt`（全部文档压成一份纯文本），由 `tools/build_llms.py` 生成。
- 文档站 5 页补 JSON-LD 结构化数据（`SoftwareSourceCode` / `TechArticle` / `Dataset`）。
- `data/sample.json`、`data/sample.csv`：20 期真实开奖记录（含 20 个原始 Keno 号码），不用联网就能看记录形状。
- README 顶部事实表 + 「常见问题」问答段（中英问句，可被搜索/AI 摘录）。
- `.github/workflows/ci.yml`：Python 3.9–3.13 跑 `python -m unittest discover -s tests`。

## 1.0.0 — 2026-11-28

- 首发：`pc28` Python 客户端（12 个端点全覆盖、`Draw` / `Result` dataclass、`iter_history` 翻页、CLI）、本地算法 `pc28/engine.py`、`examples/`、`tests/`、`openapi.yaml` 与 docs 站。
