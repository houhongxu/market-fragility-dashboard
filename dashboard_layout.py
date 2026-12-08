"""紧凑首屏与原生详情层级 / Compact overview and native disclosure hierarchy.

仅重排已渲染节点，不计算或复制市场指标。
Rearrange rendered nodes only; do not compute or duplicate market metrics.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from html import escape, unescape
from html.parser import HTMLParser
import re

VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}


@dataclass(eq=False)
class Element:
    tag: str
    attrs: list[tuple[str, str | None]] = field(default_factory=list)
    start: str = ''
    end: str = ''
    children: list = field(default_factory=list)
    parent: Element | None = field(default=None, repr=False)

    def get(self, key, default=''):
        return next((v for k, v in self.attrs if k == key), default)

    def has_class(self, name):
        return name in (self.get('class') or '').split()

    def set(self, key, value):
        self.attrs = [(k, v) for k, v in self.attrs if k != key]
        if value is not False:
            self.attrs.append((key, value))
        self.start = '<' + self.tag + ''.join(' ' + k + ('="' + escape(v, quote=True) + '"' if v is not None else '') for k, v in self.attrs) + '>'

    def add(self, node, index=None):
        if isinstance(node, Element):
            if node.parent:
                node.parent.children.remove(node)
            node.parent = self
        if index is None:
            self.children.append(node)
        else:
            self.children.insert(index, node)
        return node

    def descendants(self):
        for node in self.children:
            if isinstance(node, Element):
                yield node
                yield from node.descendants()

    def find(self, predicate):
        return next((node for node in self.descendants() if predicate(node)), None)

    def by_class(self, name):
        return self.find(lambda node: node.has_class(name))

    def by_id(self, value):
        return self.find(lambda node: node.get('id') == value)

    def text(self):
        return unescape(''.join(node.text() if isinstance(node, Element) else node for node in self.children))

    def html(self):
        return self.start + ''.join(node.html() if isinstance(node, Element) else node for node in self.children) + self.end


def element(tag, attrs=None, text=None):
    node = Element(tag, list((attrs or {}).items()), end='' if tag in VOID else '</' + tag + '>')
    node.start = '<' + tag + ''.join(' ' + k + ('="' + escape(v, quote=True) + '"' if v is not None else '') for k, v in node.attrs) + '>'
    if text is not None:
        node.add(escape(text))
    return node


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.root = Element('')
        self.stack = [self.root]
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        node = Element(tag, attrs, self.get_starttag_text())
        self.stack[-1].add(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].add(Element(tag, attrs, self.get_starttag_text()))

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                self.stack[index].end = '</' + tag + '>'
                del self.stack[index:]
                return
        self.stack[-1].add('</' + tag + '>')

    def handle_data(self, data):
        self.stack[-1].add(data)

    def handle_entityref(self, name):
        self.stack[-1].add('&' + name + ';')

    def handle_charref(self, name):
        self.stack[-1].add('&#' + name + ';')

    def handle_decl(self, value):
        self.stack[-1].add('<!' + value + '>')

    def handle_comment(self, value):
        self.stack[-1].add('<!--' + value + '-->')


def disclosure(identifier, title, testid=None):
    node = element('details', {'class': 'layout-disclosure', 'id': identifier})
    if testid:
        node.set('data-testid', testid)
    node.add(element('summary', text=title))
    body = node.add(element('div', {'class': 'layout-disclosure-body'}))
    return node, body


def _restructure(root):
    overview = root.by_id('overview')
    if overview is None or overview.get('data-layout') == 'compact':
        return False
    overview.set('data-layout', 'compact')
    overview.set('class', (overview.get('class') + ' compact-overview').strip())
    evidence, evidence_body = disclosure('chain-details', 'Stage indicators and triggers', 'chain-details')
    context = element('div', {'class': 'layout-context'})
    intro = overview.find(lambda n: n.tag == 'h2')
    if intro:
        for child in list(intro.children):
            if isinstance(child, Element) and child.tag == 'span':
                context.add(child)
    header = root.by_class('header-left')
    if header:
        for child in list(header.children):
            if isinstance(child, Element) and child.tag == 'p':
                context.add(child)
    banner = overview.by_class('chain-banner')
    if banner:
        why = banner.by_class('cb-why')
        if why:
            for child in list(why.children):
                if isinstance(child, Element) and child.tag == 'span':
                    context.add(child)
        reason = banner.by_class('cb-next')
        if reason:
            evidence_body.add(reason)
    stages = overview.by_class('chain-grid')
    stage_body = element('div', {'class': 'layout-stage-details'})
    if stages:
        stages.set('class', stages.get('class') + ' layout-stage-strip')
        for stage in [n for n in stages.children if isinstance(n, Element) and n.has_class('stage')]:
            target = (stage.get('href') or '').lstrip('#')
            stage.set('data-target', target)
            if target:
                stage.set('aria-controls', target)
            heading = stage.by_class('stage-title')
            number = stage.by_class('stage-num')
            label = ('Stage ' + number.text().strip() + ' · ' if number else '') + (heading.text().strip() if heading else '')
            detail = element('section', {'class': 'layout-stage-detail'})
            detail.add(element('h3', text=label))
            if stage.get('data-testid') == 'stage-repo' and heading:
                heading.set('title', heading.text().strip())
                heading.children = ['Repo pressure']
            # 状态留在短条，计数移入明细 / Keep status in the strip; move counts into detail.
            count = stage.find(lambda n: n.has_class('stage-n') and 'hard trigger' not in n.text().lower())
            if count:
                detail.add(count)
            question = stage.by_class('stage-q')
            if question:
                detail.add(question)
            hard = stage.find(lambda n: n.has_class('stage-n') and 'hard trigger' in n.text().lower())
            if hard:
                detail.add(hard)
            indicators = stage.by_class('stage-inds')
            if indicators:
                detail.add(indicators)
            stage_body.add(detail)
    evidence_body.add(stage_body)
    if context.children:
        evidence_body.add(context)

    fsi = overview.by_class('fsi-card')
    if fsi:
        sub = fsi.by_class('fsi-sub')
        prefix = None
        if sub and fsi.by_id('chart-fsi'):
            # 只拆开解释与原始日期，不创建读数 / Separate explanation from the original date; invent no reading.
            plain = sub.text()
            split = plain.find('As of ')
            if split >= 0:
                prefix = element('p', {'class': 'layout-context'}, plain[:split].strip())
                sub.children = [escape(plain[split:])]
        methods = fsi.find(lambda n: n.tag == 'details' and n.has_class('metric-details'))
        comps = fsi.by_class('fsi-comps')
        if methods:
            methods.set('class', methods.get('class') + ' layout-fsi-details')
            summary = next((n for n in methods.children if isinstance(n, Element) and n.tag == 'summary'), None)
            if summary:
                summary.children = ['FSI components and method']
            if comps:
                methods.add(comps, 1 if summary else 0)
            title = fsi.by_class('fsi-title')
            if title:
                for child in list(title.children):
                    if isinstance(child, Element) and child.tag == 'span':
                        methods.add(child, 1)
            if prefix:
                methods.add(prefix, 1)

    # 原 SOFR 图保留在资金章节；不可用警示仍在首屏 / Keep SOFR in Funding, with outage warnings visible.
    hero = root.by_id('sofr-hero')
    funding = root.by_id('sec-funding')
    if hero and funding:
        missing = hero.by_class('mod-note') if not hero.by_id('chart-sofr-hero') else None
        if missing:
            alert = element('div', {'class': 'layout-alert', 'role': 'status'})
            alert.add(missing)
            overview.add(alert, overview.children.index(fsi) if fsi in overview.children else None)
        body = funding.by_class('sec-body')
        if body:
            body.add(hero, 0)
    history, history_body = disclosure('recent-changes', 'Recent changes', 'recent-changes')
    log = root.by_class('chain-log')
    changes = root.by_class('what-changed')
    for node in [log, changes]:
        if node:
            history_body.add(node)
    assessment, assessment_body = disclosure('assessment-details', 'Detailed assessment', 'assessment-details')
    takeaway = root.by_class('takeaway')
    if takeaway:
        assessment_body.add(takeaway)
    overview.add(evidence)
    if history_body.children:
        overview.add(history)
    if assessment_body.children:
        overview.add(assessment)

    for section in [n for n in root.descendants() if n.tag == 'details' and n.has_class('sec')]:
        section.set('open', False)
        section.set('data-mobile', 'closed')
    # 分层标题仍可扫读，长背景说明随对应章节折叠 / Keep layer headings; fold long context with the section.
    for layer in [n for n in root.descendants() if n.has_class('layer-header')]:
        siblings = layer.parent.children
        following = siblings[siblings.index(layer) + 1:]
        section = next((n for n in following if isinstance(n, Element) and n.tag == 'details' and n.has_class('sec')), None)
        section_body = section.by_class('sec-body') if section else None
        if section_body:
            notes = element('div', {'class': 'layout-section-context'})
            for child in list(layer.children):
                if isinstance(child, Element) and child.tag == 'span':
                    notes.add(child)
            if notes.children:
                section_body.add(notes, 0)
    return True


CSS = r"""
.compact-overview{margin-top:10px}.compact-overview>h2{margin-bottom:5px;font-size:11px;letter-spacing:.04em}
.compact-overview .chain-banner{padding:10px 12px;gap:12px;align-items:center;margin-bottom:8px;flex-direction:row}.compact-overview .cb-lvl{flex:0 0 auto;min-width:max-content}.compact-overview .cb-k{font-size:10px}.compact-overview .cb-lvl b{font-size:30px;line-height:1.1;white-space:nowrap}.compact-overview .cb-body{font-size:13px;line-height:1.4;min-width:0;flex:1 1 auto}.compact-overview .cb-why{font-size:14px;font-weight:600}.compact-overview .cb-note{font-size:12px;line-height:1.45}
.chain-grid.layout-stage-strip{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px}.layout-stage-strip .stage{padding:8px;min-height:64px;border-top-width:3px}.layout-stage-strip .stage-top{display:block}.layout-stage-strip .stage-num{position:absolute;width:1px;height:1px;padding:0;overflow:hidden;clip-path:inset(50%);white-space:nowrap;border:0}.layout-stage-strip .stage-title{display:block;font-size:12px;line-height:1.3;min-height:30px;overflow-wrap:anywhere}.layout-stage-strip .stage-st{margin-top:3px;display:flex;justify-content:flex-start}.layout-stage-strip .mc-badge{display:inline-block;width:fit-content;max-width:100%;text-align:center;font-size:10px;line-height:1.3;padding:3px 2px;white-space:normal;overflow-wrap:anywhere}
.compact-overview .fsi-card{margin-top:8px;padding:10px 12px}.compact-overview .fsi-title{font-size:14px}.compact-overview .fsi-head{gap:8px}.compact-overview .fsi-head>div:first-child{min-width:0;flex:1}.compact-overview .fsi-sub{font-size:11px;line-height:1.4;margin-top:3px}.compact-overview .fsi-val{gap:6px}.compact-overview .fsi-val b{font-size:28px}.compact-overview .fsi-card .mfd-chart{height:210px}.compact-overview .mod-ranges{margin-top:6px;gap:4px}.compact-overview .mod-ranges button{font-size:11px;padding:4px 8px}
.layout-disclosure{margin-top:8px;border:1px solid var(--border);border-radius:9px;background:var(--surface)}.layout-disclosure>summary,.layout-fsi-details>summary{padding:10px 12px;cursor:pointer;font-size:13px;font-weight:650;color:var(--accent)}.layout-disclosure>summary::marker,.layout-fsi-details>summary::marker{color:var(--muted)}.layout-disclosure[open]>summary{border-bottom:1px solid var(--border)}.layout-disclosure-body{padding:12px}.layout-fsi-details{margin-top:4px}.layout-fsi-details>summary{padding:7px 0}.layout-fsi-details .fsi-comps{margin:8px 0 10px}.layout-stage-details{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.layout-stage-detail{min-width:0;border:1px solid var(--border);border-radius:8px;padding:10px}.layout-stage-detail h3{font-size:13px;line-height:1.4;margin-bottom:5px}.layout-stage-detail>.stage-n{display:block;white-space:normal;margin-top:5px}.layout-stage-detail .stage-q{margin-top:5px}.layout-context,.layout-section-context{font-size:12px;color:var(--muted);line-height:1.5}.layout-context>span,.layout-section-context>span{display:block;float:none!important;margin:4px 0}.layout-context{margin-top:10px}.layout-context p{margin-top:4px}.layout-disclosure .chain-log,.layout-disclosure .what-changed,.layout-disclosure .takeaway{margin:0;border:0;box-shadow:none;padding:0}.layout-disclosure .what-changed{margin-top:14px}.layout-alert{margin:8px 0;padding:8px 10px;border-left:3px solid var(--watch);background:#fffbeb;border-radius:6px}.layout-alert .mod-note{margin:0;color:var(--watch)}
.layout-focus-target:focus-visible{outline:3px solid var(--accent);outline-offset:3px}details.sec{scroll-margin-top:62px}#sofr-hero,#chain-details,#recent-changes,#assessment-details{scroll-margin-top:62px}.layer-header{font-size:12px;margin-top:18px;margin-bottom:8px}.layout-section-context{margin:6px 0 12px}
@media(min-width:1100px){.header{flex-wrap:nowrap;align-items:center}.header-left{flex:1 1 auto}.header-right{flex:0 0 auto;flex-direction:row;align-items:center;gap:12px}.header-right .timestamp,.header-right .health-chip{white-space:nowrap}}
@media(max-width:640px){.header{padding:10px 12px;gap:8px}.header-left h1{font-size:15px;line-height:1.35}.header-right{gap:4px 8px}.language-control .language-option{min-height:36px;min-width:58px;padding:7px 9px}.language-control{font-size:12px}.sec-nav{padding-top:6px;padding-bottom:6px}.sec-nav a{font-size:11px;padding:5px 8px}.compact-overview{margin-top:8px}.compact-overview .chain-banner{padding:9px 10px;gap:8px}.compact-overview .cb-lvl{flex-basis:auto}.compact-overview .cb-lvl b{font-size:27px}.compact-overview .cb-why{font-size:12px;line-height:1.4}.compact-overview .cb-note{font-size:11px}.layout-stage-strip .stage{padding:7px 4px;min-height:62px}.layout-stage-strip .stage-title{font-size:10px;line-height:1.25;min-height:26px}.layout-stage-strip .stage-st{justify-content:center}.layout-stage-strip .mc-badge{font-size:9px}html[lang="zh-CN"] .layout-stage-strip .mc-badge{font-size:11px}.compact-overview .fsi-card{padding:9px 10px}.compact-overview .fsi-card .mfd-chart{height:180px}.compact-overview .fsi-title{font-size:13px}.compact-overview .fsi-val b{font-size:26px}.compact-overview .fsi-sub{font-size:10px}.layout-disclosure>summary{padding:10px}.layout-disclosure-body{padding:10px}.layout-stage-details{grid-template-columns:minmax(0,1fr)}.layout-stage-detail .stage-inds{font-size:12px}.compact-overview .fsi-comps{grid-template-columns:minmax(0,1fr)}}
"""

RUNTIME = r"""
(function(){
'use strict';
if(window.MFD_COMPACT_LAYOUT)return;window.MFD_COMPACT_LAYOUT=true;
var serial=0;
function targetFor(hash){try{return document.getElementById(decodeURIComponent((hash||'').replace(/^#/,'')));}catch(e){return null;}}
function reveal(el){for(var node=el;node&&node!==document;node=node.parentElement){if(node.tagName==='DETAILS')node.open=true;
 if(node.classList&&node.classList.contains('tab-pane')&&node.hidden){var group=node.getAttribute('data-tabs'),index=node.getAttribute('data-i');document.querySelectorAll('.tab-pane').forEach(function(p){if(p.getAttribute('data-tabs')===group)p.hidden=p!==node;});document.querySelectorAll('.tabs button').forEach(function(b){if(b.getAttribute('data-tabs')===group)b.classList.toggle('active',b.getAttribute('data-i')===index);});}}
}
function resize(root){if(!window.Plotly||!Plotly.Plots)return;root.querySelectorAll('.js-plotly-plot').forEach(function(el){if(el.getClientRects().length){try{var result=Plotly.Plots.resize(el);if(result&&result.catch)result.catch(function(){});}catch(e){}}});}
function syncLanguage(){document.querySelectorAll('.language-control a').forEach(function(a){a.href=a.getAttribute('href').split('#')[0]+window.location.hash;});}
function navigate(hash,push){var target=targetFor(hash);if(!target)return;reveal(target);if(push&&window.location.hash!==hash)history.pushState(null,'',hash);syncLanguage();var ticket=++serial;
 requestAnimationFrame(function(){if(ticket!==serial)return;var root=target.closest('details')||target;resize(root);requestAnimationFrame(function(){if(ticket!==serial)return;var focus=target.tagName==='DETAILS'?Array.prototype.find.call(target.children,function(n){return n.tagName==='SUMMARY';}):target;if(focus&&focus.focus){if(!/^(A|BUTTON|INPUT|SELECT|TEXTAREA|SUMMARY)$/.test(focus.tagName)&&!focus.hasAttribute('tabindex'))focus.setAttribute('tabindex','-1');focus.classList.add('layout-focus-target');focus.focus({preventScroll:true});}target.scrollIntoView({block:'start',behavior:'auto'});});});}
document.addEventListener('click',function(ev){if(ev.button!==0||ev.metaKey||ev.ctrlKey||ev.shiftKey||ev.altKey)return;var a=ev.target.closest&&ev.target.closest('.sec-nav a,.stage,.score,.health-chip,a.layout-deep-link');if(!a)return;var hash=a.getAttribute('href');if(!hash||hash.charAt(0)!=='#'||!targetFor(hash))return;ev.preventDefault();ev.stopPropagation();navigate(hash,true);},true);
function restore(){if(window.location.hash)navigate(window.location.hash,false);}
window.addEventListener('hashchange',restore);window.addEventListener('popstate',restore);
document.addEventListener('toggle',function(ev){var detail=ev.target;if(!detail||detail.tagName!=='DETAILS'||!detail.open)return;requestAnimationFrame(function(){resize(detail);});},true);
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',restore,{once:true});else restore();
})();
"""


def compact_dashboard_layout(page: str) -> str:
    """旧快照与新生成统一布局 / Share one layout for old snapshots and new builds."""
    page = re.sub(r'<style id="mfd-layout">.*?</style>', '', page, flags=re.S)
    page = re.sub(r'<script id="mfd-layout-runtime">.*?</script>', '', page, flags=re.S)
    parser = Document(page)
    _restructure(parser.root)
    output = parser.root.html()
    output = output.replace('</head>', '<style id="mfd-layout">' + CSS + '</style></head>', 1)
    return output.replace('</body>', '<script id="mfd-layout-runtime">' + RUNTIME + '</script></body>', 1)
