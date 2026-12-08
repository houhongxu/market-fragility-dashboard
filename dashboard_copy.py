"""精简双语看板的英文显示文案 / Compact English presentation copy for both entries.

仅改可见文字与显示属性，脚本、样式和机读属性逐字保留。
Only visible text/display attributes change; scripts, styles and machine attributes stay exact.
"""
from __future__ import annotations

from html import escape, unescape
from html.parser import HTMLParser
import re

# 稳定原句映射，不绑定快照日期或读数 / Stable source phrases, independent of snapshot values.
COPY_TEXT = {
    'SOFR is a secured repo rate (cash lent against Treasuries); EFFR is the unsecured rate banks pay each other for reserves. SOFR above IORB while EFFR stays below IORB points to collateral and dealer balance-sheet pressure; EFFR rising to IORB points to scarce reserves. The +3bp line is the operator strategy threshold, not an empirical law.': 'SOFR measures Treasury-backed repo; EFFR measures unsecured reserve funding. SOFR above IORB with EFFR below points to collateral/dealer pressure; EFFR toward IORB points to scarce reserves; +3bp is a user strategy threshold, not a law.',
    'Overview 总览': 'Overview',
    'Chain level 传导链等级': 'Chain level',
    'Is the cushion thin? 缓冲是否变薄': 'Is the cushion thin?',
    'Are collateral and dealer balance sheets tight? 抵押品和交易商资产负债表是否紧张': 'Are collateral and dealer balance sheets tight?',
    'Are banks bidding for reserves? 银行是否开始抢准备金': 'Are banks bidding for reserves?',
    'Has pressure reached credit, rates and the dollar? 压力是否传到信用、利率和美元': 'Has pressure reached credit, rates and the dollar?',
    'Will price moves be amplified? 下跌是否会被放大': 'Will price moves be amplified?',
    'Funding stress index 资金压力指数': 'Funding stress index',
    'About this indicator 说明': 'About this indicator',
    'Stage changes 阶段变化记录': 'Stage changes',
    'What changed 本周变化': 'What changed',
    '关键结论 Key Takeaway': 'Key takeaway',
    '第一层 · 背景脆弱度 Backdrop': 'Layer 1 · Backdrop',
    'Elevated: cushion thin; see the chain for the stance 偏高': 'Elevated: thin cushion; stance follows the chain',
    'Regime · 状态': 'Regime',
    'Decompress 减压': 'Decompress',
    'Danger zone 危险区 ●': 'Danger zone',
    'Cushion thick 缓冲厚': 'Cushion thick',
    'Inflection watch 拐点观察': 'Inflection watch',
    'Short Rate 资金价格': 'Short Rate',
    'Duration Supply 久期供给': 'Duration Supply',
    'Net Liquidity 银行水位 (inv)': 'Net liquidity (inverted)',
    'Vol Amplifier 波动放大器': 'Vol Amplifier',
    '第二层 · 资金、信用与利率条件 Conditions': 'Layer 2 · Funding, credit and rates',
    '美元资金压力 · SOFR−IORB + bank reserves + TGA': 'Dollar funding pressure · SOFR−IORB, reserves, TGA',
    '传导路径 · read left to right': 'Transmission · read left to right',
    'Where is the funding pressure? 资金压力在哪个市场': 'Where is the funding pressure?',
    'Rate 利率': 'Rate',
    'Secured repo 担保回购 (collateral: Treasuries)': 'Secured repo (Treasury collateral)',
    'Unsecured bank funding 无担保银行间': 'Unsecured bank funding',
    'About this diagnostic 说明': 'About this diagnostic',
    'Backstop facilities 后备工具': 'Backstop facilities',
    'Standing repo facility, 7-day total · 常备回购便利 7日合计': 'Standing repo facility · 7-day total',
    'Discount window primary credit · 贴现窗口': 'Discount window primary credit',
    'Central bank liquidity swaps · 央行流动性互换': 'Central bank liquidity swaps',
    'FIMA repo facility, actual usage · FIMA 回购便利用量': 'FIMA repo facility, actual usage',
    'Foreign official reverse repo pool · 外国官方逆回购池': 'Foreign official reverse repo pool',
    'Repo and interbank spreads, dispersion & volume 回购与银行间利差、分布与成交量': 'Repo and interbank spreads, dispersion & volume',
    'EFFR minus IORB · 联邦基金利率减 IORB (银行间)': 'EFFR minus IORB',
    'BGCR minus IORB · 广义一般担保回购减 IORB': 'BGCR minus IORB',
    'SOFR minus EFFR · 担保减无担保': 'SOFR minus EFFR',
    'TGCR minus IORB · 三方回购利率减 IORB': 'TGCR minus IORB',
    'SOFR 99th percentile minus median · SOFR 第99分位减中位数': 'SOFR 99th percentile minus median',
    'SOFR transaction volume · SOFR 成交量': 'SOFR transaction volume',
    'SOFR distribution SOFR 分布': 'SOFR distribution',
    'SOFR percentiles minus IORB · SOFR 分位数减 IORB': 'SOFR percentiles minus IORB',
    'Supplementary confirmation 补充确认': 'Supplementary confirmation',
    'Net liquidity and its drivers 净流动性与驱动项': 'Net liquidity and its drivers',
    'Net liquidity (Fed assets - TGA - ON RRP) · 净流动性': 'Net liquidity (Fed assets - TGA - ON RRP)',
    'Reserve balances · 准备金余额': 'Reserve balances',
    'Treasury General Account · 财政部 TGA': 'Treasury General Account',
    'Weekly net-liquidity contributions · 净流动性周度贡献': 'Weekly net-liquidity contributions',
    'Reserve management purchases 准备金管理购买': 'Reserve management purchases',
    'SOMA Treasury bills · SOMA 持有 T-bill': 'SOMA Treasury bills',
    'SOMA securities held outright · SOMA 持有证券总额': 'SOMA securities held outright',
    'Custody holdings for foreign official accounts · 外国官方托管证券': 'Custody holdings for foreign official accounts',
    'Weekly change in T-bill holdings · T-bill 周变化 (RMP flow)': 'Weekly T-bill holdings change · RMP flow',
    'SOMA composition · SOMA 构成': 'SOMA composition',
    'Fed total assets · 美联储总资产': 'Fed total assets',
    'Spread ladder 利差梯度': 'Spread ladder',
    'High yield OAS · 高收益债 OAS': 'High yield OAS',
    'Investment grade OAS · 投资级 OAS': 'Investment grade OAS',
    'CCC and lower OAS · CCC及以下 OAS': 'CCC and lower OAS',
    'Quality spread & conditions 质量利差与金融条件': 'Quality spread & conditions',
    'CCC minus BB OAS · CCC 减 BB 质量利差': 'CCC minus BB OAS',
    'HY minus IG OAS · 高收益减投资级利差': 'HY minus IG OAS',
    'Chicago Fed NFCI · 芝加哥联储金融条件指数': 'Chicago Fed NFCI',
    'Adjusted NFCI (ANFCI) · 调整后 NFCI': 'Adjusted NFCI (ANFCI)',
    'St. Louis Fed Financial Stress Index · 圣路易斯联储金融压力指数': 'St. Louis Fed Financial Stress Index',
    'Financial CP minus 3m T-bill · 金融 CP 减 3个月 T-bill': 'Financial CP minus 3m T-bill',
    'EM corporate OAS · 新兴市场公司债 OAS': 'EM corporate OAS',
    'High-yield rating ladder · 高收益评级梯度 OAS': 'High-yield rating ladder',
    'CCC minus BB · 质量利差': 'CCC minus BB',
    'CCC minus BB, 20-day change · 20日变化': 'CCC minus BB, 20-day change',
    '30-year Treasury yield · 30年期国债收益率': '30-year Treasury yield',
    '10-year Treasury yield · 10年期国债收益率': '10-year Treasury yield',
    '2-year Treasury yield · 2年期国债收益率': '2-year Treasury yield',
    'Treasury realized volatility (20d) · 国债已实现波动率': 'Treasury realized volatility (20d)',
    '3m T-bill minus SOFR · 3个月国库券减 SOFR': '3m T-bill minus SOFR',
    '5s30s slope · 5年至30年期限利差': '5s30s slope',
    '2s10s slope · 2年至10年期限利差': '2s10s slope',
    '3m10y slope · 3个月至10年期限利差': '3m10y slope',
    '10-year real yield · 10年期实际利率': '10-year real yield',
    '10-year breakeven inflation · 10年期盈亏平衡通胀': '10-year breakeven inflation',
    '10-year term premium (Kim-Wright) · 10年期期限溢价': '10-year term premium (Kim-Wright)',
    'Bank holdings of Treasuries and agencies · 商业银行持有国债和机构债': 'Bank holdings of Treasuries and agencies',
    'Broad dollar index · 广义美元指数': 'Broad dollar index',
    '30Y and 10Y yields · 30年与10年期收益率': '30Y and 10Y yields',
    'Term premium and real yield · 期限溢价与实际利率': 'Term premium and real yield',
    '第三层 · 拥挤度 Crowding': 'Layer 3 · Crowding',
    'Equal-weight vs cap-weight (RSP / SPY) · 等权相对市值加权': 'Equal-weight vs cap-weight (RSP / SPY)',
    'Small caps vs large caps (IWM / SPY) · 小盘相对大盘': 'Small caps vs large caps (IWM / SPY)',
    'Nasdaq-100 vs S&P 500 (QQQ / SPY) · 纳指相对标普': 'Nasdaq-100 vs S&P 500 (QQQ / SPY)',
    '/ 100 · basis-trade proxy 基差交易拥挤度': '/ 100 · basis-trade proxy',
    '第四层 · 放大器与触发器 Amplifiers & Triggers': 'Layer 4 · Amplifiers and triggers',
    'SPY volume vs 20-day average · SPY 成交量倍数': 'SPY volume vs 20-day average',
    'Gold (GLD) · 黄金': 'Gold (GLD)',
    'Oil (USO) · 原油': 'Oil (USO)',
    '指数伽马 · SqueezeMetrics 约定 · $bn / 1% move': 'Index gamma · SqueezeMetrics convention · $bn / 1% move',
    '修复信号 · de-lever': 'Recovery · de-leveraging',
    'Recovery signals confirmed 修复信号': 'Recovery signals confirmed',
    'Liquidity calendar · next 120 days · 压力日历': 'Liquidity calendar · next 120 days',
    'Inflection watch<br>拐点观察': 'Inflection watch',
    'Danger zone<br>危险区': 'Danger zone',
    'Cushion thick<br>缓冲厚': 'Cushion thick',
    'Decompress<br>减压': 'Decompress',
    '4-layer risk stack: fragility · conditions · crowding · amplifiers · scheduled hourly via GitHub Actions, actual cadence may lag': 'Four layers: backdrop, conditions, crowding, amplifiers. Hourly GitHub Actions schedule; actual updates may lag.',
    'fragility chain: pressure usually moves from repo to reserves to credit and rates, then to prices. Click a stage to open its section.': 'Pressure can spread from repo to reserves, credit and rates, then prices. Select a stage for details.',
    'Repo: SOFR minus IORB, 5-observation median (collateral and dealer pressure). Interbank: EFFR minus IORB (reserve scarcity). Tail: SOFR 99th percentile minus the SOFR median, 5-observation median (how far the most expensive repo trades sit above the typical trade). Each spread is ranked against its trailing five years of daily data, using at least one year, with ties counted at their mid-rank so long flat periods sit near 50. IOER is used before IORB started on 2021-07-29. The index is the mean of the available ranks, with at least two required. Bands: below 60 normal, 60 to 80 watch, 80 to 95 elevated, 95 or more stress. In the backtest the index reached 100 in September 2019, 97 in March 2020 and 90 in October to November 2025; it stayed below 40 during the March 2023 bank failures, which were a deposit run rather than a funding-price event. It sits beside stages 1 and 2 and does not change the chain level by itself. Sources: NY Fed SOFR and SOFR percentiles, FRED EFFR, Federal Reserve IORB and IOER.': 'FSI averages the available historical ranks of SOFR−IORB and SOFR p99−median (both 5-observation medians) plus EFFR−IORB: trailing 5 years, at least 1 year, mid-ranks for ties, at least 2 spreads; IOER anchors dates before 2021-07-29. Below 60 = normal, 60–80 = watch, 80–95 = elevated, ≥95 = stress; repo/tail measure collateral pressure, EFFR measures reserve scarcity, and FSI alone does not change the chain level (NY Fed, FRED, Federal Reserve).',
    'Zero/negative is normal/easier. Calendar observations do not create alerts. The strategy overlay leg turns on when the filtered median and the last three non-calendar readings are all ≥ +3bp; the lower-threshold (more sensitive) +2bp / +5bp bands are kept as analytical reference only.': 'Zero/negative means normal/easier; calendar noise cannot alert. Active requires the filtered median and last 3 eligible readings ≥+3bp; +2bp/+5bp are analytical references only.',
    'Reserve balances held by depository institutions at the Federal Reserve, weekly average of daily figures for the week ended Wednesday (H.4.1 Table 1; FRED WRESBAL is the same series).': 'Bank reserves at the Fed: H.4.1 Table 1 weekly daily average through Wednesday, identical to WRESBAL.',
    "The U.S. Treasury's operating cash balance at the Federal Reserve, weekly average of daily figures for the week ended Wednesday (H.4.1 Table 1; FRED WTREGEN is the same series). The Daily Treasury Statement closing balance is used only as an official fallback tail.": 'TGA is Treasury cash at the Fed: H.4.1 Table 1 weekly daily average through Wednesday, identical to WTREGEN. DTS daily close is fallback data only.',
    '. All three moving together is what the strategy overlay treats as resonance. Repo can also price above IORB for reasons unrelated to reserves (Treasury settlement days, dealer balance sheets, a TGA build that drains money funds). The panel below checks the unsecured interbank rate, EFFR, to tell a collateral squeeze from a reserve shortage.': '. All three together confirm strategy resonance. Repo can rise from settlement, dealer constraints or TGA drains on money funds; EFFR below distinguishes collateral pressure from scarce reserves.',
    'SOFR, BGCR and TGCR are repo rates: cash lent overnight against Treasury collateral. They rise when dealers need cash to finance Treasury positions, when Treasury auctions settle, or when the TGA pulls cash out of money funds. EFFR and OBFR are unsecured loans between banks and FHLBs. They rise when banks are short of reserves. Repo can trade above IORB while banks still hold enough reserves; only when EFFR also climbs toward IORB is the shortage in reserves themselves.': 'SOFR/BGCR/TGCR measure Treasury-backed overnight funding; dealer positions, settlements and TGA drains can lift them even with ample reserves. EFFR/OBFR measure unsecured bank/FHLB funding; EFFR rising toward IORB points to reserve scarcity.',
    'Secured on: SOFR - IORB median of the last 5 observations at or above +3 bp. Unsecured on: EFFR - IORB at or above 0 bp, or up 2 bp or more over 20 observations. Both on = broad; secured only = repo/collateral; unsecured only = interbank; neither = calm.': 'Secured on: last-5 SOFR−IORB median ≥+3 bp; unsecured on: EFFR−IORB ≥0 bp or +2 bp over 20 observations. Both = broad; secured only = repo/collateral; unsecured only = interbank; neither = calm.',
    ', not a universal empirical law: +3bp, $2.90T/$2.80T and $0.90T/$1.00T are the operator’s own trigger levels, operator-set heuristic thresholds, not statistically estimated percentiles.': ', using user-set levels (+3bp, $2.90T/$2.80T, $0.90T/$1.00T), not universal laws or estimated percentiles.',
    ', explicitly not a deterministic market-top prediction. A stale or unavailable leg never counts as triggered; the header shows an incomplete-data state instead. The lower-threshold (more sensitive) +2bp / +5bp bands are kept as analytical reference lines: they are this dashboard’s persistence-based statistical bands, while the emphasized +3bp line is the operator’s strategy threshold.': ', not a market-top forecast. Stale/unavailable legs do not count; show incomplete data instead; +2bp/+5bp are persistence-based references, while +3bp is the user strategy line.',
    'Any bank can earn IORB by leaving reserves at the Fed, so EFFR usually sits below IORB. When reserves become scarce, banks bid more for them and EFFR rises toward or above IORB. This is the direct reserve-scarcity gauge; SOFR - IORB is a repo and collateral gauge.': 'EFFR usually sits below IORB; a rise toward or above IORB signals banks bidding for scarce reserves. SOFR−IORB instead measures repo/collateral pressure.',
    'Watch at or above -1 bp or a 20-observation rise of +2 bp or more; elevated at or above 0 bp (EFFR at or above IORB). Uses the IORB anchor, not a percentile, because of the 2025 level shift.': 'Watch: ≥−1 bp or +2 bp over 20 observations; elevated: ≥0 bp (EFFR ≥IORB). Uses IORB, not percentiles, after the 2025 level shift.',
    'Fed funds volume is about $0.1T and dominated by FHLB lending, so it is a thin market. EFFR moved from about -7 bp (2023 to Aug 2025) to about -2 bp by Nov 2025 and has stayed there, so the 3y percentile is near the top without a new rise.': 'Fed funds is thin (~$0.1T, mainly FHLB lending). EFFR−IORB shifted from ~−7 bp (2023–Aug 2025) to ~−2 bp by Nov 2025, so a high 3y rank need not mean new pressure.',
    'Sits between TGCR (tri-party only) and SOFR (all repo). When SOFR rises but BGCR does not, the pressure is in bilateral dealer-cleared repo; when all three rise, cash for Treasury collateral is scarce across platforms.': 'BGCR covers tri-party plus GCF, between TGCR and all-repo SOFR. SOFR alone rising points to bilateral dealer-cleared pressure; all three rising points to scarce cash across platforms.',
    'Normally repo trades below fed funds because the lender holds Treasury collateral. A positive and widening gap means cash against collateral has become more expensive than unsecured bank lending, which isolates collateral and dealer balance-sheet pressure.': 'Repo normally costs less than unsecured fed funds because it has Treasury collateral. A positive, widening gap points to collateral/dealer pressure.',
    'Three official funding indicators in one place: the price of secured overnight funding, the size of the banking system’s reserve buffer, and the Treasury’s cash balance that drains it. These absolute levels are a': 'Three official gauges: repo funding price, bank reserves and Treasury cash that can drain them. Absolute levels are a',
    'observations; month-end, quarter-end, major corporate tax dates and large Treasury settlement dates are flagged as calendar noise and excluded from the filter and from the rule. Why it matters: a positive spread means secured funding trades above the Fed’s administered floor, which points to collateral or balance-sheet pressure. Strategy overlay leg:': 'observations, excluding month/quarter ends, major tax dates and large Treasury settlements. Positive means repo above the Fed reserve rate; strategy trigger:',
    'Reserve balances of depository institutions at Federal Reserve Banks, weekly average of daily figures for the week ended Wednesday (H.4.1 Table 1; identical to FRED WRESBAL). Changes are computed as': 'Bank reserves: H.4.1 Table 1 weekly daily average through Wednesday (= WRESBAL). Changes use',
    'The Treasury’s operating cash balance at the Fed, same weekly basis (H.4.1 Table 1; identical to FRED WTREGEN); the Daily Treasury Statement closing balance is an official fallback tail when the weekly path is stale. Strategy overlay leg:': 'Treasury cash at the Fed: same H.4.1 weekly average (= WTREGEN); DTS daily close is the official fallback when weekly data is stale. Strategy trigger:',
    'Reserves and the TGA are weekly averages released with a lag, so they cannot confirm intraday funding stress. No missing official observation is fabricated, interpolated or forward-filled: a gap stays a gap, a stale leg is labelled stale and excluded from the resonance count, and each leg fails independently so one unavailable series never blanks the other two. The absolute dollar and basis-point levels are regime-dependent — they are the operator’s chosen strategy thresholds, not an estimated statistical law.': 'Reserves/TGA are lagged weekly averages, not intraday stress confirmation; missing values stay missing, stale legs never count, and each source fails independently. Dollar/bp thresholds are user-set and regime-dependent, not statistical laws.',
    'Net liquidity is Fed assets minus the Treasury General Account (TGA) minus overnight reverse repo (ON RRP). The bars split each week’s change into those three items, so a drain can be traced to a TGA build, balance-sheet runoff or cash returning to ON RRP. Compare windows with the same end date: a 4-week change can flip sign when one large week enters or leaves the window.': 'Net liquidity = Fed assets − TGA − ON RRP; bars show each weekly contribution (asset runoff/TGA growth drain cash; ON RRP declines release it). Compare the same end date: one large week entering/leaving can reverse a 4-week change.',
    'Fed total assets minus the Treasury General Account minus overnight reverse repo, on common H.4.1 Wednesdays, in $ trillions. Weekly contributions: +change in Fed assets, -change in TGA, -change in ON RRP.': 'Fed assets − TGA − ON RRP, common H.4.1 Wednesdays, $T. Weekly contributions: +assets change −TGA change −ON RRP change.',
    'Shows which balance-sheet item moved cash in or out of the private system this week. A TGA build or a shrinking balance sheet drains reserves and money-fund cash; a falling ON RRP releases cash.': 'TGA growth or Fed runoff drains private cash; falling ON RRP releases it. Bars identify the weekly driver.',
    'Window and end date matter: a 4-week change ending this Wednesday and one ending last Wednesday can differ in sign when a large weekly swing enters or leaves the window. Uses H.4.1 Wednesday TGA, which differs from the daily Treasury statement figure. Same definition as the LPI net-liquidity factor, shown here as a level and flow; it does not add a second LPI input.': 'A large week entering/leaving can reverse the 4-week change; compare matching end dates. Uses H.4.1 Wednesday TGA, not DTS daily cash; this is the LPI factor shown as level/flow, not a second input.',
    'ICE BofA option-adjusted spreads by rating, the CCC minus BB quality spread, and official financial conditions indexes. States compare each series with its own history and its 20-day change.': 'ICE BofA OAS by rating, CCC−BB and official financial conditions indexes. States use each series’ history and 20-day change.',
    'Removes the part of spread moves shared by all corporate credit (rates volatility, broad risk appetite) and keeps the extra price of default risk. It widens when investors separate weak issuers from strong ones.': 'CCC−BB strips out shared credit-market moves to highlight weaker issuers’ extra risk premium. Widening means investors are separating weak from strong borrowers.',
    'Read together with the LPI duration supply factor: issuance pressure and term premium usually move together. Term premium is a model estimate. Reference lines are operator references, not statistical thresholds.': 'Read with LPI duration supply: issuance pressure and term premium often move together. Term premium is modelled; reference lines are user-set, not statistical thresholds.',
    'Bond volatility raises the haircut and VaR cost of holding Treasuries, which shrinks dealer and leveraged balance sheets. It is a realized cousin of the MOVE index, built from free FRED data.': 'Higher bond volatility raises haircuts and VaR costs, reducing dealer/leveraged capacity. This free-FRED realized measure is a MOVE comparison, not implied volatility.',
    'Money funds choose between bills and repo. When heavy bill supply pushes bill yields above repo, cash moves out of repo and ON RRP into bills, which can lift repo rates. A positive gap is a supply signal for the front end.': 'Bill yields above repo can draw money-fund cash from repo/ON RRP into bills and lift repo rates. A positive gap signals front-end supply pressure.',
    'Proxy = mean over 2y/5y/10y of [pctile(Asset-Mgr net long) + pctile(Lev-Fund net short)] / 2, measuring how extreme the AM-long / LF-short configuration is vs its own history. Not added to the 4-factor LPI composite (a 5-factor variant is a future option).': 'Basis proxy = mean across 2y/5y/10y of [asset-manager net-long rank + leveraged-fund net-short rank] / 2, versus own history. It is positioning, not measured basis exposure; excluded from the 4-factor LPI (5-factor variant only a future option).',
    'Cboe official VIX, VIX3M and (optional) VIX9D closes, with FRED VIXCLS and VXVCLS as a fallback. The curve uses the latest date on which VIX and VIX3M are both available; VIX9D is shown only if it carries the same date.': 'Cboe VIX/VIX3M use their latest common close date; optional VIX9D appears only on that date. FRED VIXCLS/VXVCLS are fallback sources.',
    'Forward windows overlap weekly, which inflates effective N (observations are not independent). Max drawdown uses weekly closes and therefore understates intraweek troughs. Percentiles feeding each week’s LPI are expanding and strictly causal (no look-ahead); forward returns are realized outcomes. Chart CIs are 90% (5th–95th pct) from a circular block bootstrap of the weekly forward-return series within each band (block length = horizon in weeks to respect overlapping-window autocorrelation, 1500 resamples); bands with N<30 are merged upward for the chart and flagged ⚠ in the table.': 'Weekly overlapping windows inflate effective N, and weekly-close drawdowns miss intraweek lows; LPI ranks are causal, returns realized. 90% CIs (5th–95th) use 1500 circular block resamples, block = horizon in weeks; N<30 bands merge upward in the chart and carry ⚠ in the table.',
    "Daily SOFR minus the Fed's Interest on Reserve Balances, in basis points. Emphasized line is a 5-observation median of non-calendar readings.": 'Daily SOFR−IORB, bp; bold line = last 5 non-calendar observations’ median.',
    'Positive readings mean secured overnight funding trades above the administered reserve rate, which can indicate scarcity or balance-sheet pressure.': 'Positive = repo above the reserve rate, suggesting scarcity or balance-sheet pressure.',
    'Month/quarter ends, major corporate tax dates, and large Treasury settlement dates are marked as calendar noise; it is a confirmation signal, not a market-top predictor.': 'Month/quarter ends, major tax dates and large Treasury settlements are calendar noise. Confirms stress, not market tops.',
    "Reserves are the banking system's settlement buffer. A thinner buffer makes secured overnight funding more likely to trade above the administered reserve rate.": 'Reserves are banks’ settlement buffer; less buffer can push repo above the reserve rate.',
    'Weekly averages lag intraday conditions; no missing week is interpolated or forward-filled. Reserves/GDP remains the separate normalized structural metric.': 'Weekly averages lag intraday stress; no interpolation or forward-fill. Reserves/GDP remains a separate structural gauge.',
    "Rebuilding the TGA moves cash from the banking system to the Treasury's account at the Fed, which drains reserves one-for-one, all else equal.": 'All else equal, a TGA rebuild transfers bank cash to Treasury at the Fed and drains reserves one-for-one.',
    'Bill-settlement timing makes the balance lumpy; a weekly average smooths but also lags. Missing weeks stay missing rather than being carried forward.': 'Bill settlements make TGA lumpy; weekly averages smooth and lag. Missing weeks stay missing.',
    'Backstop usage shows where private funding markets failed to clear and borrowers went to the central bank.': 'Backstop use signals borrowers turning to the central bank when private funding does not clear.',
    'Floors are operator-set heuristics (decision D3), not empirical laws. Small residual balances can sit below the floor without meaning.': 'Floors are user-set heuristics (D3), not empirical laws; tiny residual balances may be noise.',
    'Cash that foreign official accounts park at the Fed overnight. It is a Fed liability, not emergency liquidity.': 'Foreign official overnight cash at the Fed: a liability, not emergency lending.',
    'A fast drop can mean foreign official holders moved cash into other uses, so it is tracked for change rather than level.': 'A fast fall may mean foreign officials redeployed cash; watch changes, not levels.',
    'The unsecured overnight rate banks pay each other for reserves, minus the interest the Fed pays on reserves (IORB), in basis points.': 'Unsecured bank overnight rate −IORB, bp: the reserve-scarcity gauge.',
    'Broad general collateral repo rate (tri-party plus GCF, excluding bilateral) minus IORB, in basis points. Published by the NY Fed.': 'BGCR−IORB, bp: NY Fed tri-party + GCF, excluding bilateral repo.',
    'Not calendar-filtered: month-end and Treasury settlement dates print higher. Context only, outside the funding resonance count.': 'No calendar filter: month-end/settlements can lift it. Context only; excluded from resonance.',
    'Tri-party repo has no bilateral dealer-balance-sheet noise, so a persistent premium to IORB points to collateral-financing pressure rather than sponsored-repo mix.': 'A persistent TGCR premium to IORB points to collateral financing, without bilateral dealer-mix noise.',
    'Measures how far the most expensive overnight repo trades sit above the typical trade. It reflects the dispersion of rates paid by balance-sheet-constrained borrowers.': 'Tail repo cost above typical trades: wider = more rate dispersion for constrained borrowers.',
    'Falling volume with a rising rate means fewer trades are clearing at higher prices. Rising volume with a stable rate is normal month-start rollover.': 'Less volume + higher rates = costlier clearing; more volume + steady rates can be normal month-start rollover.',
    'Reserve management purchases add bills to keep reserves ample. The weekly change shows the pace of that support.': 'RMP adds bills to maintain ample reserves; weekly change shows the pace.',
    'Includes reinvestment of maturing securities into bills, so not every increase is a net purchase.': 'Includes reinvestment into bills; increases are not all net purchases.',
    'Securities the Fed holds in custody for foreign official and international accounts. Weekly Wednesday level, shown in $ trillions.': 'Fed custody for foreign official/international accounts: weekly Wednesday level, $T.',
    'Changes in foreign official custody holdings show whether foreign holders are adding or reducing U.S. Treasury exposure held at the Fed.': 'Custody changes show foreign officials adding/reducing U.S. Treasury exposure at the Fed.',
    'The full US high-yield index: the headline price of junk-bond credit risk. ICE BofA OAS, in basis points.': 'US high-yield credit risk: ICE BofA OAS, bp.',
    'Credit spreads price default and liquidity risk. A widening that starts in the weakest rating bucket tends to precede a broad move.': 'Spreads price default/liquidity risk; weakest ratings widening first can precede broader stress.',
    'Index-level OAS is not an AI-issuer credit spread. FRED carries only about 3 years of ICE BofA history, so percentiles use that window.': 'Index OAS does not isolate AI issuers; FRED’s ~3-year ICE BofA history limits the percentile window.',
    'The US investment-grade corporate index: the price of credit risk for high-quality issuers. ICE BofA OAS, in basis points.': 'US investment-grade credit risk: ICE BofA OAS, bp.',
    'The lowest investment-grade rating, one step above high yield and the largest fallen-angel risk pool. ICE BofA OAS, in basis points.': 'Lowest investment-grade rating: one step above high yield, exposed to fallen-angel downgrades. ICE BofA OAS, bp.',
    'The strongest high-yield bucket, the reference for how much safe junk pays over Treasuries. ICE BofA OAS, in basis points.': 'Strongest high-yield rating: premium over Treasuries. ICE BofA OAS, bp.',
    'The middle high-yield bucket, more sensitive to refinancing conditions than BB. ICE BofA OAS, in basis points.': 'Middle high-yield rating, more refinancing-sensitive than BB. ICE BofA OAS, bp.',
    'The weakest rating bucket, the first place stress shows up when investors stop funding weak balance sheets. ICE BofA OAS, in basis points.': 'Weakest ratings: often first to stress when funding retreats. ICE BofA OAS, bp.',
    'Investors pay up to leave CCC credits before they leave BB credits. A rising gap means selectivity is turning into avoidance of weak balance sheets.': 'A rising CCC−BB gap shows investors avoiding weak balance sheets before stronger high-yield issuers.',
    'Reference lines at 5, 8 and 10 pp are operator references from the Weekly Crisis Tracker, not statistical thresholds.': '5/8/10 pp lines are Weekly Crisis Tracker user references, not statistical thresholds.',
    'Weekly index built from many financial-market series. Above 0 means tighter (or more stressed) than the long-run average.': 'Weekly financial-conditions index: above 0 = tighter/more stressed than its long-run average.',
    'An official, model-based cross-check on whether credit, funding and equity conditions are tightening together.': 'Official model cross-check: are credit, funding and equities tightening together?',
    'Weekly, with a publication lag of about 5 days. Sign is objective; the 1.0 elevated line is an operator-set heuristic.': 'Weekly, ~5-day lag; sign reflects relative tightness, but the 1.0 elevated line is user-set.',
    'The long end prices term premium and fiscal supply. A sustained rise tightens financial conditions for every duration-sensitive asset.': 'Long yields price term premium/fiscal supply; sustained rises tighten conditions for duration-sensitive assets.',
    'The 2-year prices the expected path of the policy rate over the next two years. A fall with stocks down points to growth fear; a rise points to inflation or hawkish repricing.': '2Y prices the next 2 years of policy rates. With stocks falling: yields down suggests growth fear; up suggests inflation/hawkish repricing.',
    'Annualized standard deviation of daily yield changes over the last 20 trading days, in basis points per year: std(daily bp change) x sqrt(252).': 'Yield volatility = std(last 20 daily bp changes) × sqrt(252), annualized bp/year.',
    'A 3-month rate against an overnight rate: expected policy cuts within 3 months pull the gap down. DTB3 is quoted on a discount basis, a few bp below the bond-equivalent yield.': '3-month cuts priced in lower the gap to overnight SOFR. Discount-quoted DTB3 is a few bp below bond-equivalent yield.',
    'Model estimate of the extra yield investors require to hold a 10-year Treasury instead of rolling short bills.': 'Modelled extra yield for holding 10Y Treasuries instead of rolling bills.',
    'Term premium is the clearest read on supply and duration-risk compensation, and links directly to the LPI duration supply factor.': 'Term premium tracks supply/duration compensation; read with LPI duration supply.',
    'Bank demand is a marginal buyer of duration. Falling holdings with a rising term premium point to supply that private balance sheets are not absorbing.': 'Banks are marginal duration buyers; falling holdings with rising term premium suggests unabsorbed supply.',
    'Top-10 / Top-5 are observations. Percentile alerts stay disabled until the locally archived series has sufficient history.': 'Top-10/Top-5 are observations only; no percentile alerts until local history is sufficient.',
    'SPY is a practical S&P 500 proxy and the issuer only supplies its current holdings file; history begins with this pipeline.': 'SPY proxies S&P 500; issuer files show current holdings only, so history starts with this pipeline.',
    'Breadth shows whether leadership is broadening or narrowing inside the selected AI supply-chain basket.': 'Breadth shows whether gains spread across or narrow within the selected AI supply chain.',
    'Read 50d / 200d together with semiconductor relative strength; the basket is fixed to limit drift.': 'Read 50d/200d breadth with semiconductor relative strength; a fixed basket limits drift.',
    'The basket is subjective and has survivorship bias; it is not an index or recommendation. SMH is used only as an ETF benchmark.': 'Subjective basket with survivorship bias: not an index/recommendation; SMH is a benchmark only.',
    'A ratio below a declining 200-day average is a transmission/leadership warning, not a directional call.': 'Below a falling 200-day average = weaker leadership/transmission warning, not a price forecast.',
    'ETF composition changes can create structural breaks; the ETF is a benchmark, not a basket constituent.': 'ETF rebalances can break history; the ETF is a benchmark, not a basket member.',
    'A rising ratio means the average stock is beating the index heavyweights, so gains are broadening; a falling ratio means the index depends on a few large names.': 'Rising = average stocks outperform heavyweights, broader gains; falling = dependence on a few large names.',
    'Read the 20-day change and its percentile against 3 years of 20-day moves. Context only: no state is assigned.': '20-day change ranked against 3 years of 20-day moves; context only, no state.',
    'Small caps borrow at floating rates and depend on domestic growth and credit. Underperformance often accompanies tighter funding or credit conditions.': 'Small caps rely on floating-rate debt, domestic growth and credit; lagging can accompany tighter funding.',
    'Tracks whether the crowded mega-cap growth trade is leading or being sold. A sharp fall is de-crowding of the leadership group.': 'Shows mega-cap growth leadership; a sharp ratio drop signals unwinding of that crowded trade.',
    'Heavy volume on a down day shows forced or urgent selling: de-leveraging, margin calls or hedging demand. Heavy volume on an up day after a fall can mark capitulation buying.': 'Down-day volume can reflect forced selling, margin calls or hedging; post-selloff up-day volume can show capitulation buying.',
    "Above 1.5x is heavy, above 2x is rare (top few percent of days). Read it with the day's return. Context only: no state is assigned.": '>1.5x = heavy, >2x = rare (top few percent); read with daily return. Context only, no state.',
    'Exchange-traded volume only (no off-exchange detail); option expiry and index rebalance days inflate volume without stress.': 'Exchange volume only; expiry/rebalance days can inflate it without stress.',
    'Gold falling with equities in a selloff is a sign of cash raising: investors sell what is liquid and in profit to meet margin.': 'Gold and equities falling together may signal liquid/profitable assets sold to meet cash or margin needs.',
    'A fast oil rise is a supply or geopolitical shock that feeds inflation expectations and limits how far the Fed can ease.': 'Fast oil rises can reflect supply/geopolitical shocks, lifting inflation expectations and limiting Fed easing.',
    'Contango is VIX3M above spot; a date mismatch or stale series is unavailable, never ratioed.': 'Contango = VIX3M > VIX; stale or mismatched dates mean unavailable, no ratio.',
    "All three legs are active. This is fragility confirmation under the user's strategy overlay, not a deterministic market-top prediction.": 'All 3 active: strategy-based fragility confirmation, not a deterministic market-top forecast.',
    'One leg is active. Single-leg pressure is common and is not a fragility signal on its own.': '1 active: common single-leg pressure, not a fragility signal alone.',
    'Two legs are active: funding pressure is building. Treat as a fragility warning, not a forecast.': '2 active: funding pressure building; fragility warning, not a forecast.',
    'Secured repo trades above IORB and EFFR is at or rising toward IORB. This is the pattern of scarce reserves.': 'Repo >IORB with EFFR at/rising toward IORB: broad pressure consistent with scarce reserves.',
    'EFFR is at or rising toward IORB while repo is calm. This is unusual; check bank-specific funding and FHLB activity.': 'EFFR at/rising toward IORB with calm repo is unusual; check bank/FHLB funding.',
    'Repo rates trade above IORB while EFFR stays below IORB and is not rising. The pressure sits in collateral and dealer balance sheets (Treasury settlement, TGA build), not in bank reserves.': 'Repo >IORB but EFFR below and not rising: collateral/dealer pressure (settlements, TGA), not scarce bank reserves.',
    'and fixed calendar rules; estimated events follow the usual quarterly refunding pattern and shift if Treasury announces otherwise. Bill settlements (Tuesday and Thursday) are not listed.': 'and fixed rules; refunding estimates follow the usual quarterly pattern unless Treasury changes it. Tuesday/Thursday bill settlements are omitted.',
    'watch when high (pctile >= 80), elevated when high and rising (20-obs change z >= 1). Reference line 5.50% is an operator reference.': 'Watch: rank ≥80; elevated: rank ≥80 and 20-observation change z ≥1. 5.50% is a user reference.',
    'watch when high (pctile >= 80), elevated when high and rising (20-obs change z >= 1). Reference line 2.25% is an operator reference.': 'Watch: rank ≥80; elevated: rank ≥80 and 20-observation change z ≥1. 2.25% is a user reference.',
    'watch when high (pctile >= 80), elevated when high and rising (20-obs change z >= 1). Reference line 1.00% is an operator reference.': 'Watch: rank ≥80; elevated: rank ≥80 and 20-observation change z ≥1. 1.00% is a user reference.',
    'Next stage to watch:': 'Next:',
    'Partial (one indicator on):': 'Partial (1 on):',
    ' with the worst credit state at ': ' · worst credit: ',
    'funding stress index ': 'FSI ',
    'conditions active': 'active',
    'backstops in use': 'backstops used',
    'pressure locus:': 'pressure:',
    'most-extreme equity positioning': 'most extreme equity position',
    'recovery signals:': 'recovery:',
}

COPY_TEMPLATES = (
    ('Recorded at every hourly run since {date}. Unavailable readings do not create a change, so a data outage is not shown as relief. Full history: data/chain-state.json in the repository.', 'Since {date}: changes per hourly run; missing data never implies relief. History: data/chain-state.json.'),
    ('Average of three funding prices, each ranked against its own history since 2018 (no look-ahead). As of {date}; 20-day change {value} points.', 'Mean of 3 funding-price history ranks since 2018, no look-ahead. As of {date}; 20-day change {value} points.'),
    ('The weekly LPI ({value}) and the daily chain ({state}) disagree by two levels or more; the chain uses daily prices and is more current, the LPI describes the slower backdrop.', 'LPI {value} and daily chain {state} differ by ≥2 levels: LPI is the slower backdrop; the daily chain is more current.'),
    ('The funding stress index is {state} ({value}) while the chain reads {chain}: one funding price is far from its history but fewer than two stage indicators are on.', 'FSI {state} ({value}), chain {chain}: a funding-price outlier, but fewer than 2 stage indicators on.'),
    ('Incomplete data: {names} unavailable or stale, so at most {n} of 3 legs can be evaluated.', 'Incomplete: {names} missing/stale; at most {n}/3 legs evaluable.'),
    ('Sources {value}. Status compares each source with its own update cadence. Cached means the live request failed and the last official file was used.', 'Sources {value}. Status follows each source’s cadence; cached = live request failed, last official file used.'),
    ('Stage {n} {kind} moved from {old} to {new} over the week (now {on} of {all} on).', 'Stage {n} {kind}: {old} → {new} this week ({on}/{all} on).'),
    ('Funding cheap at {raw} SOFR — financing tailwind, low carry drag.', 'SOFR {raw}: cheap funding, low carry cost.'),
    ('SOFR {raw} and firming — funding cost creeping into carry trades.', 'SOFR {raw}, rising: carry costs increasing.'),
    ('SOFR {raw} and easing — modest funding relief.', 'SOFR {raw}, falling: modest funding relief.'),
    ('SOFR {raw}, steady — neutral funding backdrop.', 'SOFR {raw}, steady: neutral funding.'),
    ('Expensive funding at {raw} SOFR — carry costly, size leverage smaller.', 'SOFR {raw}: costly funding; limit leverage.'),
    ('Light coupon supply ({raw} 13w) — duration demand easily absorbed.', '13w coupon supply {raw}: light, readily absorbed.'),
    ('Coupon supply building ({raw} 13w) — watch auction/refunding windows.', '13w coupon supply {raw}, rising: watch auctions/refunding.'),
    ('Coupon supply easing ({raw} 13w) — issuance drain receding.', '13w coupon supply {raw}, falling: less issuance drain.'),
    ('Coupon supply steady ({raw} 13w) — issuance pressure balanced.', '13w coupon supply {raw}, steady: balanced pressure.'),
    ('Heavy issuance ({raw} 13w) — refunding waves dominate; keep calendar hedges.', '13w issuance {raw}: heavy refunding; keep event hedges.'),
    ('Ample bank reserves ({raw} net liq) — deep liquidity cushion.', 'Net liquidity {raw}: ample cushion.'),
    ('Net liquidity draining toward {raw} — cushion thinning.', 'Net liquidity {raw}, draining: thinner cushion.'),
    ('Net liquidity rebuilding to {raw} — cushion refilling.', 'Net liquidity {raw}, rebuilding: cushion recovers.'),
    ('Net liquidity steady near {raw} — reserves stable.', 'Net liquidity {raw}, steady.'),
    ('Thin net liquidity ({raw}) — drains bite faster; trim gross into stress windows.', 'Net liquidity {raw}: thin buffer; reduce gross exposure into stress windows.'),
    ('Calm vol regime (VIX {raw}) — gamma dampening, shocks absorbed.', 'VIX {raw}: calm; less volatility amplification.'),
    ('VIX firming to {raw} — vol beginning to amplify moves.', 'VIX {raw}, rising: greater amplification.'),
    ('VIX easing to {raw} — amplification fading.', 'VIX {raw}, falling: less amplification.'),
    ('VIX steady at {raw} — neutral vol amplification.', 'VIX {raw}, steady: neutral amplification.'),
    ('Stressed vol (VIX {raw}) — moves amplify; widen hedges, cut convexity risk.', 'VIX {raw}: stressed; strengthen hedges, limit convexity risk.'),
)


def _literal_pattern(source: str) -> str:
    left = r"(?<![A-Za-z])" if source[0].isascii() and source[0].isalpha() else ""
    right = r"(?![A-Za-z])" if source[-1].isascii() and source[-1].isalpha() else ""
    return left + re.escape(source) + right


_PHRASES = re.compile("|".join(_literal_pattern(s) for s in sorted(COPY_TEXT, key=len, reverse=True)))


def _template_pattern(source: str) -> re.Pattern[str]:
    chunks = re.split(r"(\{[a-z]+\})", source)
    return re.compile("^" + "".join("(?P<" + part[1:-1] + ">.+?)" if part.startswith("{") else re.escape(part)
                                  for part in chunks) + "$", re.S)


_TEMPLATES = tuple((_template_pattern(source), target) for source, target in COPY_TEMPLATES)
_ATTRIBUTES = re.compile(r"""(?P<name>[^\s"'<>/=]+)(?:\s*=\s*(?:"(?P<double>[^"]*)"|'(?P<single>[^']*)'|(?P<bare>[^\s"'=<>`]+)))?""", re.S)
_DISPLAY_ATTRIBUTES = {"title", "aria-label", "alt", "placeholder"}
# 上游单独渲染的中文副标题重复主标题，保留元素但清空副标题文字。
# Upstream Chinese subtitles repeat the main title; retain their elements, clear duplicate text.
_DUPLICATE_CLASSES = {"zh", "sec-zh", "tk-cn", "fx-cmt-cn", "fp-cn"}
_DUPLICATE_TEXT = {
    "资金价格监测:回购与银行间", "全面偏紧:回购与银行间同时承压", "担保回购承压,银行间平稳",
    "银行间承压,回购未承压", "平稳:两个市场都未高于锚",
    "(无确认阶段)", "(早期压力-准备对冲)", "(脆弱度偏高-控制仓位)", "(多阶段确认-防守)", "(数据不足)",
}


def _compact_text(text: str) -> str:
    core = text.strip()
    if not core:
        return text
    if core in _DUPLICATE_TEXT:
        result = ""
    elif core in COPY_TEXT:
        result = COPY_TEXT[core]
    else:
        for pattern, target in _TEMPLATES:
            match = pattern.fullmatch(core)
            if match:
                result = target.format_map(match.groupdict())
                break
        else:
            result = _PHRASES.sub(lambda match: COPY_TEXT[match.group()], core)
    return text[:len(text)-len(text.lstrip())] + result + text[len(text.rstrip()):]


class _CopyEdits(HTMLParser):
    """按源位置补丁，避免重建 HTML / Patch original offsets instead of rebuilding HTML."""

    def __init__(self, source: str):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.lines = [0]
        self.lines.extend(match.end() for match in re.finditer("\n", source))
        self.edits: list[tuple[int, int, str]] = []
        self.pending: int | None = None
        self.raw: str | None = None
        self.elements: list[tuple[str, dict]] = []

    def _source_offset(self) -> int:
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def flush(self, end: int) -> None:
        if self.pending is None:
            return
        start, self.pending = self.pending, None
        original = self.source[start:end]
        decoded = unescape(original)
        attrs = self.elements[-1][1] if self.elements else {}
        duplicate = bool(set((attrs.get("class") or "").split()) & _DUPLICATE_CLASSES)
        protected = any(key == "id" or key.startswith("data-") for key in attrs) or bool(re.search(r"\d", decoded))
        compact = "" if duplicate and not protected and re.search(r"[\u3400-\u9fff]", decoded) else _compact_text(decoded)
        if compact != decoded:
            self.edits.append((start, end, escape(compact, quote=False)))

    def visible_data(self) -> None:
        if not self.raw and self.pending is None:
            self.pending = self._source_offset()

    def handle_data(self, data: str) -> None:
        self.visible_data()

    def handle_entityref(self, name: str) -> None:
        self.visible_data()

    def handle_charref(self, name: str) -> None:
        self.visible_data()

    def start(self, tag: str, attrs, self_closing: bool = False) -> None:
        start = self._source_offset()
        self.flush(start)
        if tag in {"script", "style"}:
            if not self_closing:
                self.raw = tag
            return
        raw_tag = self.get_starttag_text()
        if not self_closing and tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
            self.elements.append((tag, dict(attrs)))
        name_end = re.match(r"<\s*[^\s/>]+", raw_tag).end()
        for match in _ATTRIBUTES.finditer(raw_tag, name_end):
            if match.group("name").lower() not in _DISPLAY_ATTRIBUTES:
                continue
            field = next((key for key in ("double", "single", "bare") if match.group(key) is not None), None)
            if field is None:
                continue
            original = unescape(match.group(field))
            compact = _compact_text(original)
            if compact != original:
                replacement = escape(compact, quote=True)
                if field == "bare":
                    replacement = '"' + replacement + '"'
                self.edits.append((start + match.start(field), start + match.end(field), replacement))

    def handle_starttag(self, tag: str, attrs) -> None:
        self.start(tag, attrs)

    def handle_startendtag(self, tag: str, attrs) -> None:
        self.start(tag, attrs, self_closing=True)

    def handle_endtag(self, tag: str) -> None:
        self.flush(self._source_offset())
        if tag == self.raw:
            self.raw = None
        for index in range(len(self.elements) - 1, -1, -1):
            if self.elements[index][0] == tag:
                del self.elements[index:]
                break

    def handle_comment(self, data: str) -> None:
        self.flush(self._source_offset())

    def handle_decl(self, decl: str) -> None:
        self.flush(self._source_offset())

    def handle_pi(self, data: str) -> None:
        self.flush(self._source_offset())


def compact_dashboard_copy(english_html: str) -> str:
    """精简显示文案，保留结构及新日期/读数 / Compact display copy; retain structure and new dates/readings."""
    parser = _CopyEdits(english_html)
    parser.feed(english_html)
    parser.close()
    parser.flush(len(english_html))
    output = english_html
    for start, end, replacement in reversed(parser.edits):
        output = output[:start] + replacement + output[end:]
    return output
