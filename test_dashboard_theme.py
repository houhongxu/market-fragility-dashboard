"""浅色主题与语言控件验收 / Light-theme and language-control acceptance."""
from html.parser import HTMLParser
from pathlib import Path
import re
import tempfile
import unittest
from dashboard_i18n import render_pages
from dashboard_theme import PALETTE, SEMANTIC, apply_light_theme, language_control, map_color


def contrast(a, b):
    def luminance(value):
        channels = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        channels = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in channels]
        return sum(c * w for c, w in zip(channels, [.2126, .7152, .0722]))
    light, dark = sorted([luminance(a), luminance(b)], reverse=True)
    return (light + .05) / (dark + .05)


class LanguageLinks(HTMLParser):
    def __init__(self):
        super().__init__(); self.in_control = False; self.links = []; self.controls = 0
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'nav' and attrs.get('class') == 'language-control':
            self.in_control = True; self.controls += 1; self.label = attrs.get('aria-label')
        if self.in_control and tag == 'a':
            self.links.append(attrs)
    def handle_endtag(self, tag):
        if tag == 'nav': self.in_control = False


FIXTURE = """<!DOCTYPE html><html lang="en"><head><style>
body{background:#0d0f14;color:#e2e8f0}.card{background:#141720;border:1px solid #2d3748;color:#94a3b8}
.state{color:#f97316;background:#f9731666}.active{background:#6366f1;color:#fff}
</style></head><body><div class="header"><div class="header-left"><h1>Market Fragility Dashboard</h1></div><div class="header-right"><div class="timestamp">UTC</div></div></div>
<div class="card" data-state="watch" style="background:#141720;color:#cbd5e1">94 bp</div>
<svg viewBox="0 0 80 20"><polyline stroke="#10b981" fill="none" points="0,10 80,0"/></svg>
<script type="application/json" id="state">{"value":94,"color":"#10b981","state":"normal"}</script>
<script id="mfd-charts">var chartData={x:[1,2],y:[94,null],line:{color:"#ef4444"}};</script></body></html>"""


class DashboardThemeTests(unittest.TestCase):
    def test_semantic_colors_and_small_text_contrast(self):
        cases = [(PALETTE['text'], PALETTE['surface']), (PALETTE['muted'], PALETTE['surface']),
                 (PALETTE['faint'], PALETTE['surface']), (PALETTE['normal'], '#ecfdf5'),
                 (PALETTE['watch'], '#fffbeb'), (PALETTE['elevated'], '#fff7ed'),
                 (PALETTE['stress'], '#fef2f2'), ('#ffffff', PALETTE['accent'])]
        for foreground, background in cases:
            with self.subTest(foreground=foreground): self.assertGreaterEqual(contrast(foreground, background), 4.5)
        for legacy, name in [('#10b981', 'normal'), ('#f59e0b', 'watch'), ('#f97316', 'elevated'), ('#ef4444', 'stress')]:
            self.assertEqual(SEMANTIC[legacy], PALETTE[name])
        self.assertEqual(len({PALETTE[s] for s in ('normal', 'watch', 'elevated', 'stress')}), 4)

    def test_static_css_inline_svg_and_data_preservation(self):
        output = apply_light_theme(FIXTURE)
        for text in ['data-theme="light"', 'body{background:#f3f6fa;color:#172033}',
                     'background:#ffffff;border:1px solid #d7e0eb;color:#475569',
                     'style="background:#ffffff;color:#334155"', 'stroke="#047857"',
                     'viewBox="0 0 80 20"', 'data-state="watch"', '>94 bp</div>',
                     '.language-option:focus-visible', '@media(max-width:640px)', 'prefers-reduced-motion']:
            self.assertTrue(text in output, text)
        for script in re.findall(r'<script\b[^>]*>.*?</script>', FIXTURE, re.S):
            self.assertTrue(script in output, 'Original script/state block retained')
        self.assertLess(output.index('id="mfd-theme-runtime"'), output.index('id="mfd-charts"'))
        self.assertEqual(map_color('#0d0f14', 'color'), PALETTE['text'])
        self.assertEqual(map_color('#0d0f14', 'background'), PALETTE['background'])

    def test_static_native_language_links_and_header_location(self):
        for current in ['zh-CN', 'en']:
            output = language_control(FIXTURE, 'index.html', 'index.en.html', current)
            parser = LanguageLinks(); parser.feed(output)
            with self.subTest(current=current):
                self.assertEqual(parser.controls, 1); self.assertTrue(parser.label)
                self.assertEqual([link['href'] for link in parser.links], ['index.html', 'index.en.html'])
                self.assertEqual([link['hreflang'] for link in parser.links], ['zh-CN', 'en'])
                self.assertEqual([link['lang'] for link in parser.links if link.get('aria-current') == 'page'], [current])
                self.assertTrue(all('onclick' not in link and 'tabindex' not in link for link in parser.links))
                self.assertLess(output.index('class="header-right"'), output.index('class="language-control"'))
                self.assertLess(output.index('class="language-control"'), output.index('class="timestamp"'))
                self.assertTrue(re.search(r'>中文</a>.*>\|</span>.*>English</a>', output))

    def test_theme_and_control_idempotence(self):
        themed = apply_light_theme(FIXTURE)
        self.assertTrue(apply_light_theme(themed) == themed, 'Repeated theme application stays byte-identical')
        page = language_control(themed, 'index.html', 'index.en.html', 'zh-CN')
        self.assertTrue(language_control(page, 'index.html', 'index.en.html', 'zh-CN') == page)
        old = '<a class="language-switch" href="old.html">English</a>' + page
        result = language_control(old, 'index.html', 'index.en.html', 'en')
        self.assertFalse('class="language-switch"' in result)
        self.assertEqual(result.count('class="language-control"'), 1)

    def test_both_rendered_pages_repeated_english_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'index.html'; first_paths = render_pages(FIXTURE, output)
            first = [path.read_text() for path in first_paths]
            for page in first:
                self.assertTrue('data-theme="light"' in page)
                self.assertEqual(page.count('id="mfd-theme"'), 1)
                self.assertEqual(page.count('id="mfd-theme-runtime"'), 1)
                self.assertEqual(page.count('class="language-control"'), 1)
                self.assertFalse('class="language-switch"' in page)
            second = [path.read_text() for path in render_pages(first[1], output)]
            self.assertTrue(second == first, 'Repeated English input preserves both outputs')
            self.assertLess(first[0].index('id="mfd-theme-runtime"'), first[0].index('id="mfd-i18n"'))
            self.assertLess(first[0].index('id="mfd-i18n"'), first[0].index('id="mfd-charts"'))


if __name__ == '__main__': unittest.main()
