"""统一浅色主题与语言控件 / Shared light theme and language control.

主题仅改变显示颜色与导航，不改变行情数据。
Theme presentation and navigation only; preserve market data.
"""
from __future__ import annotations

from html import escape
from html.parser import HTMLParser
import json
import re

PALETTE = {
    "background": "#f3f6fa", "surface": "#ffffff", "subtle": "#f8fafc",
    "border": "#d7e0eb", "grid": "#e3e9f1", "text": "#172033",
    "muted": "#475569", "faint": "#5b6b80", "accent": "#1d4ed8",
    "normal": "#047857", "watch": "#92400e", "elevated": "#c2410c",
    "stress": "#b91c1c", "na": "#52647a",
}
SEMANTIC = {
    "#10b981": PALETTE["normal"], "#34d399": PALETTE["normal"],
    "#f59e0b": PALETTE["watch"], "#fbbf24": PALETTE["watch"],
    "#f97316": PALETTE["elevated"], "#fb923c": PALETTE["elevated"],
    "#ef4444": PALETTE["stress"], "#f87171": PALETTE["stress"], "#fca5a5": PALETTE["stress"],
    "#6366f1": PALETTE["accent"], "#a5b4fc": "#4338ca", "#818cf8": "#4338ca",
    "#93c5fd": "#1d4ed8", "#38bdf8": "#0369a1", "#7dd3fc": "#0369a1",
    "#14b8a6": "#0f766e", "#2dd4bf": "#0f766e", "#a78bfa": "#6d28d9",
    "#c084fc": "#7e22ce", "#8b5cf6": "#6d28d9",
}
FOREGROUND = {
    "#e2e8f0": PALETTE["text"], "#cbd5e1": "#334155", "#94a3b8": PALETTE["muted"],
    "#7c8aa0": PALETTE["faint"], "#64748b": PALETTE["na"], "#f1f5f9": "#334155",
    "#0d0f14": PALETTE["text"], "#0a0c10": PALETTE["text"],
}
BACKGROUND = {
    "#0d0f14": PALETTE["background"], "#141720": PALETTE["surface"],
    "#10131a": PALETTE["surface"], "#0a0c10": PALETTE["subtle"],
    "#0f131b": PALETTE["subtle"], "#0f1218": PALETTE["subtle"],
    "#141a26": PALETTE["subtle"], "#161c27": PALETTE["subtle"], "#1a1f2b": PALETTE["subtle"],
    "#1e2433": "#eef2f7", "#232a38": "#e8eef6", "#312e81": "#eef2ff",
    "#475569": "#e8eef6", "#334155": "#e8eef6", "#2d3748": PALETTE["border"],
}
BORDER = {k: PALETTE["border"] for k in ["#2d3748", "#1e2433", "#334155", "#475569", "#64748b"]}
COLOR_TOKEN = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)")


def _hex_rgb(color: str) -> tuple[int, int, int]:
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def map_color(value: str, prop: str) -> str:
    """按显示角色映射颜色 / Map colors by their presentation role."""
    color = value.lower()
    background = "background" in prop or prop in {"--bg", "--surface", "bgcolor"}
    border = "border" in prop or prop == "--border"
    roles = BACKGROUND if background else BORDER if border else FOREGROUND
    if color.startswith("#"):
        base, alpha = (color[:7], color[7:]) if len(color) == 9 else (color, "")
        result = SEMANTIC.get(base, roles.get(base, base))
        if alpha and background and base in SEMANTIC:
            alpha = f"{min(int(alpha, 16), 31):02x}"
        return result + alpha
    match = re.fullmatch(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([.\d]+))?\s*\)", color)
    if not match:
        return value
    red, green, blue = map(int, match.groups()[:3])
    alpha = float(match.group(4)) if match.group(4) is not None else 1
    if alpha == 0:
        return value
    base = f"#{red:02x}{green:02x}{blue:02x}"
    if "shadow" in prop and base == "#000000":
        return f"rgba(15,23,42,{min(alpha, .15):g})"
    if background and max(red, green, blue) < 65:
        return f"rgba(255,255,255,{max(alpha, .96):g})"
    new = SEMANTIC.get(base, roles.get(base, base))
    if new == base:
        return value
    if background and base in SEMANTIC:
        alpha = min(alpha, .12)
    r, g, b = _hex_rgb(new)
    return f"rgba({r},{g},{b},{alpha:g})"


def theme_css(css: str) -> str:
    def declaration(match):
        prop, separator, value = match.groups()
        return prop + separator + COLOR_TOKEN.sub(lambda token: map_color(token.group(), prop), value)
    return re.sub(r"([\w-]+)(\s*:\s*)([^;{}]+)", declaration, css)


CSS = r"""
:root{color-scheme:light;--bg:#f3f6fa;--surface:#fff;--border:#d7e0eb;--text:#172033;--muted:#475569;--faint:#5b6b80;--accent:#1d4ed8;--ok:#047857;--watch:#92400e;--elev:#c2410c;--stress:#b91c1c;--na:#52647a}
html{background:var(--bg);scroll-padding-top:62px}body{background:var(--bg);color:var(--text)}
a{color:#1d4ed8}a:hover{color:#1e40af}button,input,select,summary,a{-webkit-tap-highlight-color:rgba(29,78,216,.14)}
a:focus-visible,button:focus-visible,summary:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #1d4ed8;outline-offset:3px}
.header{background:#fff;border-color:var(--border);gap:12px 24px}.header-left{flex:1 1 460px;min-width:0}.header-left h1{line-height:1.4}.header-left p{line-height:1.5;max-width:930px}.header-right{display:flex;flex-direction:column;align-items:flex-end;gap:6px;min-width:0}
.language-control{display:inline-flex;align-items:center;flex:0 0 auto;gap:0;padding:3px;border:1px solid #aebed3;border-radius:10px;background:#eef2f7;box-shadow:0 1px 2px rgba(15,23,42,.06);font-size:14px;font-weight:700;line-height:1.2;white-space:nowrap}
.language-control .language-option{display:inline-flex;align-items:center;justify-content:center;min-height:36px;min-width:69px;padding:8px 14px;border-radius:7px;color:#334155;text-decoration:none}
.language-control .language-option:hover{background:#dbeafe;color:#1e40af}.language-control .language-option[aria-current="page"]{background:#1d4ed8;color:#fff;box-shadow:0 1px 2px rgba(15,23,42,.14)}
.language-control .language-option:focus-visible{outline:3px solid #1d4ed8;outline-offset:4px}.language-divider{padding:0 3px;color:#64748b;font-weight:400}
.sec-nav{background:rgba(255,255,255,.97);border-color:var(--border);box-shadow:0 1px 3px rgba(15,23,42,.04)}.sec-nav a{color:#475569}.sec-nav a:hover{background:#edf3fc;color:#172033}.sec-nav a.active{background:#1d4ed8;color:#fff}
summary:hover{background:#f8fafc}details.sec>summary.sec-sum{border-radius:11px}details.sec[open]>summary.sec-sum{border-radius:11px 11px 0 0}
.mc,.mod-chart,.fp-panel,.fp-card,.where,.sofr-hero,.chain-banner,.stage,.fsi-card,.chain-log,.takeaway,.what-changed{box-shadow:0 1px 2px rgba(15,23,42,.025)}
.mod-ranges button,.sofr-range,.sofr-hero-range,.tabs button{background:#eef2f7;color:#475569;border-color:#cbd5e1}.mod-ranges button:hover,.sofr-range:hover,.sofr-hero-range:hover,.tabs button:hover{background:#dbeafe;color:#1e40af}
.mod-ranges button.active,.sofr-range.active,.sofr-hero-range.active,.tabs button.active{background:#1d4ed8;color:#fff;border-color:#1d4ed8}
.mc-badge.st-normal,.mc-badge.cs-quiet,.badge-green,.fast-status.normal,.fp-chip.fp-ok{background:#ecfdf5;color:#047857}.mc-badge.st-watch,.mc-badge.cs-partial,.badge-yellow,.fast-status.warning,.fast-status.structural-watch,.fp-chip.fp-watch{background:#fffbeb;color:#92400e}
.mc-badge.st-elevated,.mc-badge.cs-confirmed,.fp-chip.fp-warn{background:#fff7ed;color:#c2410c}.mc-badge.st-stress,.badge-red,.fast-status.stress,.fp-chip.fp-risk{background:#fef2f2;color:#b91c1c}
.mc-badge.st-na,.mc-badge.st-context,.badge-gray,.fast-status.stale,.fast-status.context,.fp-chip.fp-gray{background:#eef2f7;color:#475569}
.health-chip.ok{background:#ecfdf5;color:#047857;border-color:#9bcbb8}.health-chip.warn{background:#fffbeb;color:#92400e;border-color:#e4be79}.health-chip.bad{background:#fef2f2;color:#b91c1c;border-color:#e5aaaa}
.lpi-stale-flag{background:#eef2f7;color:#475569}.lpi-marker{background:#111827;box-shadow:0 0 0 1px #fff,0 1px 4px rgba(15,23,42,.18)}
.health-table th,.where-tbl th,.heat th{color:#475569}.health-table td,.where-tbl td,.heat td{border-bottom-color:#e3e9f1}.health-table tbody tr:hover,.where-tbl tbody tr:not(.grp):hover{background:#f8fafc}.heat td.pc{color:#172033}
.mfd-chart{color:#475569!important}.chart-empty,.mfd-chart>div[style*="#94a3b8"]{color:#475569!important}
@media(max-width:640px){html{scroll-padding-top:58px}.header{padding:12px;gap:10px}.header-left{flex-basis:100%}.header-right{width:100%;display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:6px 10px}.header-right .language-control{grid-column:2;grid-row:1/3}.header-right .timestamp{grid-column:1;font-size:11px;white-space:normal;line-height:1.4}.header-right .health-chip{grid-column:1;justify-self:start;max-width:100%;font-size:11px;line-height:1.4}.language-control .language-option{min-height:40px;min-width:62px;padding:8px 10px}.language-control{font-size:13px}.language-divider{padding:0 2px}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;transition:none!important}}
"""


RUNTIME = r"""
(function(){
'use strict';
var P=__THEME__,V=P.palette;
// 静态链接始终可用；JS 只保留锚点 / Static links work without JS; retain the hash when available.
function links(){document.querySelectorAll('.language-control a').forEach(function(a){a.href=a.getAttribute('href').split('#')[0]+window.location.hash;});}
links();window.addEventListener('hashchange',links);
if(window.MFD_THEME)return;
var colorKeys={color:1,colors:1,colorway:1,colorscale:1,fillcolor:1,bgcolor:1,bordercolor:1,gridcolor:1,zerolinecolor:1,linecolor:1,outlinecolor:1,activecolor:1,paper_bgcolor:1,plot_bgcolor:1};
function hex(rgb){return '#'+rgb.map(function(n){return Math.round(n).toString(16).padStart(2,'0');}).join('');}
function rgb(hex){return [1,3,5].map(function(i){return parseInt(hex.slice(i,i+2),16);});}
function color(value,key){
 if(typeof value!=='string')return value;var lower=value.toLowerCase(),background=/bgcolor$/.test(key),border=/(border|grid|zeroline|line)color$/.test(key);
 var role=background?P.background:border?P.border:P.foreground;
 if(/^#[0-9a-f]{6}(?:[0-9a-f]{2})?$/.test(lower)){var base=lower.slice(0,7);return (P.semantic[base]||role[base]||base)+lower.slice(7);}
 var m=lower.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([.\d]+))?\s*\)$/);if(!m)return value;
 var source=m.slice(1,4).map(Number),alpha=m[4]===undefined?1:Number(m[4]);if(alpha===0)return value;
 if(background&&Math.max.apply(null,source)<65)return 'rgba(255,255,255,.96)';
 var base=hex(source),mapped=P.semantic[base]||role[base]||base;if(mapped===base)return value;
 if(alpha>=.4&&!background)alpha=Math.max(alpha,.75);
 return 'rgba('+rgb(mapped).join(',')+','+alpha+')';
}
function display(value,key){
 var field=(key||'').split('.').pop();
 if(typeof value==='string')return colorKeys[field]?color(value,field):value;
 if(Array.isArray(value))return value.map(function(v){return display(v,key);});
 if(value&&typeof value==='object'&&Object.getPrototypeOf(value)===Object.prototype){var copy={};Object.keys(value).forEach(function(k){copy[k]=display(value[k],k);});return copy;}return value;
}
function layout(input){
 var out=display(input||{},'');out.paper_bgcolor='rgba(0,0,0,0)';out.plot_bgcolor=V.surface;
 out.font=Object.assign({},out.font,{color:V.muted});out.hoverlabel=Object.assign({},out.hoverlabel,{bgcolor:V.surface,bordercolor:V.border,font:Object.assign({},out.hoverlabel&&out.hoverlabel.font,{color:V.text})});
 out.legend=Object.assign({},out.legend,{bgcolor:'rgba(255,255,255,.92)',font:Object.assign({},out.legend&&out.legend.font,{color:V.muted})});
 Object.keys(out).forEach(function(k){if(!/^[xy]axis\d*$/.test(k)||!out[k]||typeof out[k]!=='object')return;var axis=out[k];axis.gridcolor=V.grid;axis.zerolinecolor='#94a3b8';axis.linecolor=V.border;axis.tickfont=Object.assign({},axis.tickfont,{color:V.muted});
  if(axis.rangeselector)axis.rangeselector=Object.assign({},axis.rangeselector,{bgcolor:'#eef2f7',activecolor:'#dbeafe',font:Object.assign({},axis.rangeselector.font,{color:V.muted})});
  if(axis.rangeslider)axis.rangeslider=Object.assign({},axis.rangeslider,{bgcolor:V.background,bordercolor:V.border});});
 return out;
}
window.MFD_THEME={name:'light',palette:V,mapColor:color,display:display,layout:layout};
if(window.Plotly){['newPlot','react','restyle','relayout'].forEach(function(method){var original=Plotly[method];if(!original)return;Plotly[method]=function(){var args=Array.prototype.slice.call(arguments);if(method==='newPlot'||method==='react'){args[1]=display(args[1],'');args[2]=layout(args[2]);}else args[1]=display(args[1],'');return original.apply(this,args);};});}
})();
"""


def strip_language_controls(page: str) -> str:
    page = re.sub(r'<a\b[^>]*class=["\'][^"\']*\blanguage-switch\b[^"\']*["\'][^>]*>.*?</a>', '', page, flags=re.S)
    return re.sub(r'<nav\b[^>]*class=["\'][^"\']*\blanguage-control\b[^"\']*["\'][^>]*>.*?</nav>', '', page, flags=re.S)


class LightHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.parts = []
        self.in_style = False

    def handle_starttag(self, tag, attrs):
        self.in_style = tag == "style" or self.in_style
        raw = self.get_starttag_text()
        if tag == "html":
            raw = raw[:-1] + ' data-theme="light">'
        raw = re.sub(r'(\bstyle\s*=\s*)(["\'])(.*?)\2', lambda m: m[1] + m[2] + theme_css(m[3]) + m[2], raw, flags=re.S)
        raw = re.sub(r'(\b(?:fill|stroke)\s*=\s*)(["\'])(.*?)\2', lambda m: m[1] + m[2] + map_color(m[3], "color") + m[2], raw)
        self.parts.append(raw)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        self.parts.append('</' + tag + '>')
        if tag == "style":
            self.in_style = False

    def handle_data(self, data):
        self.parts.append(theme_css(data) if self.in_style else data)

    def handle_entityref(self, name):
        self.parts.append('&' + name + ';')

    def handle_charref(self, name):
        self.parts.append('&#' + name + ';')

    def handle_decl(self, decl):
        self.parts.append('<!' + decl + '>')

    def handle_comment(self, data):
        self.parts.append('<!--' + data + '-->')


def apply_light_theme(page: str) -> str:
    """渲染幂等的静态主题和图表包装 / Render idempotent static and Plotly themes."""
    already_light = 'data-theme="light"' in page
    page = re.sub(r'<style id="mfd-theme">.*?</style>', '', page, flags=re.S)
    page = re.sub(r'<script id="mfd-theme-runtime">.*?</script>', '', page, flags=re.S)
    if not already_light:
        parser = LightHTML()
        parser.feed(page)
        parser.close()
        page = ''.join(parser.parts)
    if not re.search(r'<link\b[^>]*\brel=["\'](?:shortcut )?icon["\']', page, flags=re.I):
        page = page.replace('</head>', '<link rel="icon" href="data:,"></head>', 1)
    page = page.replace('</head>', '<style id="mfd-theme">' + CSS + '</style></head>', 1)
    payload = json.dumps({"palette": PALETTE, "semantic": SEMANTIC, "foreground": FOREGROUND,
                          "background": BACKGROUND, "border": BORDER}, separators=(',', ':'))
    runtime = '<script id="mfd-theme-runtime">' + RUNTIME.replace('__THEME__', payload) + '</script>'
    marker = '<script id="mfd-charts">'
    if marker in page:
        page = page.replace(marker, runtime + marker, 1)
    else:
        page = page.replace('</body>', runtime + '</body>', 1)
    return page


def language_control(page: str, zh_href: str, en_href: str, current: str) -> str:
    """页头双静态语言入口 / Two static language links in the page header."""
    page = strip_language_controls(page)
    nav = ['<nav class="language-control" aria-label="' + ('选择语言' if current == 'zh-CN' else 'Choose language') + '" data-testid="language-control">']
    for index, (lang, href, label) in enumerate([('zh-CN', zh_href, '中文'), ('en', en_href, 'English')]):
        if index:
            nav.append('<span class="language-divider" aria-hidden="true">|</span>')
        active = ' aria-current="page"' if current == lang else ''
        nav.append('<a class="language-option" href="{}" lang="{}" hreflang="{}"{}>{}</a>'.format(escape(href, quote=True), lang, lang, active, label))
    nav.append('</nav>')
    markup = ''.join(nav)
    if '<div class="header-right">' in page:
        return page.replace('<div class="header-right">', '<div class="header-right">' + markup, 1)
    return page.replace('<body>', '<body>' + markup, 1)
