<a id="methodology--data-dictionary"></a>

# 方法论与数据字典

[简体中文](METHODOLOGY.md) · [English](METHODOLOGY.en.md) | [返回项目说明](README.md)

<a id="design-principle"></a>
## 设计原则

看板衡量**脆弱性**：融资压力、交易拥挤或市场结构可能放大价格波动的程度。它不预测方向，也不把慢变量 / 低频输入合并进快变量汇总评分。

全部 Phase A/B 指标明确展示观测日期、获取时间、更新频率和过期状态。下列数据源直接链接到公开接口。

<a id="page-structure"></a>
## 页面结构

四层依次为脆弱性（LPI）、条件（融资、美联储资产负债表、信用、利率）、交易拥挤度、放大因素与触发条件。每个指标状态采用相同的五个标签：正常（normal）、关注（watch）、升高（elevated）、压力（stress）和背景（context，仅绘图，不赋予状态）。状态依据序列自身滚动历史的百分位判断。若展示固定水平，则标注为使用者设定的参考线，不直接决定状态。总览以以下脆弱性传导链替代旧的六格评分卡。章节徽标按信号广度限制等级：一个指标达到关注或以上时，徽标最高为关注；两个时最高为升高；三个及以上时，才可采用其中最差状态。

<a id="l1--funding--liquidity"></a>
## L1 · 融资与流动性

| 指标 | 定义 | 状态逻辑 | 官方数据源 | 频率 / 局限性 |
|---|---|---|---|---|
| 准备金 / GDP | `WRESBAL / (GDP × 1,000) × 100` | 滚动 156 周百分位。连续两次周度观测低于第 20 百分位为预警；连续两次低于第 10 百分位为升高。 | [WRESBAL](https://fred.stlouisfed.org/graph/fredgraph.csv?id=WRESBAL)、[GDP](https://fred.stlouisfed.org/graph/fredgraph.csv?id=GDP) | WRESBAL 每周；GDP 每季并沿用至下次发布。准备金原始余额仅作背景展示。 |
| 纽约联储回购接受额 | 按操作日加总 `totalAmtAccepted`；展示每日与 7 日合计 | 依据非零使用量的持续性或操作量自身滚动分布的高百分位判定关注，不使用任意设定的固定美元水平。 | [纽约联储回购结果](https://markets.newyorkfed.org/api/rp/repo/all/results/last/40.json) | 每日。工具使用是确认信号，不是顶部信号。 |
| SOFR p99 − 中位数 | `percentPercentile99 − percentRate` | 仅展示 / 确认，不设硬编码警报评分。 | [纽约联储 SOFR API](https://markets.newyorkfed.org/api/rates/secured/sofr/last/15.json) | 每日。尾部扩大可能在中位数变动前反映融资压力。 |
| SOFR − IORB（融资价格分项） | `(SOFR − IORB) × 100`，单位基点 | 受日历因素影响的日期不能触发警报。**策略分项触发** = 剔除日历因素后的 5 次观测中位数 ≥ +3bp，*且*最近 3 次非日历观测均 ≥ +3bp；≥ +5bp 为升高。保留参考区间：连续 3 次非日历观测 ≥ +2bp 为关注，≥ +5bp 为升高。 | [纽约联储 SOFR](https://markets.newyorkfed.org/api/rates/secured/sofr/last/15.json)、[美联储 PRATES IORB](https://www.federalreserve.gov/datadownload/Choose.aspx?rel=PRATES)、[国债拍卖数据](https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query) | 每日；主线为最近 5 次非日历观测的中位数。月末 / 季末、企业预缴税日期、发行金额至少 `$30B` 的国债拍卖发行日均标注并从规则中排除。 |
| 银行准备金余额（流动性缓冲分项） | 水平单位 `$T`；`Δ1w = current − as-of(t−7d)`、`Δ4w = current − as-of(t−28d)`，单位 `$B`；速度 = `Δ4w ÷ 4` | **触发** = 水平 ≤ `$2.90T`，*且* `Δ4w` ≤ `−$50B`；**升高** = 水平 ≤ `$2.85T`，或 `Δ4w` ≤ `−$100B`；仅满足一项 = *接近触发*（不计数）；缺少 4 周前观测 = *不完整*（绝不计数）。 | [H.4.1 表 1](https://www.federalreserve.gov/releases/h41/current/h41.htm)、[FRED WRESBAL](https://fred.stlouisfed.org/series/WRESBAL) | 截至周三一周内日值的周平均，周四发布；10 天后过期。基准日变化量使用真实观测日期，不插值、不向前填充。独立于准备金 / GDP 百分位指标。 |
| 财政部一般账户（财政抽水分项） | 水平单位 `$T`；`Δ1w` / `Δ4w` / 速度公式同上 | **触发** = 水平 ≥ `$0.90T`，*且* `Δ4w` ≥ `+$50B`；**升高** = 水平 ≥ `$1.00T`，或 `Δ4w` ≥ `+$100B`；仅满足一项 = *接近触发*；缺少 4 周前观测 = *不完整*。 | [H.4.1 表 1](https://www.federalreserve.gov/releases/h41/current/h41.htm)、[FRED WTREGEN](https://fred.stlouisfed.org/series/WTREGEN)、[财政部 DTS 运营现金](https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/operating-cash-balance) | 每周（DTS 日终余额只作官方尾段备用数据，并标注为混合频率）。国库券结算时点会使余额跳变。 |
| 美元融资共振 | 三项分项中已触发的数量 | `0/3` 无共振 · `1/3` 关注（标明分项）· `2/3` 黄色预警，压力累积 · `3/3` 结构性顶部风险信号，即脆弱性的**确认**，明确不是确定性的市场顶部预测。过期、不可用或不完整的分项绝不计数，并使页面显示数据不完整。 | 与三项分项相同 | 绝对阈值是有文档说明的**使用者自行设定的策略阈值**，不是估计得到的统计定律，且依赖市场环境。 |
| LPI | 短期利率、久期供给、反向净流动性和 VIX 的百分位等权合成（各百分位仅使用当时及此前数据） | 独立的 LPI 市场状态逻辑，不是方向预测。 | [FRED](https://fred.stlouisfed.org/)、[FiscalData](https://fiscaldata.treasury.gov/)、[Cboe](https://www.cboe.com/) | 周度合成，输入频率不同。 |

<a id="l2--crowding"></a>
## L2 · 交易拥挤度

| 指标 | 定义 | 状态逻辑 | 数据源 | 频率 / 局限性 |
|---|---|---|---|---|
| COT 持仓 | 杠杆基金或管理资金净合约数、自身历史百分位和 z 分数 | 作为交易拥挤度背景和基差交易代理指标观察。 | [CFTC 公开报告](https://publicreporting.cftc.gov/) | 每周，发布存在滞后。 |
| 基差交易代理指标 | 对 2 年 / 5 年 / 10 年合约的资产管理机构多头百分位和杠杆基金空头百分位取均值 | 百分位代理指标，不是实际测得的现券—期货基差头寸。 | [CFTC 公开报告](https://publicreporting.cftc.gov/) | 每周；仅为持仓代理指标。 |
| SPY 前 10 / 前 5 权重 | SPY 官方持仓中权重最高的 10 只 / 5 只证券的权重之和 | 本地每日快照至少积累 60 个后才给出百分位状态。 | [SSGA SPY 持仓](https://www.ssga.com/us/en/intermediary/library-content/products/fund-data/etfs/us/holdings-daily-us-en-spy.xlsx) | 每个营业日。SPY 用作标普 500 的代理；发行方不提供历史持仓。 |

<a id="l3--transmission--amplifiers"></a>
## L3 · 传导与放大因素

| 指标 | 定义 | 解读 | 数据源 | 频率 / 局限性 |
|---|---|---|---|---|
| VIX 期限结构 | Cboe VIX、VIX3M 和可选 VIX9D 日收盘值（备用源 FRED VIXCLS / VXVCLS） | 曲线使用 VIX 和 VIX3M 均有数据的最近共同日期（VIX9D 可选，且仅在同日显示）；VIX3M 高于 VIX 时为远期升水（contango）。 | [VIX](https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv)、[VIX9D](https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX9D_History.csv)、[VIX3M](https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX3M_History.csv) | 每个营业日。曲线形态不预测方向。 |
| HY / IG / BBB OAS | ICE BofA 期权调整利差及其 60 日变化 | 信用利差扩大可确认压力已从股票传导至其他市场。 | [HY](https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLH0A0HYM2)、[IG](https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLC0A0CM)、[BBB](https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAMLC0A4CBBB) | 每日。指数利差无法单独识别 AI 发行人。 |
| AI 市场宽度 | 固定篮子中位于 50 日 / 200 日均线上方的比例 | 衡量市场宽度 / 领涨表现，不进入评分。 | [Yahoo Finance](https://finance.yahoo.com/) 复权收盘价 | 每日。固定篮子存在选择偏差 / 幸存者偏差。 |
| SMH/SPY 与 SOXX/SPY | ETF 复权收盘价比值，及其 50 日 / 200 日均线和 60 日变化 | 半导体相对大盘的领涨表现。 | [Yahoo Finance](https://finance.yahoo.com/) | 每日。ETF 调仓可能造成结构性断点。 |
| 自建 GEX | 根据 SPY/QQQ 期权链，按行权价汇总 Black–Scholes gamma | 正估值可能抑制波动，负估值可能放大波动；这是模型估计。 | [Yahoo Finance 期权](https://finance.yahoo.com/) | 日内 / 日度期权链可用性和模型假设限制精度。 |

<a id="intentionally-excluded-or-manual-only"></a>
## 刻意排除或仅限手动的数据

* **DIX：** 未接入可长期稳定使用的公开接口，排除在自动评分之外。FINRA ATS/Reg SHO 不视为等价替代。
* **AI 资本开支周期：** 刻意不纳入本次快变量实现；慢速季度数据不会成为第四层，也不合并进快速确认信号。
* **远期市盈率、发行人 CDS、详细 DRAM/NAND 合约价格和管理层指引：** 依赖付费或手动流程，不作为自动更新的当前数据展示。

<a id="lpi-data-lineage-and-freshness"></a>
## LPI 数据沿革与时效

| 因子 | 主数据源 | 主源最后一次观测之后的拼接源 | 备注 |
|---|---|---|---|
| 短期利率 | FRED SOFR（2018 年前使用 DFF） | 纽约联储 SOFR 中位数 | 每周 W-WED 最后值 |
| 净流动性 | FRED WALCL − WTREGEN − RRPONTSYD | H.4.1 总资产和 TGA 周平均；纽约联储隔夜逆回购 | 允许跨一个内部缺口沿用前值，不延伸到最后一次发布之后 |
| 久期供给 | 财政部拍卖查询（13 周名义及 TIPS Notes 和 Bonds 拍卖金额合计，期限至少 1.5 年，含续发行，不含浮息国债 FRN，单位 `$B`） | TreasuryDirect 已拍卖证券 API，补充 FiscalData 尚未收录的拍卖 | 排除日期晚于今天的拍卖；周度行不超出数据源覆盖的最后日期 |
| 波动率放大因素 | Yahoo ^VIX | 无 | 周收盘值 |

合成值取共同基准周（各因子最后一个有效周中的最早周）。共同基准周距今超过 12 天即标为过期；页面以灰色展示最后已知值，并停止输出行动措辞。条件尾部统计使用完整的标普 500 周度价格路径计算未来表现，各列给出相应期限内最大回撤超过 5% 或 10% 的频率。COT 图表百分位采用扩展窗口（每一周只与该周当时可得的历史比较）；z 分数使用滚动 156 周窗口。

<a id="freshness"></a>
## 数据时效

按营业日更新的日度序列超过四个日历日后置灰；准备金周度序列超过十个日历日后置灰。每张新卡片同时报告底层观测日期和流水线获取时间。FRED 实时读取先重试，仅在必要时使用已提交的官方 FRED CSV 响应缓存；时效判断始终以观测日期为准。

<a id="fragility-chain-v4"></a>
## 脆弱性传导链（v4）

传导链考察压力是否按常见顺序推进：背景缓冲变薄，继而回购承压、准备金稀缺，再传导至信用、利率和美元，最终放大价格波动。每个指标为触发、未触发或不可用；不可用指标从计数中排除，过期序列视为不可用。

| 阶段 | 指标与触发规则 |
|---|---|
| 0 背景 | LPI ≥ 60（周度，过期时不可用）；基差交易代理指标 ≥ 80；准备金分项触发或升高；准备金 / GDP 为预警或升高 |
| 1 回购承压 | 剔除日历因素后的 SOFR − IORB 5 日中位数 ≥ +3 bp；TGCR − IORB 与 BGCR − IORB 的 5 日中位数 ≥ +3 bp；SOFR 第 99 百分位 − 中位数达到关注或以上；3 个月国库券 − SOFR 达到或超过自身第 90 百分位 |
| 2 准备金稀缺 | EFFR − IORB ≥ −1 bp，或 20 日上升至少 2 bp；常备回购工具被使用（7 日合计 ≥ $1B）；贴现窗口达到或超过自身 3 年第 95 百分位，且 4 周变化为正 |
| 3 传导 | HY OAS、HY − IG、CCC − BB 的 20 日变化 z ≥ 1.5；10 年收益率实现波动率达到或超过自身 5 年第 80 百分位；广义美元指数 20 日变化 z ≥ 1.5；金融商业票据 − 国库券利差达到或超过自身第 90 百分位 |
| 4 放大 | 交易商 gamma 为负；VIX 曲线为近端升水 / 倒挂（backwardation）；2 周板块相关性 ≥ 0.6 且高于 1 个月值；SPY 下跌日成交量 ≥ 20 日均量的 1.5 倍 |

两个及以上指标触发时，阶段为“已确认”；一个触发为“部分触发”；均未触发为“平静”。阶段 2 有可单独确认该阶段的硬触发条件：EFFR 达到或超过 IORB，或常备回购使用量高于 $1B 且达到或超过自身 3 年第 95 百分位。

传导链等级：阶段 1 确认为关注；阶段 2、3 或 4 确认为升高；阶段 2 至 4 中至少两个确认为压力。背景已确认时，只在当前等级低于升高的情况下，将等级上调一级。核心结论中的立场句来自传导链等级。周度 LPI 作为背景展示，不再决定立场。

每次生产运行均与 `data/chain-state.json` 中上次保存的运行比较；传导链等级、任一阶段状态或 FSI 区间变化时追加事件。不可用读数不生成事件，也不覆盖最后已知值，避免把数据中断显示成压力缓解。

<a id="funding-stress-index-v4"></a>
## 融资压力指数（v4）

三项日度利差，单位均为基点：回购 = SOFR − IORB（5 次观测中位数）；银行间 = EFFR − IORB；尾部 = SOFR 第 99 百分位 − SOFR（5 次观测中位数）。IORB 于 2021-07-29 启用之前，以 IOER 为锚。每项利差在过去 1,260 次观测（至少 250 次）中转换为百分位，仅使用过去和当前数据，重复值采用平均秩。FSI 为可用百分位的均值，至少需要两项。区间：低于 60 为正常，60 至 80 为关注，80 至 95 为升高，95 或以上为压力。指数在总览中与阶段 1、2 并列，不进入传导链等级、LPI 或去杠杆条件计数。

自 2019 年起回测：2019 年 9 月峰值 100，2020 年 3 月峰值 97，2025 年 10 至 11 月峰值 90，2023 年 3 月峰值 37（银行倒闭属于存款挤兑，并非融资价格事件），2025 年 4 月峰值 60。约 6% 的日期达到 80 或以上。

<a id="descriptive-fred-indicators-v2"></a>
## FRED 描述性指标（v2）

这些序列仅进入“条件”层，不进入 LPI、去杠杆条件计数、核心结论立场或任何合成指标。规则如下：

* 信用利差：压力 = 水平百分位 >= 95 且 20 日变化 z >= 2；升高 = 百分位 >= 90 且 z >= 1；关注 = 百分位 >= 80 或 z >= 2；否则为正常。利率：升高 = 水平百分位 >= 80 且变化 z >= 1（处于高位且继续上升）；关注 = 百分位 >= 80；否则为正常。两者均需至少一年历史。NFCI、ANFCI 和圣路易斯金融压力指数以 0（各自历史均值）作为关注线，以 1.0（使用者设定的经验值）作为升高线。百分位和 z 分数将最新水平或其变化，与序列自身过去三年的分布比较。
* 后备工具使用量（常备回购、互换额度、FIMA 回购）低于 $1B 时为“平静”，高于该下限后与自身第 95 百分位比较；互换使用 $5B 下限；贴现窗口与自身第 95 百分位比较。“已使用的后备工具”计数覆盖常备回购、互换额度和 FIMA 回购；贴现窗口单独判定状态。
* 外国官方逆回购池仅作背景。
* 周度序列在更新周期加宽限期后过期（见下文 `max_age_days`）。过期序列不显示状态，也绝不向前填充。
* FRED 的 ICE BofA OAS 序列约有三年历史，因此其百分位使用该窗口。
* 近期变化面板从相同序列重建七天前每个指标的状态并列出差异，再加入标准化后幅度最大的一周变动（日度序列取 5 次观测变化的 z 分数，周度序列取 1 次观测，阈值为绝对 z 值 >= 1.5）。传导链阶段另外与 5 至 10 天前的内嵌每日快照比较；快照尚未形成时，面板提示正在积累历史。
* 准备金管理购买：美联储于 2025-12-10 宣布该计划，见[纽约联储操作政策声明](https://www.newyorkfed.org/markets/opolicy/operating_policy_251210a)和[美联储新闻稿](https://www.federalreserve.gov/newsevents/pressreleases/monetary20251210a1.htm)。看板展示所持短期国库券（WSHOBL）的实际变化，并与计划开始以来的平均值比较。

<a id="liquidity-calendar"></a>
### 流动性日历

滚动窗口从七天前至未来 120 天。状态标签为：已公告（财政部 upcoming-auctions 数据源）、已排期（美联储 FOMC 日历、纳税日、月末与季末）、估算（季度再融资公告为 2、5、8、11 月的首个周三；结算为 15 日，遇非营业日顺延；不建模节假日）。周度柱为事件计数，季末和再融资结算各计两次。不声称具有严重程度百分位。内置 FOMC 列表的结束日期早于窗口终点时，单元测试会失败。

<a id="data-health"></a>
### 数据健康

每个数据源在 `health.py` 注册名称、提供方、最后观测日期、频率和状态（最新 current、缓存 cached、过期 stale、失败 failed）。页头状态标签汇总数量，方法部分逐行列出，`data/health.json` 和 Actions 步骤摘要携带相同信息。

<a id="embedded-state"></a>
### 内嵌状态

`hgex-state` 最多保存 400 个 SPY/QQQ gamma 每日快照；`dash-state` 保存 45 个每日快照，包含传导链等级、各阶段状态和 FSI 区间。`data/chain-state.json` 保存最近一次运行和最多 200 条阶段变化事件；生产运行写入，降级测试运行不写入。前述两类内嵌状态均位于 `index.html` 内，因为工作流只提交生成文件。不得用本地生成的 `index.html` 覆盖并提交托管版本。

<a id="secured-repo-versus-interbank-funding-v3"></a>
### 有担保回购与银行间融资（v3）

将两个隔夜市场与 IORB（美联储支付的准备金余额利率）比较。

* 有担保回购：SOFR（全部国债回购）、BGCR（三方回购加 GCF）、TGCR（仅三方回购）。以国债作抵押借入现金。当交易商需要现金为国债库存或结算融资，或现金从货币市场基金流向 TGA 时，这些利率会上升。它们衡量抵押品和交易商资产负债表压力。
* 无担保银行间融资：EFFR（联邦基金，约 $0.1T，主要为联邦住房贷款银行 FHLB 出借）和 OBFR（联邦基金加欧洲美元，约 $0.2T）。银行竞相获取准备金时，这些利率会向 IORB 靠拢。它们直接衡量准备金稀缺程度。

分类函数为 `fred_monitor.funding_locus`，使用 SOFR - IORB 的 5 次非日历观测中位数和 EFFR - IORB：

| 有担保利差中位数 >= +3 bp | EFFR - IORB >= 0 bp，或 20 次观测上升 >= +2 bp | 压力位置 |
|---|---|---|
| 是 | 是 | 广泛（回购与银行间均偏紧，呈现准备金稀缺特征） |
| 是 | 否 | 有担保（抵押品和交易商压力，准备金并不稀缺） |
| 否 | 是 | 无担保（少见，需检查银行个体融资状况） |
| 否 | 否 | 平稳 |

EFFR - IORB 状态是百分位规则的例外（D2）：它从约 -7 bp（2023 年至 2025 年 8 月）升至 2025 年 11 月的约 -2 bp，并保持在该水平。因此，即使没有新变化，3 年百分位仍会接近最高值。状态改用 IORB 锚：达到或超过 -1 bp，或 20 次观测上升至少 +2 bp 时为关注；达到或超过 0 bp 时为升高。阈值是使用者设定的参考值。压力位置及这些状态均为描述性信息，不进入 LPI、合成指标或去杠杆计数（D6）。

<a id="net-liquidity-decomposition-v3"></a>
### 净流动性分解（v3）

净流动性 = 美联储总资产（WALCL）- TGA（WTREGEN）- 隔夜逆回购 ON RRP（RRPONTSYD），单位十亿美元，使用三项均有数据的 H.4.1 周三。ON RRP 为日度数据，取当周周三值，或周三之前三天内最新发布值。行数据截止于最近共同周三；不对任何序列向前填充。周度贡献为：+资产变化、-TGA 变化、-ON RRP 变化，合计等于净流动性变化。

结果取决于观察窗口和结束日期。H.4.1 使用周三水平，而 Daily Treasury Statement 提供每日 TGA 余额，因此以 DTS 构建的 5 个营业日合计会不同于 H.4.1 的 1 周变化。纳税日、月末或附息国债结算附近的单周数据可能使方向反转。卡片显示 1 周和 4 周变化；图表展示每周各项贡献，便于查看究竟是哪一项发生变化。

<a id="market-tape-v3"></a>
### 市场交易表现（v3）

使用 Yahoo Finance 每日复权收盘价：RSP/SPY、IWM/SPY、QQQ/SPY 比值（20 日百分比变化及其 3 年百分位、50 日均线），SPY 成交量除以前 20 个交易日均量（不含当日），以及 GLD 和 USO 的 1、5、20 日收益率。这些仅提供背景。RSP/SPY 下降表示支撑指数的股票更少；下跌日成交量比值接近 2 倍，提示被迫交易或对冲资金流。上述指标均不进入 LPI、合成指标或去杠杆计数。

<a id="other-v3-cards"></a>
### 其他 v3 卡片

* HY - IG OAS（BAMLH0A0HYM2 - BAMLC0A0CM），单位 bp：高收益风险相对投资级的额外利差。
* 2 年国债收益率（DGS2）与 10 年 / 2 年收益率实现波动率：20 个交易日内每日收益率变化的标准差，乘以 252 的平方根，单位 bp。
* 3 个月国库券减 SOFR（DTB3 - SOFR），单位 bp。DTB3 按贴现收益率报价，因此水平略有负偏差；变化比绝对水平更有信息量。

<a id="data-dictionary-fred-and-ny-fed-series"></a>
### 数据字典（FRED 与纽约联储序列）

除 BGCR 和 BGCRVOL 外，全部序列从 fredgraph.csv 获取；由于 FRED 不提供 BGCR，这两项来自[纽约联储市场参考利率 API](https://markets.newyorkfed.org/api/rates/secured/bgcr/search.json)。纽约联储序列使用相同的只合并、不截短历史的缓存机制（`data/fred-cache/NYFED_<id>.csv`）。

表中 `funding`、`backstop`、`fedbs`、`credit`、`rates`、`vol` 为代码使用的章节标识；`pct`、`bp`、`$B`、`$T` 保留原展示单位标识，分别表示百分比、基点、十亿美元、万亿美元。背景对应 context，状态对应 state。

| 序列 | 名称 | 章节 | 原始单位 | 展示单位 | 频率 | 最长有效期（天） | 用途 |
|---|---|---|---|---|---|---|---|
| [SOFR](https://fred.stlouisfed.org/series/SOFR) | 有担保隔夜融资利率 SOFR | funding | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [IORB](https://fred.stlouisfed.org/series/IORB) | 准备金余额利率 IORB | funding | 百分比 | pct | 每个营业日 | 10 | 背景 |
| [TGCRRATE](https://fred.stlouisfed.org/series/TGCRRATE) | 三方一般抵押品回购利率 | funding | 百分比 | pct | 每个营业日 | 5 | 状态 |
| [EFFR](https://fred.stlouisfed.org/series/EFFR) | 有效联邦基金利率 | funding | 百分比 | pct | 每个营业日 | 5 | 状态 |
| [OBFR](https://fred.stlouisfed.org/series/OBFR) | 隔夜银行融资利率 | funding | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [EFFRVOL](https://fred.stlouisfed.org/series/EFFRVOL) | 有效联邦基金成交量 | funding | 十亿美元 | $B | 每个营业日 | 5 | 背景 |
| [OBFRVOL](https://fred.stlouisfed.org/series/OBFRVOL) | 隔夜银行融资成交量 | funding | 十亿美元 | $B | 每个营业日 | 5 | 背景 |
| [TGCRVOLUME](https://fred.stlouisfed.org/series/TGCRVOLUME) | 三方一般抵押品回购成交量 | funding | 十亿美元 | $B | 每个营业日 | 5 | 背景 |
| [BGCR](https://www.newyorkfed.org/markets/reference-rates/bgcr) | 广义一般抵押品回购利率（纽约联储） | funding | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [BGCRVOL](https://www.newyorkfed.org/markets/reference-rates/bgcr) | 广义一般抵押品回购成交量（纽约联储） | funding | 十亿美元 | $B | 每个营业日 | 5 | 背景 |
| [SOFR1](https://fred.stlouisfed.org/series/SOFR1) | SOFR 第 1 百分位 | funding | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [SOFR25](https://fred.stlouisfed.org/series/SOFR25) | SOFR 第 25 百分位 | funding | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [SOFR75](https://fred.stlouisfed.org/series/SOFR75) | SOFR 第 75 百分位 | funding | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [SOFR99](https://fred.stlouisfed.org/series/SOFR99) | SOFR 第 99 百分位 | funding | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [SOFRVOL](https://fred.stlouisfed.org/series/SOFRVOL) | SOFR 成交量 | funding | 十亿美元 | $B | 每个营业日 | 5 | 背景 |
| [RPONTSYD](https://fred.stlouisfed.org/series/RPONTSYD) | 常备回购 / 隔夜回购（美国国债） | backstop | 十亿美元 | $B | 每个营业日 | 5 | 状态 |
| [WLCFLPCL](https://fred.stlouisfed.org/series/WLCFLPCL) | 贴现窗口一级信贷 | backstop | 百万美元 | $B | 每周（H.4.1，周三水平，周四发布） | 12 | 状态 |
| [SWPT](https://fred.stlouisfed.org/series/SWPT) | 央行流动性互换 | backstop | 百万美元 | $B | 每周（H.4.1，周三水平，周四发布） | 12 | 状态 |
| [H41RESPPALGTRFNWW](https://fred.stlouisfed.org/series/H41RESPPALGTRFNWW) | FIMA 回购工具（实际使用量） | backstop | 百万美元 | $B | 每周（H.4.1，周三水平，周四发布） | 12 | 状态 |
| [WLRRAFOIAL](https://fred.stlouisfed.org/series/WLRRAFOIAL) | 外国官方逆回购池（负债） | backstop | 百万美元 | $B | 每周（H.4.1，周三水平，周四发布） | 12 | 背景 |
| [WSHOBL](https://fred.stlouisfed.org/series/WSHOBL) | SOMA 短期国库券 | fedbs | 百万美元 | $B | 每周（H.4.1，周三水平，周四发布） | 12 | 背景 |
| [WSHOSHO](https://fred.stlouisfed.org/series/WSHOSHO) | SOMA 买断持有证券 | fedbs | 百万美元 | $T | 每周（H.4.1，周三水平，周四发布） | 12 | 背景 |
| [WSHONBNL](https://fred.stlouisfed.org/series/WSHONBNL) | SOMA 中长期国债（名义） | fedbs | 百万美元 | $B | 每周（H.4.1，周三水平，周四发布） | 12 | 背景 |
| [WSHOMCB](https://fred.stlouisfed.org/series/WSHOMCB) | SOMA 抵押贷款支持证券 | fedbs | 百万美元 | $B | 每周（H.4.1，周三水平，周四发布） | 12 | 背景 |
| [WSEFINTL1](https://fred.stlouisfed.org/series/WSEFINTL1) | 为外国官方账户托管的证券 | fedbs | 百万美元 | $T | 每周（H.4.1，周三水平，周四发布） | 12 | 背景 |
| [RRPONTSYD](https://fred.stlouisfed.org/series/RRPONTSYD) | 隔夜逆回购（ON RRP）接受量 | fedbs | 十亿美元 | $B | 每个营业日 | 5 | 背景 |
| [WALCL](https://fred.stlouisfed.org/series/WALCL) | 美联储总资产 | fedbs | 百万美元 | $T | 每周（H.4.1，周三水平，周四发布） | 12 | 背景 |
| [WRESBAL](https://fred.stlouisfed.org/series/WRESBAL) | 在美联储银行的准备金余额 | fedbs | 百万美元 | $T | 每周（H.4.1，周三水平，周四发布） | 12 | 背景 |
| [WTREGEN](https://fred.stlouisfed.org/series/WTREGEN) | 财政部一般账户 | fedbs | 百万美元 | $T | 每周（H.4.1，周三水平，周四发布） | 12 | 背景 |
| [BAMLH0A0HYM2](https://fred.stlouisfed.org/series/BAMLH0A0HYM2) | 美国高收益债 OAS | credit | 百分比 | bp | 每个营业日 | 5 | 状态 |
| [BAMLC0A0CM](https://fred.stlouisfed.org/series/BAMLC0A0CM) | 美国投资级债 OAS | credit | 百分比 | bp | 每个营业日 | 5 | 状态 |
| [BAMLC0A4CBBB](https://fred.stlouisfed.org/series/BAMLC0A4CBBB) | 美国 BBB 级债 OAS | credit | 百分比 | bp | 每个营业日 | 5 | 状态 |
| [BAMLH0A1HYBB](https://fred.stlouisfed.org/series/BAMLH0A1HYBB) | BB 级债 OAS | credit | 百分比 | bp | 每个营业日 | 5 | 状态 |
| [BAMLH0A2HYB](https://fred.stlouisfed.org/series/BAMLH0A2HYB) | B 级债 OAS | credit | 百分比 | bp | 每个营业日 | 5 | 状态 |
| [BAMLH0A3HYC](https://fred.stlouisfed.org/series/BAMLH0A3HYC) | CCC 及以下评级债 OAS | credit | 百分比 | bp | 每个营业日 | 5 | 状态 |
| [BAMLEMCBPIOAS](https://fred.stlouisfed.org/series/BAMLEMCBPIOAS) | 新兴市场公司债 Plus OAS | credit | 百分比 | bp | 每个营业日 | 5 | 背景 |
| [NFCI](https://fred.stlouisfed.org/series/NFCI) | 芝加哥联储全国金融状况指数 | credit | 指数 | index | 每周（周五） | 14 | 背景 |
| [ANFCI](https://fred.stlouisfed.org/series/ANFCI) | 调整后 NFCI | credit | 指数 | index | 每周（周五） | 14 | 背景 |
| [STLFSI4](https://fred.stlouisfed.org/series/STLFSI4) | 圣路易斯联储金融压力指数 | credit | 指数 | index | 每周（周五） | 14 | 背景 |
| [DCPF3M](https://fred.stlouisfed.org/series/DCPF3M) | 3 个月 AA 级金融商业票据利率 | credit | 百分比 | pct | 每个营业日 | 7 | 背景 |
| [DTB3](https://fred.stlouisfed.org/series/DTB3) | 3 个月国库券二级市场利率 | credit | 百分比 | pct | 每个营业日 | 7 | 背景 |
| [DGS2](https://fred.stlouisfed.org/series/DGS2) | 2 年国债收益率 | rates | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [DGS5](https://fred.stlouisfed.org/series/DGS5) | 5 年国债收益率 | rates | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [DGS10](https://fred.stlouisfed.org/series/DGS10) | 10 年国债收益率 | rates | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [DGS30](https://fred.stlouisfed.org/series/DGS30) | 30 年国债收益率 | rates | 百分比 | pct | 每个营业日 | 5 | 状态 |
| [T10Y2Y](https://fred.stlouisfed.org/series/T10Y2Y) | 10 年减 2 年国债利差 | rates | 百分比 | bp | 每个营业日 | 5 | 背景 |
| [T10Y3M](https://fred.stlouisfed.org/series/T10Y3M) | 10 年减 3 个月国债利差 | rates | 百分比 | bp | 每个营业日 | 5 | 背景 |
| [DFII10](https://fred.stlouisfed.org/series/DFII10) | 10 年 TIPS 实际收益率 | rates | 百分比 | pct | 每个营业日 | 5 | 状态 |
| [T10YIE](https://fred.stlouisfed.org/series/T10YIE) | 10 年盈亏平衡通胀率 | rates | 百分比 | pct | 每个营业日 | 5 | 背景 |
| [THREEFYTP10](https://fred.stlouisfed.org/series/THREEFYTP10) | Kim-Wright 10 年期限溢价（模型估计） | rates | 百分比 | pct | 每个营业日 | 7 | 状态 |
| [TASACBW027SBOG](https://fred.stlouisfed.org/series/TASACBW027SBOG) | 商业银行：国债与机构证券 | rates | 十亿美元 | $B | 每周（H.8） | 14 | 背景 |
| [DTWEXBGS](https://fred.stlouisfed.org/series/DTWEXBGS) | 名义广义美元指数 | rates | 指数 | index | 每个营业日 | 8 | 背景 |
| [VIXCLS](https://fred.stlouisfed.org/series/VIXCLS) | CBOE 波动率指数收盘值 | vol | 指数 | index | 每个营业日 | 5 | 背景 |
| [VXVCLS](https://fred.stlouisfed.org/series/VXVCLS) | CBOE 3 个月波动率指数收盘值 | vol | 指数 | index | 每个营业日 | 5 | 背景 |
