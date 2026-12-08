"""紧凑布局结构回归 / Compact layout structure regression."""
from pathlib import Path
import re
import tempfile
import unittest

from dashboard_layout import Document, compact_dashboard_layout
from dashboard_i18n import render_pages, Translator

SECTIONS = ['lpi', 'funding', 'fedbs', 'credit', 'rates', 'crowding', 'amplifiers', 'recovery', 'calendar', 'methods']
STAGES = [('backdrop', 'Backdrop', 'confirmed', 'sec-lpi'), ('repo', 'Repo strain', 'partial', 'sofr-hero'),
          ('reserves', 'Reserve scarcity', 'confirmed', 'sec-funding'), ('transmission', 'Transmission', 'quiet', 'sec-credit'),
          ('amplification', 'Amplification', 'na', 'sec-amplifiers')]


def fixture(missing_sofr=False, stale=False):
    stages = []
    for i, (key, name, state, target) in enumerate(STAGES):
        badge = {'confirmed': 'CONFIRMED', 'partial': 'PARTIAL', 'quiet': 'QUIET', 'na': 'NO DATA'}[state]
        hard = '<span class="stage-n">hard trigger: EFFR at or above IORB</span>' if i == 2 else ''
        stages.append(f'<a class="stage cs-{state}" data-testid="stage-{key}" data-status="{state}" href="#{target}"><div class="stage-top"><span class="stage-num">{i}</span><span class="stage-title">{name}</span></div><div class="stage-q">Question {i}</div><div class="stage-st"><span class="mc-badge cs-{state}">{badge}</span><span class="stage-n">1 of 3 on</span>{hard}</div><ul class="stage-inds"><li><span>EFFR - IORB</span><b>+{i} bp</b></li></ul></a>')
    stamp = ' (stale)' if stale else ''
    hero = '<div class="mod-note">SOFR minus IORB is unavailable or stale this run; no current value is shown.</div>' if missing_sofr else '<div id="chart-sofr-hero"></div>'
    deep = ''.join(f'<details class="sec" id="sec-{name}" open data-mobile="closed"><summary class="sec-sum">{name}</summary><div class="sec-body"><div id="chart-{name}" class="mfd-chart"></div></div></details>' for name in SECTIONS)
    return ('<!DOCTYPE html><html lang="en"><head><title>Market Fragility Dashboard</title></head><body>'
            '<div class="header"><div class="header-left"><h1>Market Fragility Dashboard</h1><p>Four layers: backdrop, market conditions, crowding and amplifiers.</p></div><div class="header-right"><div class="timestamp">Last updated: 2027-06-16 10:13 UTC</div><a class="health-chip warn" href="#sec-methods">Sources 65/73 current · 5 cached · 3 stale</a></div></div>'
            '<nav class="sec-nav"><a href="#sec-credit" data-target="sec-credit">Credit</a></nav><div class="overview" id="overview"><h2>Overview<span>Long overview explanation</span></h2>'
            '<div class="chain-banner st-watch" data-testid="chain-level"><div class="cb-lvl"><span class="cb-k">Chain level</span><b>WATCH</b></div><div class="cb-body"><div class="cb-why">Early-stage pressure<span>Short stance tag</span></div><div class="cb-next">Why: EFFR at or above IORB</div><div class="cb-note" data-testid="chain-note">Daily chain and weekly backdrop disagree</div></div></div>'
            '<div class="chain-grid" data-testid="chain">' + ''.join(stages) + '</div>'
            '<div class="fsi-card st-watch" data-testid="fsi"><div class="fsi-head"><div><div class="fsi-title">Funding stress index<span>daily, 0 to 100</span></div>'
            f'<div class="fsi-sub">Mean of 3 funding-price history ranks since 2018, no look-ahead. As of 2027-06-16{stamp}; 20-day change -8 points.</div></div><div class="fsi-val"><b>77</b></div></div>'
            '<div class="mod-ranges" data-sec="chain"><button data-range="3Y">3Y</button></div><div class="mfd-chart" id="chart-fsi" data-testid="chart-fsi"></div><div class="fsi-comps"><div class="fsi-comp">Repo<b>+9 bp</b></div></div><details class="metric-details"><summary>About this indicator</summary><div>Original method content</div></details></div>'
            '<div class="chain-log" data-testid="chain-log"><ul><li>Original stage change</li></ul></div></div>'
            '<div class="sofr-hero" id="sofr-hero">' + hero + '</div><div class="what-changed" data-testid="what-changed">Original weekly changes</div><div class="takeaway"><div class="takeaway-body">Original detailed assessment</div></div>'
            '<div class="layer-header">Layer 1<span>Original weekly context</span><span class="tf">weeks</span></div>' + deep +
            '<script id="state" type="application/json">{"value":77,"state":"watch","dates":["2027-06-16"]}</script><script id="mfd-charts">var chartValues=[77,null,94];</script></body></html>')


def ancestors(node):
    result = []
    while node.parent:
        node = node.parent
        result.append(node)
    return result


class DashboardLayoutTests(unittest.TestCase):
    def setUp(self):
        self.source = fixture()
        self.output = compact_dashboard_layout(self.source)
        self.root = Document(self.output).root

    def test_all_ids_values_and_original_scripts_preserved(self):
        original = Document(self.source).root
        old_ids = [node.get('id') for node in original.descendants() if node.get('id')]
        new_ids = [node.get('id') for node in self.root.descendants() if node.get('id')]
        self.assertTrue(set(old_ids) <= set(new_ids))
        self.assertEqual(len(new_ids), len(set(new_ids)))
        for script in re.findall(r'<script\b[^>]*>.*?</script>', self.source, re.S):
            self.assertTrue(script in self.output, 'Original data/initialization script must stay exact')
        for value in ['>77</b>', '>+9 bp</b>', '>+4 bp</b>']:
            self.assertTrue(value in self.output, value)
        self.assertEqual(compact_dashboard_layout(self.output), self.output)

    def test_five_readable_status_links_and_separate_evidence(self):
        strip = self.root.by_class('layout-stage-strip')
        links = [n for n in strip.children if getattr(n, 'tag', '') == 'a']
        self.assertEqual(len(links), 5)
        detail = self.root.by_id('chain-details')
        self.assertEqual(len([n for n in detail.descendants() if n.has_class('stage-inds')]), 5)
        self.assertTrue('hard trigger' in detail.text())
        for link, (key, _, state, target) in zip(links, STAGES):
            self.assertEqual(link.get('data-testid'), 'stage-' + key)
            self.assertEqual(link.get('data-target'), target)
            self.assertEqual(link.get('data-status'), state)
            self.assertIsNotNone(link.by_class('mc-badge'))
            self.assertIsNone(link.by_class('stage-inds'))
            self.assertFalse(any(n.tag == 'details' for n in link.descendants()))
            self.assertFalse('1 of 3 on' in link.text())
        self.assertTrue('NO DATA' in links[-1].text())
        self.assertFalse(any(n.tag == 'a' for n in ancestors(detail)))

    def test_fsi_visible_before_disclosures_and_critical_notes_retained(self):
        fsi = self.root.by_id('chart-fsi')
        self.assertFalse(any(n.tag == 'details' for n in ancestors(fsi)))
        self.assertTrue(any(n.tag == 'details' for n in ancestors(self.root.by_class('fsi-comps'))))
        self.assertTrue('As of 2027-06-16' in self.root.by_class('fsi-sub').text())
        self.assertFalse('Mean of' in self.root.by_class('fsi-sub').text())
        self.assertFalse(any(n.tag == 'details' for n in ancestors(self.root.by_class('cb-note'))))
        self.assertLess(self.output.index('id="chart-fsi"'), self.output.index('id="chain-details"'))
        self.assertLess(self.output.index('id="chart-fsi"'), self.output.index('id="recent-changes"'))
        self.assertTrue(self.root.by_id('sofr-hero') in list(self.root.by_id('sec-funding').descendants()))

    def test_ten_sections_closed_and_history_assessment_natively_disclosed(self):
        sections = [n for n in self.root.descendants() if n.tag == 'details' and n.has_class('sec')]
        self.assertEqual(len(sections), 10)
        for section in sections:
            self.assertFalse(any(k == 'open' for k, _ in section.attrs))
        for name in ['chain-details', 'recent-changes', 'assessment-details']:
            node = self.root.by_id(name)
            self.assertEqual(node.tag, 'details')
            self.assertEqual(next(n for n in node.children if hasattr(n, 'tag')).tag, 'summary')
            self.assertFalse(any(k == 'open' for k, _ in node.attrs))
        self.assertTrue(self.root.by_class('chain-log') in list(self.root.by_id('recent-changes').descendants()))
        self.assertTrue(self.root.by_class('what-changed') in list(self.root.by_id('recent-changes').descendants()))
        self.assertTrue(self.root.by_class('takeaway') in list(self.root.by_id('assessment-details').descendants()))

    def test_missing_source_and_stale_date_stay_visible(self):
        root = Document(compact_dashboard_layout(fixture(missing_sofr=True, stale=True))).root
        alert = root.by_class('layout-alert')
        self.assertIsNotNone(alert)
        self.assertFalse(any(n.tag == 'details' for n in ancestors(alert)))
        self.assertTrue('(stale)' in root.by_class('fsi-sub').text())

    def test_new_fsi_metadata_dates_signs_and_missing_change(self):
        translator = Translator()
        for value in ['+12.5 points', '-31 points', 'n/a', 'unavailable']:
            text = translator.text('As of 2031-03-10 (stale); 20-day change ' + value + '.')
            with self.subTest(value=value):
                self.assertTrue('2031-03-10' in text and '陈旧' in text and '20 日变化' in text)
                self.assertFalse('day change' in text or 'stale' in text or 'unavailable' in text)
                if value[0] in '+-': self.assertTrue(value.split()[0] in text)

    def test_common_bilingual_render_keeps_metadata_and_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = render_pages(fixture(stale=True), Path(tmp) / 'index.html')
            zh, en = [path.read_text() for path in paths]
            sub = Document(zh).root.by_class('fsi-sub').text()
            self.assertTrue('2027-06-16' in sub and '陈旧' in sub and '-8' in sub)
            self.assertFalse('day change' in sub)
            self.assertTrue('阶段指标与触发依据' in zh and 'FSI 分项与计算方法' in zh)
            self.assertTrue('Stage indicators and triggers' in en)
            for page in [zh, en]:
                self.assertTrue('class="language-control"' in page and 'data-theme="light"' in page)
                self.assertEqual(page.count('id="mfd-layout-runtime"'), 1)
                self.assertLess(page.index('id="mfd-charts"'), page.index('id="mfd-layout-runtime"'))


if __name__ == '__main__': unittest.main()
