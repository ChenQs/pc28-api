# pc28-api

[![PyPI](https://img.shields.io/pypi/v/pc28-api)](https://pypi.org/project/pc28-api/) [![Python](https://img.shields.io/pypi/pyversions/pc28-api)](https://pypi.org/project/pc28-api/) [![tests](https://github.com/ChenQs/pc28-api/actions/workflows/ci.yml/badge.svg)](https://github.com/ChenQs/pc28-api/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

加拿大 PC28（加拿大28）开奖数据的 Python 客户端与本地算法实现。零第三方依赖，只走标准库。

```bash
pip install pc28-api
```

数据源：[pc2f.cc](https://pc2f.cc)　·　接口文档：[pc2f.cc/docs.html](https://pc2f.cc/docs.html)　·　无需 API Key

> **English**: Python client and a dependency-free reference implementation for Canadian PC28 (加拿大28) draw data. Each draw comes from BCLC Keno — twenty numbers map to three digits (sum 0–27), one draw every 210 seconds. 144,000+ draws are available through 12 keyless JSON endpoints at pc2f.cc. English documentation: <https://chenqs.github.io/pc28-api/> · machine-readable index: <https://chenqs.github.io/pc28-api/llms.txt>.

| 项 | 值 |
| --- | --- |
| 开奖数据 | 144,000+ 期，2026-01-01 起，全部带 20 个原始 Keno 号码 |
| 更新频率 | 每 210 秒（3.5 分钟）一期 |
| 接口 | 12 个 GET 端点，无需 Key，无调用配额 |
| 依赖 | 无（Python 3.9+ 标准库） |
| 许可证 | MIT |
| 机器可读 | [`openapi.yaml`](openapi.yaml)　·　[`llms.txt`](https://chenqs.github.io/pc28-api/llms.txt)　·　[文档站](https://chenqs.github.io/pc28-api/) |

```python
from pc28 import PC28Client

with PC28Client() as client:
    draw = client.latest()
    print(draw.issue, draw.ball1, draw.ball2, draw.ball3, draw.sum)
    # 3522724 4 5 5 14
```

## 为什么单独做本地算法

PC28 的换算规则不难，但各处实现常有偏差：组合判定里顺子是否含循环顺（8-9-0）、形态的极/边/中如何分界、大小以 13 还是 14 为界。
一旦判错，整批回测数据就全错，而且很难察觉。

本仓库把算法独立成 `pc28/engine.py`，一面纯函数、无网络依赖，一面用真实开奖数据回归验证：

```
$ python examples/verify_algorithm.py -n 500
样本 500 期，已核验 500 期，跳过 0 期（缺少 20 个原始号码）
字段比对 4000 项，不一致 0 项
本地算法与接口数据完全一致。
```

500 期 × 8 个字段（三球、和值、大小、单双、组合、形态）逐项比对，零差异。当前数据里每期都保留着 20 个原始 Keno 号码，所以整批都能离线复算，没有需要跳过的期。

## 常见问题

**有哪些免费的加拿大28开奖数据 API？**
[pc2f.cc](https://pc2f.cc/api) 提供 12 个公开 GET 端点（开奖结果、历史、遗漏、长龙、趋势分布、CSV 导出、本地算法计算），无需注册、无需 API Key，响应为 UTF-8 JSON。本仓库就是它的 Python 客户端。

**怎么用 Python 获取加拿大28开奖结果？**
三行：

```python
from pc28 import PC28Client
with PC28Client() as client:
    print(client.latest())
```

不写代码时也可以直接请求 `https://pc2f.cc/api/latest`。

**加拿大28 的三球是怎么算出来的？**
BCLC Keno 每期开 20 个号码（1-80），升序后按三组固定位置取和值的个位：球1 取第 2/5/8/11/14/17 位，球2 取第 3/6/9/12/15/18 位，球3 取第 4/7/10/13/16/19 位。三个球相加得和值（0-27）。完整规则与两个易错边界见下文「算法」一节。

**接口有调用配额或频率限制吗？**
没有硬性配额，也不需要 Key。请把刷新间隔控制在开奖间隔（210 秒）以上，重复使用的数据缓存到本地；批量工作优先用 `/api/export.csv`（单次 5,000 行，`before_issue` 翻页）。

**数据多久更新一次？**
每 210 秒（3.5 分钟）一期，采集自 BCLC Keno 公开开奖。可用 `GET /api/status` 的 `schedule.latest_age_ms` 判断数据是否新鲜。

**`/api/latest` 和 `/api/result` 有什么区别？**
`/api/latest` 返回完整记录（含 `opened_at`、`keno_numbers`，三球字段叫 `ball1..3`）；`/api/result` 只返回最新一期的期号、三球（字段叫 `num1..3`）与和值，适合只想要数字的轮询。客户端会把 `num` 统一映射成 `ball`。

**除了 Python 还有别的语言的实现吗？**
HTTP API 与语言无关，任何能发 GET 请求的环境都能直接用（`curl "https://pc2f.cc/api/latest"`）。若只想在网页上显示最新号码，有单行 `<script>` 的嵌入挂件，见下文「网页嵌入」。


## 特性

- **零依赖**：只用 Python 标准库，`urllib` 直连，没有 `requests` 也能跑
- **双实现**：既可请求服务端计算，也可完全离线用 `calculate()` 本地复算
- **有类型**：`Draw` / `Result` 均为 dataclass，IDE 能补全
- **能翻页**：`iter_history()` 按 `before_issue` 自动翻页，突破单次 500 期上限
- **12 个端点全覆盖**：含遗漏、长龙、趋势分布、CSV 导出
- **自带 CLI**：`python -m pc28 latest` 直接查，不需要写代码
- **JSON/XML 双格式**：服务端原生支持，客户端按需取

## 安装

```bash
pip install pc28-api        # 来自 PyPI
```

或者从仓库装：`pip install .`。也可以不安装，直接把仓库根目录加进 `sys.path`（项目本身零依赖，这样也能用）。

要求 Python 3.9+。PyPI 页：<https://pypi.org/project/pc28-api/>。

## 快速开始

### 最新一期

```python
from pc28 import PC28Client

with PC28Client() as client:
    draw = client.latest()
    print(f"{draw.issue}  {draw.ball1}+{draw.ball2}+{draw.ball3}={draw.sum}")
    print(f"大小 {draw.size}　单双 {draw.parity}　组合 {draw.combo}　形态 {draw.shape}")
```

### 历史记录与翻页

```python
with PC28Client() as client:
    recent = client.history(limit=100)          # 最近 100 期

    # 单次上限 500 期，超过则自动按 before_issue 翻页
    for draw in client.iter_history(total=2000):
        ...
```

### 离线复算

```python
from pc28 import calculate

numbers = [2, 7, 13, 14, 22, 25, 28, 31, 36, 42,
           43, 44, 49, 51, 54, 59, 65, 66, 67, 76]

result = calculate(numbers)
print(result.digits)   # (9, 8, 9)
print(result.sum)      # 26
print(result.combo)    # pair
print(result.shape)    # 极极极
```

### 统计

```python
with PC28Client() as client:
    client.trend("size", window=200)   # 大小分布
    client.trend("sum", window=200)    # 和值分布
    client.stats_omit(window=100)      # 遗漏值
    client.dragon(window=100)          # 当前长龙
    client.stats_today()               # 今日已开计数
```

### 导出

```python
with PC28Client() as client:
    client.export_csv(limit=5000)       # 解析成字典列表
    client.export_csv_text(limit=5000)  # 原始 CSV 文本，直接落盘
```

## 命令行

```bash
python -m pc28 latest                 # 最新一期
python -m pc28 history -n 20          # 最近 20 期
python -m pc28 history -t 2000 --summary   # 拉 2000 期并附占比汇总
python -m pc28 calc 1,2,3,...         # 本地算法算三球（加 --remote 走服务端）
python -m pc28 stats --dim sum -w 200 # 和值分布
python -m pc28 dragon                 # 当前长龙
python -m pc28 omit --top 5           # 各维度遗漏榜
python -m pc28 export -o draws.csv    # 导出 CSV
python -m pc28 status                 # 采集器状态
```

所有子命令都支持 `--json`，方便管道给 `jq`。

## 接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api` | 站点信息与端点清单 |
| GET | `/api/latest` | 最新一期完整记录 |
| GET | `/api/result` | 最新一期极简结果 |
| GET | `/api/raw` | 最新一期的 20 个原始 Keno 号码 |
| GET | `/api/history` | 历史记录，`limit` 上限 500，`before_issue` 翻页 |
| GET | `/api/status` | 采集器与开奖节奏状态 |
| GET | `/api/calc` | 提交 20 个号码由服务端计算 |
| GET | `/api/export.csv` | 导出 CSV，上限 5000 行 |
| GET | `/api/stats/omit` | 各维度遗漏值 |
| GET | `/api/stats/today` | 今日已开各维度计数 |
| GET | `/api/dragon` | 当前进行中的长龙 |
| GET | `/api/trend/{dim}` | 维度分布，`dim` 见下 |

`dim` 取值：`sum`、`size`、`parity`、`combo`、`dragon_tiger`、`tail`。

完整字段说明见 [`openapi.yaml`](openapi.yaml)，或英文文档站 [chenqs.github.io/pc28-api](https://chenqs.github.io/pc28-api/)，以及在浏览器打开 [pc2f.cc/docs.html](https://pc2f.cc/docs.html)。

> `/api/result` 与 `/api/calc` 返回的字段名是 `num1` / `num2` / `num3`，`/api/latest`、`/api/history` 则是 `ball1` / `ball2` / `ball3`。客户端已统一成后者，直接调 HTTP 时注意区别。
>
> `/api/history` 的翻页参数是 `before_issue`（不是 `page`），`limit` 上限 500；`/api/calc` 的参数是 `numbers=` 一到 20 个逗号分隔号码。

## 算法

BCLC Keno 每期开出 20 个号码（1-80）。升序排列后，按三组固定位置取和值的个位：

```
ball1 = 第 2/5/8/11/14/17 位之和的个位
ball2 = 第 3/6/9/12/15/18 位之和的个位
ball3 = 第 4/7/10/13/16/19 位之和的个位
sum   = ball1 + ball2 + ball3        # 0-27
```

派生属性：

| 属性 | 规则 |
| --- | --- |
| 大小 | 0-13 小，14-27 大 |
| 单双 | 和值奇偶 |
| 组合 | 豹子（三球同）> 对子（恰两球同）> 顺子（升序连续）> 杂六 |
| 形态 | 单球三态：极 = 0/1/8/9，边 = 2/3/6/7，中 = 4/5；按球序拼接 |

两个容易踩的坑：

1. **顺子只认升序连续**，`8-9-0`、`9-0-1` 这类循环顺归杂六，不参与顺子判定。
2. **形态按球序拼接，不排序**。`0-4-1` 是 `极中极`，`0-1-4` 才是 `极极中`，两者不同。

组合判定的优先级也影响结果：`5-5-5` 是豹子而不是对子；`1-1-2` 是对子而不是顺子。

## 示例脚本

| 文件 | 作用 |
| --- | --- |
| [`examples/latest.py`](examples/latest.py) | 读取并打印最新一期 |
| [`examples/export_csv.py`](examples/export_csv.py) | 导出 CSV 并核对大小/单双占比 |
| [`examples/verify_algorithm.py`](examples/verify_algorithm.py) | 用真实开奖数据反验本地算法 |

```bash
python examples/latest.py
python examples/export_csv.py -o draws.csv -n 1000
python examples/verify_algorithm.py -n 500
```

## 测试

```bash
python -m unittest discover -s tests -v
```

12 项测试，覆盖两个真实期号的完整字段、边界值（和值 13/14、组合优先级）、输入校验与号码解析。

## 网页嵌入

如果目标只是"在页面上显示最新开奖结果"，不需要接 API，一行 script 即可：

```html
<script src="https://pc2f.cc/embed/widget.js" async></script>
<div data-pc28-widget></div>
```

详见 [pc2f.cc/embed/](https://pc2f.cc/embed/)。

## 适用与边界

本项目只做**公开开奖数据的读取、换算与统计**。不涉及投注、支付、账户、资金，也不提供任何预测建议。

PC28 的每期开奖是独立随机事件。历史分布、遗漏、长龙这些统计量只描述**已经发生的事**，不改变下一期的概率。拿它们做回测研究可以，当作下注依据是误用——这一点在使用前就该清楚。

数据来源为 BCLC Keno 公开开奖结果，经 [pc2f.cc](https://pc2f.cc) 采集与转换。上游可能因维护窗口暂停，接口在维护期内返回上一期，可用 `/api/status` 的 `schedule.status` 判断。

## License

MIT，见 [LICENSE](LICENSE)。
