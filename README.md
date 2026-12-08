<a id="market-fragility-dashboard"></a>

# 市场脆弱性看板（Market Fragility Dashboard）

[简体中文](README.md) · [English](README.en.md) | [方法论与数据字典](METHODOLOGY.md)

基于公开数据的**市场脆弱性**看板，关注市场承压时可能被放大的风险，**不预测市场涨跌方向**。页面按四层风险结构组织，从上到下阅读：

1. **背景**——每周流动性压力指数（LPI）及其条件尾部风险表。LPI 描述市场缓冲还能承受多大冲击，不作为主信号。
2. **条件**——融资与资金运行机制（SOFR、回购、准备金、财政部一般账户 TGA、常备工具）、美联储资产负债表与准备金管理购买、信用利差，以及利率与期限溢价。
3. **交易拥挤度**——标普 500 集中度、AI 板块的领涨表现、CFTC 持仓和基差交易代理指标。
4. **放大因素与触发条件**——市场交易表现与交易商 gamma。去杠杆条件（VIX 曲线、加密资产资金费率、CTA 空头回补、相关性）单列于“修复信号”部分，因为它们描述抛售何时接近结束，而非市场本身有多脆弱。

总览位于各层之前，展示五阶段脆弱性传导链、每日融资压力指数（FSI）、阶段变化日志、近期变化面板和核心结论。页头的数据健康状态标签链接到全部数据源的表格，列明最后观测日期和状态。

**上游在线看板：** <https://vincizh.github.io/market-fragility-dashboard/>

**本 fork 中文预览（固定 PR 快照）：** <https://preview.market-fragility-dashboard.zeropress.site/>

浏览器从预览站点加载页面、数据快照和图表库。查看看板无需连接行情 API；数据源的更新状态可在页头查看。

看板按确定性规则计算。上游托管版本通过 GitHub Actions 大约每半小时刷新一次，并自动重试；本 fork 中文预览为固定 PR 快照，不随上游定时刷新。上游数据源缺失只影响相应模块；过期或日期未对齐的数据以灰色显示，绝不作为当前值展示。

<a id="current-modules"></a>
## 当前模块

| 层级 | 模块 | 公式 / 展示方式 | 数据源与频率 |
|---|---|---|---|
| – | 脆弱性传导链 | 五阶段（背景、回购承压、准备金稀缺、传导、放大）；两个指标触发或一个硬触发条件成立，即确认该阶段 | 输入来自下列模块；参见[方法论](METHODOLOGY.md#fragility-chain-v4) |
| – | 融资压力指数（FSI） | SOFR − IORB（5 次观测中位数）、EFFR − IORB、SOFR 第 99 百分位 − SOFR（5 次观测中位数）各自仅用当时及此前数据计算的 5 年百分位，再取每日均值；2021-07-29 前使用 IOER | [FRED SOFR、SOFR99、EFFR、IORB、IOER](https://fred.stlouisfed.org/series/SOFR) · 每日 |
| L1 | 流动性压力指数（背景） | 短期利率、13 周附息国债供给、净流动性和 VIX 仅用当时及此前数据计算的周度百分位 | FRED、FiscalData、TreasuryDirect、Cboe/Yahoo 市场历史数据；周度 / 日度输入 |
| 1 | LPI 条件尾部风险表 | 按 LPI 区间统计标普 500 的未来表现；默认折叠 | Yahoo ^GSPC 周度数据 |
| 2 | 准备金 / GDP | `WRESBAL / (GDP × 1,000)` 及其滚动 156 周百分位；“预警 / 升高”均需连续两次周度观测确认 | [FRED WRESBAL](https://fred.stlouisfed.org/graph/fredgraph.csv?id=WRESBAL)、[FRED GDP](https://fred.stlouisfed.org/graph/fredgraph.csv?id=GDP) |
| 2 | 纽约联储回购接受额 | 每日接受金额与过去 7 个日历日合计；依据持续性 / 自身历史百分位，而非固定美元阈值 | [纽约联储市场 API](https://markets.newyorkfed.org/api/rp/repo/all/results/last/40.json) |
| 2 | 美元融资压力（SOFR − IORB · 准备金 · TGA） | 三项采用自定义阈值的策略指标，组合为 0/3–3/3 的共振状态 | [纽约联储 SOFR](https://markets.newyorkfed.org/api/rates/secured/sofr/last/15.json)、[美联储 PRATES IORB](https://www.federalreserve.gov/datadownload/Choose.aspx?rel=PRATES)、[美联储 H.4.1](https://www.federalreserve.gov/releases/h41/current/h41.htm)、[财政部 DTS](https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/operating-cash-balance) |
| 2 | 补充融资指标与后备工具 | SOFR 分布、TGCR、SOFR 成交量；常备回购、互换额度、FIMA 回购和贴现窗口使用量，与各自历史比较 | FRED 序列清单见[方法论的数据字典](METHODOLOGY.md) |
| 2 | 美联储资产负债表与 RMP | 所持短期国库券和短期限附息国债、准备金管理购买速度、外国官方逆回购池 | FRED H.4.1 序列；项目背景见[纽约联储 RMP 声明](https://www.newyorkfed.org/markets/opolicy/operating_policy_251210a)和[美联储新闻稿](https://www.federalreserve.gov/newsevents/pressreleases/monetary20251210a1.htm) |
| 2 | 信用 | ICE BofA 各评级档期权调整利差（OAS）、CCC 减 BB、NFCI、ANFCI、圣路易斯金融压力指数、新兴市场公司债 OAS | FRED |
| 2 | 利率与期限溢价 | 2 年、10 年、30 年收益率，10 年实际收益率，盈亏平衡通胀率，10 年期限溢价，10 年减 2 年利差 | FRED |
| 3 | CFTC 持仓与基差代理指标 | 杠杆基金 / 管理资金净持仓、百分位，以及 2 年 / 5 年 / 10 年基差交易代理指标 | [CFTC 公开报告 API](https://publicreporting.cftc.gov/) · 每周 |
| 3 | 标普 500 集中度 | SPY 官方持仓文件中权重最高的 10 只和 5 只证券的权重之和；历史从本地每日快照开始积累 | [SSGA SPY 持仓](https://www.ssga.com/us/en/intermediary/library-content/products/fund-data/etfs/us/holdings-daily-us-en-spy.xlsx) |
| 3 | AI 市场宽度与相对强弱 | 固定 19 只证券篮子中位于 50 日 / 200 日均线上方的比例；SMH/SPY 和 SOXX/SPY 比值趋势 | Yahoo Finance 复权日收盘价 |
| 4 | VIX 期限结构 | Cboe 官方 VIX 和 VIX3M 收盘值（VIX9D 可选）；采用 VIX 与 VIX3M 均有数据的最近共同日期，备用源为 FRED VIXCLS/VXVCLS | [Cboe VIX3M 历史](https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX3M_History.csv) |
| 4 | 交易商 gamma | 从 SPY/QQQ 期权链按 Black–Scholes 模型自行汇总 gamma；可用合约少于 200 份或到期日少于 3 个时拒绝该次读数，展示上次通过校验的快照并标注缓存 | Yahoo 期权链 |
| 4 | 加密资产资金费率、CTA 与相关性 | 加密资产资金费率（校验单位）、NDX COT 空头回补代理指标、跨板块相关性 | CoinGecko/OKX、CFTC、Yahoo Finance |
| – | 流动性日历 | 滚动 120 天：已公告国债附息券结算、FOMC 决议日、纳税日、月末和季末、估算的再融资日期；按周统计事件数量，不使用严重程度百分位 | [FiscalData 即将举行的拍卖](https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/upcoming_auctions)、[美联储 FOMC 日历](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) |

FRED 指标（补充融资指标、后备工具、美联储资产负债表、信用、利率）不进入 LPI 或去杠杆条件计数。其中部分指标作为脆弱性传导链和 FSI 的输入，相关规则单独说明。

<a id="code-layout"></a>
### 代码结构

| 文件 | 职责 |
|---|---|
| `generate_dashboard.py` | 主流程：获取非 FRED 数据，计算 LPI、COT、信号，并组装页面 |
| `fast_metrics.py` | 数据时效规则、FRED 获取与归档回退、VIX 日期对齐、资金费率单位校验、周度发行网格 |
| `fred_catalog.py` | FRED 序列的声明式目录，含单位、频率和最长有效期 |
| `fred_monitor.py` | 并发获取目录数据，计算利差、百分位、z 分数和描述性状态 |
| `fred_modules.py` / `fred_render.py` | 融资、美联储资产负债表、信用与利率的章节构建和渲染，以及近期变化辅助函数 |
| `layout_render.py` | 导航、评分卡、折叠章节、COT 热度条、标签页和数据健康表 |
| `dash_state.py` | 近期变化面板使用的内嵌 45 天快照 |
| `stress_calendar.py` | 滚动 120 天流动性日历 |
| `index_gex.py` | 自建 GEX 的纯计算函数（不访问网络） |
| `health.py` | 数据源注册表，写入 `data/health.json` 和 Actions 步骤摘要 |

<a id="critical-data-quality-rules"></a>
## 关键数据质量规则

<a id="vix-term-structure"></a>
### VIX 期限结构

看板**不使用 Yahoo `^VIX3M`**。VIX 和 VIX3M 采用 Cboe 官方每日历史 CSV，VIX9D 是可选的第三个点；Cboe 不可用时，回退到 FRED VIXCLS 和 VXVCLS。曲线采用 VIX 和 VIX3M 均有数据的最近共同日期；VIX9D 仅在日期相同时显示。现货 VIX 历史与期限结构曲线独立。超过时效上限的曲线标记为过期。

<a id="reserves-are-relative-not-fixed-dollar-thresholds"></a>
### 准备金按相对水平衡量，不采用固定美元阈值

**标准化结构性指标**保持不变：准备金 / GDP 及其仅使用当时及此前数据计算的 3 年（156 周）百分位；连续两次周度观测低于第 20 百分位为预警，连续两次低于第 10 百分位为升高。`$2.90T` / `$2.80T` 的美元水平仅出现在美元融资压力部分，并标注为使用者自行设定的策略阈值，而非经验定律；它们不进入准备金 / GDP 百分位逻辑。

<a id="dollar-funding-pressure-one-section-three-legs"></a>
### 美元融资压力：一个章节，三项指标

`SOFR − IORB`、**银行准备金余额**和**财政部一般账户**整合为第一层中的一个章节（`#funding-pressure`），以三幅对齐的小图展示，共用一条 x 轴和一组 3M/6M/1Y/3Y 区间控件。不再单设 SOFR-IORB 面板，也不使用双轴或三轴叠加。

下列绝对触发水平是明确的**使用者自行设定的策略阈值**，不是普适的经验定律，页面也作出此说明。三项共振状态是*脆弱性的确认*，绝非确定性的市场顶部预测。

| 分项 | 卡片 | 触发（计入共振） | 升高 |
|---|---|---|---|
| A. 融资价格 | `SOFR − IORB`，单位 bp | 剔除日历影响后的 5 次观测中位数 ≥ `+3bp`，**且**最近 3 次非日历观测均 ≥ `+3bp` | 筛选后中位数 ≥ `+5bp` |
| B. 流动性缓冲 | 准备金余额，单位 `$T` | 水平 ≤ `$2.90T`，**且**4 周变化 ≤ `−$50B` | 水平 ≤ `$2.85T`，或 4 周变化 ≤ `−$100B` |
| C. 财政抽水 | TGA，单位 `$T` | 水平 ≥ `$0.90T`，**且**4 周变化 ≥ `+$50B` | 水平 ≥ `$1.00T`，或 4 周变化 ≥ `+$100B` |

两个条件仅满足其一时，显示为**接近触发**，*不*计数。共振：`0/3` 无共振 · `1/3` 关注（仅指出已触发分项）· `2/3` 黄色预警，融资压力累积 · `3/3` 结构性顶部风险信号。过期、不可用或缺少完整 4 周数据的分项绝不计为触发，标题区相应显示数据不完整状态。

页面将因果关系表述为三个节点：TGA 补库会一比一抽走银行准备金，而准备金缓冲变薄，会使有担保隔夜融资利率高于 IORB。

<a id="sofr--iorb-is-calendar-filtered"></a>
### SOFR − IORB 剔除日历因素

月末、季末、美国主要企业预缴税日期（4 / 6 / 9 / 12 月 15 日，调整至营业日），以及根据[国债拍卖发行日期](https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query)识别的大额国债结算日，均标为日历噪声。“大额”指官方拍卖发行日的发行金额至少为 `$30B`。这些观测以空心标记显示，但不能触发结构性警报或策略分项。

* **策略阈值（视觉主线）：** `+3bp`，并遵循上述连续 3 次观测的持续性规则。
* **分析参考区间（保留，弱化显示）：** 连续三次非日历观测 ≥ `+2bp` 时为结构性关注，≥ `+5bp` 时为升高。这些是看板自设的持续性区间，有意采用与使用者设定的 `+3bp` 参考线不同、约束更严格的规则。
* 重点展示剔除日历观测后的五次观测中位数。

SOFR − IORB 为正，表示有担保隔夜融资利率高于美联储管理的准备金利率。这是压力确认信号，尤其应结合回购使用量和 SOFR 尾部利差扩大来理解；它不能独立预测市场顶部。

<a id="sofr--iorb-measures-repo-effr--iorb-measures-reserves"></a>
### SOFR − IORB 衡量回购压力；EFFR − IORB 衡量准备金压力

SOFR 是有担保利率，对应以美国国债作抵押的隔夜现金借贷。当交易商需要现金持有国债，或 TGA 从货币市场基金抽走现金时，它会升至 IORB 之上。EFFR 是银行相互借入准备金所支付的无担保利率；准备金稀缺时，它会向 IORB 靠拢。主图同时绘制这两项；融资部分另设“融资压力在哪里？”面板，展示 SOFR、BGCR、TGCR、OBFR、EFFR 各自减去 IORB 的利差及成交量，并将压力位置分为广泛、有担保、无担保或平稳。BGCR 来自纽约联储市场 API，因为 FRED 不提供该序列。由于 EFFR − IORB 在 2025 年发生水平跃迁，它使用以 IORB 为锚的规则，而非百分位。详见 METHODOLOGY.md。

美联储资产负债表部分先展示净流动性（美联储资产 − TGA − ON RRP，使用 H.4.1 周三数据），再展示周度贡献图。结果取决于观察窗口和结束日期，因此不同于以 DTS 日度数据加总得到的数值。

<a id="reserves-and-tga-are-fetched-from-official-releases-spliced-never-interpolated"></a>
### 准备金和 TGA 来自官方发布，按时间拼接，绝不插值

两个序列优先读取[美联储 H.4.1 发布](https://www.federalreserve.gov/releases/h41/current/h41.htm)（表 1 中的 *Reserve balances with Federal Reserve Banks* 和 *U.S. Treasury, General Account*，即截至周三一周内日值的周平均，与 FRED `WRESBAL` / `WTREGEN` 的定义相同），其次读取 FRED，最后使用本地版本化缓存；重叠日期优先采用实时 / 首选数据源，不做插值或向前填充。`data/fred-cache/H41_WEEKLY.csv` 累积保存每次解析的发布数据，因此 CI 的 fredgraph 服务中断不会使分项变空。Daily Treasury Statement 的运营现金接口，仅作为 TGA 的官方日度尾段备用源。每个数据源独立置于 try/except 中，一个请求失败不会使另外两个分项变空。

准备金 / GDP 及其滚动 156 周百分位仍是**单独的**标准化结构性指标；这些策略阈值中的美元水平不替代它。

<a id="lpi-spliced-official-sources-one-common-as-of-week-freshness-gate"></a>
### LPI：拼接官方数据、统一基准周、设置时效门槛

GitHub Actions 访问 FRED 可能超时，过去曾导致所有 LPI 因子冻结在最后一个缓存周。如今每个 LPI 输入都会在 FRED 最后一次观测之后拼接第二个官方数据源：SOFR 来自[纽约联储参考利率 API](https://markets.newyorkfed.org/)；WALCL（周三总资产）和 WTREGEN（TGA 周平均值）来自[美联储 H.4.1 发布归档](https://www.federalreserve.gov/releases/h41/)；隔夜逆回购接受量来自[纽约联储逆回购结果 API](https://markets.newyorkfed.org/api/rp/reverserepo/all/results/last/500.json)。2018 年前的短期利率历史使用 DFF，现已提交至 `data/fred-cache/DFF.csv`，确保 CI 与本地运行使用相同历史。

* 净流动性输入仅允许跨越一个内部缺口（节假日移位）沿用前值，绝不延伸至该序列最后一次发布之后。
* 久期供给为 13 周名义及通胀保值附息国债拍卖金额合计（期限至少 1.5 年的 Notes 和 Bonds，包含续发行，不含浮息国债），单位 `$B`。FiscalData 为主源；TreasuryDirect 已拍卖证券 API 补充 FiscalData 尚未发布的拍卖。周度网格截止于数据源覆盖的最后日期，绝不把发布延迟读成零发行。日期晚于今天的拍卖不纳入。
* 主指标、因子卡片、迷你趋势图和分解图均读取同一周：所有可用因子都有观测值的最近一周。仪表显示共同基准日期，以及每个因子自身的最后观测日期与数据源。
* 共同基准周距今超过 12 天时，LPI 以灰色显示最后已知值，不输出市场状态的行动措辞或仓位立场。
* LPI 区间：低于 40 为低，40–60 为中性，60–80 为升高，80+ 为极端。市场状态层级仍以 60 划分高 / 低。

<a id="de-lever-conditions-are-counted-over-evaluable-signals-only"></a>
### 去杠杆条件仅以可评估信号为分母

放大因素计数为 `confirmed / evaluable`（已确认 / 可评估）。数据源失败的信号（VIX 曲线过期或日期不匹配、加密资产资金费率缺失、COT 不可用）标为不可用，并从分母移除，不算作条件未满足。BTC 和 ETH 资金费率各计一票。交易商 gamma 只提供背景，不计入总数。

<a id="freshness-and-fallback"></a>
### 数据时效与回退

每张 Phase A/B 卡片同时展示**观测日期**、**流水线获取时间**和预期更新频率。按营业日更新的日度数据超过四个日历日、准备金周度数据超过十个日历日即过期；过期数据以灰色显示。FRED 请求先重试，再以官方 FRED CSV 响应的版本化归档平稳回退；归档只增不减（合并新增观测，绝不截短历史），缓存行在数据健康表中标为缓存。请求 FRED 时不设置自定义 User-Agent，因为 fredgraph 对自定义或浏览器代理标识可能停滞。过期数据绝不向前填充。时效取决于展示的观测日期，而非页面刷新时间。

<a id="sp-500-concentration-history"></a>
### 标普 500 集中度历史

SSGA 发布当前 SPY 持仓文件，不提供指数历史。流水线每天向 `data/spy-concentration-history.json` 追加一次实际观测的前 5 / 前 10 权重结果。累计不足 60 个快照时，明确报告**历史不足**，不编造百分位警报。

<a id="ai-basket-and-survivorship-caveat"></a>
### AI 篮子与幸存者偏差

固定篮子为：`NVDA, MU, MSFT, GOOGL, AMZN, META, AVGO, ORCL, VRT, ETN, PWR, CEG, TSM, ANET, DELL, SMCI, KLAC, AMAT, LRCX`。这是有明确说明的主观供应链篮子，不是指数或投资推荐，存在幸存者偏差和选择偏差。`SMH` 仅与 `SOXX` 一同作为 ETF 基准，用于相对强弱比值。

<a id="dix-boundary"></a>
### DIX 的使用边界

本仓库**不将 DIX 作为自动信号或评分项**。FINRA ATS 或 Reg SHO 数据绝不能被悄然等同于 DIX，因为二者都不提供 DIX 所定义的具有方向性的暗池买入指标。未来若展示 DIX，必须明确标为手动、专有 / 未验证，并排除在自动评分之外。

<a id="running-locally"></a>
## 本地运行

```bash
pip install yfinance requests pandas numpy openpyxl
python -m unittest test_fast_metrics test_fred_monitor test_dash_state test_stress_calendar test_index_gex
python generate_dashboard.py          # 生成 index.html / writes index.html
npm install --no-save playwright@1.55.0 && npx playwright install chromium
node test_dashboard_browser.mjs index.html
node test_dashboard_degraded.mjs index.html
# FRED 中断场景（仅从归档 CSV 构建页面）/ FRED outage scenario (page built only from the archived CSVs)
MFD_FORCE_FRED_CACHE=1 MFD_OUTPUT=index-degraded.html python generate_dashboard.py
node test_dashboard_fred_cache.mjs index-degraded.html
```

上游 GitHub Actions 每小时安排三次运行（第 7、27、47 分钟），因为 GitHub 在负载较高时会丢弃许多定时任务；2026 年 10 月下旬，每天原本 24 次的按小时运行中，实际仅触发约 6 次。`refresh_guard.py` 会跳过距离上次页面生成不足 25 分钟的定时任务，因此实际约每半小时刷新一次。每次运行执行单元测试、FRED 缓存场景、主页面生成和浏览器检查，随后提交 `index.html`、每日 SPY 集中度快照、FRED 归档、`data/health.json` 和 `data/chain-state.json`。`index-degraded.html` 永不提交。不要提交本地生成的 `index.html`：它包含托管页面长期积累的内嵌 GEX 与看板状态历史。

重试分为两层。每个 HTTP 请求最多尝试四次，间隔 2、4、8 秒（除 408 和 429 外，不重试客户端错误）。运行结束后，`refresh_guard.py retry` 列出本次运行前仍为最新、如今却失败或改用缓存的数据源；若列表非空，或任务本身失败，工作流会在 5、15、30 分钟后再次派发自身，最多三次。重试运行只追踪指定数据源；已经中断数天的源不会每小时重新启动一轮重试。发布方更新滞后的源（状态为 stale，例如尚未发布的周度序列）不重试，因为重新请求也无法使数据更新。

<a id="methodology"></a>
## 方法论

定义、状态逻辑、数据源、频率、局限性和刻意排除的内容，见[方法论与数据字典](METHODOLOGY.md)。[完整英文文档](README.en.md)与[英文方法论](METHODOLOGY.en.md)保留对应说明。

<a id="disclaimer"></a>
## 免责声明

本看板是研究基础设施，不构成投资建议。它衡量脆弱性和确认条件，不预测市场方向，也不提供交易推荐。
