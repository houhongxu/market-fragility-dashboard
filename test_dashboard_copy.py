"""短文案与显示层边界回归 / Compact-copy and presentation-boundary regressions."""
from html import escape
from html.parser import HTMLParser
import re
import unittest

from dashboard_copy import COPY_TEXT, compact_dashboard_copy
from dashboard_i18n import Translator


class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.events = []

    def handle_starttag(self, tag, attrs):
        self.events.append((tag, [(k, v) for k, v in attrs
                                  if k not in {"title", "aria-label", "alt", "placeholder"}]))

    def handle_endtag(self, tag):
        self.events.append(("/" + tag, []))


class DashboardCopyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = Translator()

    def test_machine_content_and_non_display_attributes_stay_exact(self):
        source = "Positive readings mean secured overnight funding trades above the administered reserve rate, which can indicate scarcity or balance-sheet pressure."
        raw = ('<!DOCTYPE html><html><style>/* ' + source + ' */</style><body>'
               '<!-- ' + source + ' --><a id="funding" data-title="' + source + '" '
               'data-state="watch" data-payload="title=overview" href="/source?value=94" '
               'title="' + source + '">' + source + '</a><b>94 bp</b>'
               '<script type="application/json">{"value":94,"text":"' + source + '"}</script>'
               '<script>const label = "' + source + '";</script></body></html>')
        out = compact_dashboard_copy(raw)
        self.assertIn('title="Positive = repo above the reserve rate', out)
        for block in re.findall(r'<(?:script|style)\b[^>]*>.*?</(?:script|style)>|<!--.*?-->', raw, re.S):
            self.assertIn(block, out)
        self.assertIn('data-title="' + source + '"', out)
        self.assertIn('data-payload="title=overview"', out)
        self.assertIn('<b>94 bp</b>', out)
        a, b = Structure(), Structure()
        a.feed(raw)
        b.feed(out)
        self.assertEqual(a.events, b.events)

    def test_entities_and_display_attributes_without_rebuilding_tags(self):
        source = '第四层 · 放大器与触发器 Amplifiers & Triggers'
        raw = "<IMG DATA-id='unchanged' alt='" + escape(source, quote=True) + "'/>"
        out = compact_dashboard_copy(raw)
        self.assertEqual(out, "<IMG DATA-id='unchanged' alt='Layer 4 · Amplifiers and triggers'/>")
        self.assertEqual(compact_dashboard_copy('<b>1 &lt; 3 &amp; 4 &gt; 2</b>'), '<b>1 &lt; 3 &amp; 4 &gt; 2</b>')

    def test_new_dates_and_values_survive_templates(self):
        raw = ('<p>Average of three funding prices, each ranked against its own history since 2018 (no look-ahead). '
               'As of 2031-08-22; 20-day change -17 points.</p>')
        out = compact_dashboard_copy(raw)
        self.assertIn('Mean of 3 funding-price history ranks since 2018, no look-ahead.', out)
        self.assertIn('2031-08-22; 20-day change -17 points.', out)
        translated = self.t.text(re.sub('<[^>]+>', '', out))
        self.assertIn('2031-08-22', translated)
        self.assertIn('-17', translated)
        self.assertNotIn('funding-price', translated)
        changed = compact_dashboard_copy('<p>Coupon supply building ($1,234B 13w) — watch auction/refunding windows.</p>')
        self.assertIn('13w coupon supply $1,234B, rising', changed)
        self.assertIn('13 周附息国债供给 $1,234B 上升', self.t.text(changed[3:-4]))

    def test_critical_definitions_thresholds_and_limits_remain(self):
        def value(prefix):
            return next(short for source, short in COPY_TEXT.items() if source.startswith(prefix))
        fsi = value('Repo: SOFR minus IORB, 5-observation')
        for token in ['SOFR−IORB', 'EFFR−IORB', 'p99', '5-observation', '5 years', '1 year', 'mid-ranks', '2 spreads', '2021-07-29', '60', '80', '95', 'does not change the chain']:
            self.assertIn(token, fsi)
        rule = value('Zero/negative is normal/easier.')
        for token in ['last 3', '≥+3bp', '+2bp/+5bp', 'calendar noise cannot alert']:
            self.assertIn(token, rule)
        reserves = value('Reserves and the TGA are weekly')
        for token in ['weekly', 'not intraday', 'missing', 'stale legs never count', 'independently', 'user-set', 'not statistical']:
            self.assertIn(token, reserves)
        tail = value('Forward windows overlap weekly')
        for token in ['overlapping', 'intraweek', '90%', '5th–95th', '1500', 'N<30', '⚠']:
            self.assertIn(token, tail)
        self.assertNotRegex(self.t.text(tail), r'overlapping|intraweek|resamples')

    def test_single_language_headings_remove_only_redundant_text(self):
        raw = ('<h2>Overview 总览</h2><span class="stage-title">Backdrop<span class="zh">背景</span></span>'
               '<div class="cb-why">Elevated fragility: size moderately and keep hedges on. <span>(脆弱度偏高-控制仓位)</span></div>'
               '<span class="sec-zh">资金与流动性</span><b data-status="watch">0/3</b>')
        out = compact_dashboard_copy(raw)
        self.assertIn('<h2>Overview</h2>', out)
        self.assertIn('Backdrop<span class="zh"></span>', out)
        self.assertIn('<span class="sec-zh"></span>', out)
        self.assertIn('<b data-status="watch">0/3</b>', out)
        self.assertNotRegex(out, r'[\u3400-\u9fff]')
        self.assertEqual(self.t.text('Market Fragility Dashboard'), '市场脆弱性看板')
        independent = '<span class="zh" id="independent">独立消息</span><span class="zh">已触发 2 项</span>'
        self.assertEqual(compact_dashboard_copy(independent), independent)

    def test_new_core_summary_values_and_states_are_natural_chinese(self):
        raw = ('Credit and rates: HY OAS 488 bp, CCC minus BB 12.63 pp (20d -27 bp) with the worst credit state at elevated; '
               '30Y 4.81% and 10Y term premium 1.23% (stress).')
        short = compact_dashboard_copy('<p>' + raw + '</p>')[3:-4]
        zh = self.t.text(short)
        for token in ['488 bp', '12.63 个百分点', '-27 bp', '4.81%', '1.23%', '信用最差状态', '期限溢价']:
            self.assertIn(token, zh)
        self.assertNotRegex(zh, r'worst credit|term premium|30Y|[;,]')
        raw = ('Crowding: basis-trade proxy 83 (elevated AM-long / LF-short configuration); most-extreme equity positioning '
               'Nasdaq-100 at 27th pctile (z -1.4). Amplifiers: dealer gamma positive / dampening via SPY GEX (homebrew, '
               'flip +2.7% vs spot); VIX term structure in backwardation; crypto funding negative or zero; recovery signals: 2/4 de-lever conditions met.')
        short = compact_dashboard_copy('<p>' + raw + '</p>')[3:-4]
        zh = self.t.text(short)
        for token in ['83', '27', '-1.4', '+2.7%', '2/4', '倒挂', '净多', '修复']:
            self.assertIn(token, zh)
        self.assertNotRegex(zh, r'27th|via|positioning|configuration|[;,]')

    def test_next_trigger_and_missing_conditions_remain_chinese(self):
        text = ('Why: stage 2 confirmed (hard trigger: EFFR at or above IORB). '
                'Next stage to watch: stage 3 transmission. Trigger: two of HY OAS, HY - IG, CCC - BB or the dollar with a 20-day change z of 1.5 or more.')
        out = compact_dashboard_copy('<p>' + text + '</p>')[3:-4]
        zh = self.t.text(out)
        self.assertIn('触发条件', zh)
        self.assertIn('硬触发', zh)
        self.assertNotIn('Trigger:', zh)
        reason = ('Why: stage 1 confirmed; stage 2 confirmed (hard trigger: SRF above $1B and its p95). '
                  'Next: stage 3 transmission. Trigger: two of HY OAS, HY - IG, CCC - BB or the dollar with a 20-day change z of 1.5 or more.')
        self.assertNotRegex(self.t.text(reason), r'\b(?:above|its|Trigger)\b')
        text = 'Incomplete data: bank reserves unavailable or stale, so at most 2 of 3 legs can be evaluated.'
        short = compact_dashboard_copy('<p>' + text + '</p>')[3:-4]
        self.assertIn('最多可评估 2/3 项', self.t.text(short))

    def test_compaction_is_idempotent_and_unknown_copy_is_untouched(self):
        for source in COPY_TEXT:
            with self.subTest(source=source[:65]):
                once = compact_dashboard_copy('<p>' + escape(source) + '</p>')
                self.assertEqual(compact_dashboard_copy(once), once)
        unknown = '<div data-value="123">Unfamiliar future source, 2029-04-05: +17 bp.</div>'
        self.assertEqual(compact_dashboard_copy(unknown), unknown)


if __name__ == '__main__':
    unittest.main()
