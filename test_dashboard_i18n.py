"""显示层本地化回归 / Presentation localization regressions."""
import ast
import json
from pathlib import Path
import re
import tempfile
import unittest

from dashboard_i18n import Translator, render_pages, CHART_GUARD, PLOTLY_ASSET


class DashboardI18nTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = Translator()

    def test_new_dates_readings_and_reordered_numbers(self):
        cases = {
            "Last updated: 2027-06-16 10:13 UTC": "最近更新：2027-06-16 10:13 UTC",
            "Top-10 / Top-5 · 98 locally archived daily snapshot(s)": "前 10 / 前 5 大权重 · 本地已归档 98 份日度快照",
            "20d +82 bp · pctile 91 vs 4.8y · change z -2.6": "20 日 +82 bp · 相对 4.8 年历史的分位数 91 · 变化 z 值 -2.6",
            "Wed Jun 16": "6 月 16 日，周三",
            "Fri Aug 20": "8 月 20 日，周五",
            "Sources 65/73": "数据源 65/73",
        }
        for en, zh in cases.items():
            with self.subTest(en=en):
                self.assertEqual(self.t.text(en), zh)

    def test_unseen_improving_worsening_and_missing_states(self):
        cases = [
            ("2027-06-16 10:13: Stage 2 reserve scarcity moved from quiet to confirmed.", ["2027-06-16", "准备金稀缺", "平稳", "已确认"]),
            ("Stage 1 repo strain moved from confirmed to quiet.", ["回购市场压力", "已确认", "平稳"]),
            ("Fragility chain: elevated. Confirmed: stage 2 reserve scarcity.", ["脆弱性传导链", "偏高", "准备金稀缺"]),
            ("Credit and rates: credit spreads unavailable or stale; rates unavailable or stale.", ["信用与利率", "信用利差不可用或陈旧", "利率不可用或陈旧"]),
            ("Crowding: positioning data unavailable this run. Amplifiers: dealer gamma unavailable; crypto funding unavailable; recovery signals: 0/5 de-lever conditions met.", ["持仓数据不可用", "交易商 Gamma 不可用", "资金费率不可用", "0/5", "去杠杆"]),
            ("Coupon supply building ($950B 13w) — watch auction/refunding windows.", ["附息国债供给", "上升", "$950B", "13 周", "拍卖与再融资"]),
            ("Sources 65/73 current · 5 cached · 3 stale", ["数据源", "65/73", "5 缓存", "3 陈旧"]),
            ("Reserve balances unavailable or stale; no current value shown.", ["准备金余额", "不可用或陈旧", "不展示当前值"]),
        ]
        for en, expected in cases:
            result = self.t.text(en)
            with self.subTest(en=en):
                for phrase in expected:
                    self.assertIn(phrase, result)
                self.assertNotRegex(result, r"\b(?:confirmed|quiet|unavailable|stale|conditions|current|Sources|moved|window|stage|Fragility|positioning)\b")

    def test_all_existing_chain_rules_and_locus_branches_are_chinese(self):
        root = Path(__file__).resolve().parent
        tree = ast.parse((root / "fragility_chain.py").read_text())
        rules = [node.args[3].value for node in ast.walk(tree)
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                 and node.func.id == "indicator" and len(node.args) >= 4
                 and isinstance(node.args[3], ast.Constant)]
        for rule in rules:
            translated = self.t.text("On when: " + rule)
            with self.subTest(rule=rule):
                self.assertIn("触发条件", translated)
                self.assertNotRegex(translated.replace("Gamma", ""), r"[a-z]{3,}")
        for filename, name in [("fragility_chain.py", "NEXT_WATCH"), ("fred_monitor.py", "LOCUS")]:
            for node in ast.parse((root / filename).read_text()).body:
                if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
                    entries = ast.literal_eval(node.value)
                    values = entries.values() if name == "NEXT_WATCH" else [v for entry in entries.values() for v in (entry[1], entry[3])]
                    for text in values:
                        with self.subTest(text=text):
                            translated = self.t.text(text)
                            self.assertRegex(translated, r"[\u3400-\u9fff]")
                            self.assertNotRegex(translated.replace("Gamma", ""), r"[a-z]{3,}")

    def test_chinese_is_idempotent(self):
        for en in self.t.catalog:
            if "{" in en:
                continue
            zh = self.t.text(en)
            with self.subTest(en=en[:80]):
                self.assertEqual(self.t.text(zh), zh)

    def test_local_plotly_load_order_alt_output_and_failure_message(self):
        raw = ('<!DOCTYPE html><html lang="en"><head><title>Market Fragility Dashboard</title>'
               '<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script></head><body>'
               '<h1>Market Fragility Dashboard</h1><div class="mfd-chart" id="chart-test"></div>'
               '<script>\n(function(){\nvar T={};})();</script></body></html>')
        with tempfile.TemporaryDirectory() as tmp:
            paths = render_pages(raw, Path(tmp) / "index.html")
            for path in paths:
                page = path.read_text()
                with self.subTest(language=path.name):
                    self.assertNotIn("cdn.plot.ly", page)
                    self.assertLess(page.index("<h1>"), page.index('src="' + PLOTLY_ASSET + '"'))
                    self.assertLess(page.index(PLOTLY_ASSET), page.index('id="mfd-charts"'))
                    self.assertNotIn("<script", page.split("</head>", 1)[0])
                    self.assertIn(CHART_GUARD, page)
            zh = paths[0].read_text()
            self.assertLess(zh.index(PLOTLY_ASSET), zh.index('id="mfd-i18n"'))
            self.assertLess(zh.index('id="mfd-i18n"'), zh.index('id="mfd-charts"'))
            self.assertEqual(self.t.text("Charts unavailable. Snapshot values and explanations remain available."),
                             "图表暂不可用。快照数值与指标解释仍可阅读。")
            root = Path(__file__).resolve().parent
            for asset in ["plotly-2.27.0.min.js", "plotly-2.27.0.LICENSE", "plotly.min.js.LICENSE.txt", "plotly-2.27.0.provenance.json"]:
                self.assertEqual((Path(tmp) / "assets" / asset).read_bytes(), (root / "assets" / asset).read_bytes())
            import hashlib
            proof = json.loads((root / "assets/plotly-2.27.0.provenance.json").read_text())
            self.assertEqual(hashlib.sha256((root / PLOTLY_ASSET).read_bytes()).hexdigest(), proof["sha256"])
            self.assertEqual(proof["version"], "2.27.0")

    def test_presentation_only_and_both_entries(self):
        raw = '<!DOCTYPE html><html lang="en"><head><title>Market Fragility Dashboard</title></head><body><h1>Market Fragility Dashboard</h1><b data-state="watch">WATCH</b><i title="On when: +3 bp or more">94 bp</i><script id="state" type="application/json">{"state":"watch","value":94}</script><script>var state="watch",x=[1,2,null];</script></body></html>'
        with tempfile.TemporaryDirectory() as tmp:
            zh_path, en_path = render_pages(raw, Path(tmp) / "index.html")
            zh, en = zh_path.read_text(), en_path.read_text()
            self.assertRegex(zh, r'<html\b[^>]*\blang="zh-CN"')
            self.assertIn('href="index.en.html"', zh)
            self.assertIn('href="index.html"', en)
            self.assertIn('<h1>Market Fragility Dashboard</h1>', en)
            self.assertIn('data-state="watch"', zh)
            self.assertIn('>94 bp</i>', zh)
            self.assertIn('title="触发条件：至少 +3 bp"', zh)
            for block in re.findall(r'<script\b[^>]*>.*?</script>', raw, re.S):
                self.assertIn(block, zh)
                self.assertIn(block, en)
            self.assertIn('id="mfd-i18n"', zh)
            self.assertNotIn('id="mfd-i18n"', en)


if __name__ == "__main__":
    unittest.main()
