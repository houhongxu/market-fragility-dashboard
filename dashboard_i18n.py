"""中文静态页与英文入口生成 / Chinese static rendering and English entry.

只处理显示文本，保留脚本、状态 JSON、标识符和读数。
Translate presentation text only; retain scripts, state JSON, identifiers and readings.
"""
from __future__ import annotations

from collections import defaultdict, deque
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil

from dashboard_copy import compact_dashboard_copy
from dashboard_theme import apply_light_theme, language_control, strip_language_controls
from dashboard_layout import compact_dashboard_layout

ROOT = Path(__file__).resolve().parent
NUMBER = r"(?<![A-Za-z])[+−-]?\d+(?:[.,]\d+)*|\d+(?:[.,]\d+)*"
NUM = re.compile(NUMBER)
WORDS = re.compile(r"[A-Za-z]")


def _numeric_template(en: str, zh: str):
    source = NUM.findall(en)
    target = NUM.findall(zh)
    if not source or sorted(source) != sorted(target):
        return None
    positions = defaultdict(deque)
    for i, token in enumerate(source):
        positions[token].append(i)
    order = [positions[token].popleft() for token in target]
    return NUM.sub("#", en), [NUM.split(zh), order]


class Translator:
    def __init__(self):
        self.catalog = json.loads((ROOT / "dashboard_zh.json").read_text(encoding="utf-8"))
        self.numeric = {}
        self.rules = []
        for en, zh in self.catalog.items():
            if re.search(r"\{[a-z]+\}", en):
                fields = re.findall(r"\{([a-z]+)\}", en)
                bits = re.split(r"\{[a-z]+\}", en)
                pattern = re.escape(bits[0])
                for field, bit in zip(fields, bits[1:]):
                    val = r"([+−\-\d.,/]+)" if field in {"n", "a", "b", "on", "all", "years"} else r"(.+?)"
                    pattern += val + re.escape(bit)
                self.rules.append((re.compile("^" + pattern + "$"), fields, zh))
            else:
                tpl = _numeric_template(en, zh)
                if tpl:
                    self.numeric[tpl[0]] = tpl[1]
        # 长语句优先，边界保护专名 / Prefer longest phrases; boundaries protect names and symbols.
        phrases = [s for s in self.catalog if "{" not in s and WORDS.search(s)]
        phrases.sort(key=len, reverse=True)
        self.phrases = re.compile(r"(?<![A-Za-z])(?:" + "|".join(re.escape(s) for s in phrases) + r")(?![A-Za-z])")

    def text(self, value: str, depth: int = 0) -> str:
        if not value or not WORDS.search(value):
            return value
        core = value.strip()
        before = value[:len(value) - len(value.lstrip())]
        after = value[len(value.rstrip()):]
        if core in self.catalog and "{" not in core:
            return before + self.catalog[core] + after
        if re.search(r"[\u3400-\u9fff]", core):
            return value
        date = re.fullmatch(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{1,2})", core)
        if date:
            weekday, month, day = date.groups()
            return before + self.catalog[month] + " " + day + " 日，" + self.catalog[weekday] + after
        key = NUM.sub("#", core)
        if key in self.numeric:
            parts, order = self.numeric[key]
            vals = NUM.findall(core)
            return before + "".join(part + (vals[order[i]] if i < len(order) else "") for i, part in enumerate(parts)) + after
        if depth < 4:
            for pattern, fields, target in self.rules:
                match = pattern.fullmatch(core)
                if match:
                    vals = {key: self.text(val, depth + 1) for key, val in zip(fields, match.groups())}
                    return before + target.format_map(vals) + after
            # 组合摘要与变化记录共用模板 / Reuse templates for summaries and change logs.
            chunks = re.split(r"(?<=[.;])(\s+)", core)
            if len(chunks) > 1:
                # 保留原分隔符 / Keep original separators, including decimals and timestamps.
                chunks = re.split(r"(?<=[.;])(\s+)", core)
                return before + "".join(self.text(s, depth + 1) if i % 2 == 0 else s for i, s in enumerate(chunks)) + after
        return self.phrases.sub(lambda m: self.catalog[m.group()], value)

    def payload(self):
        return {"catalog": {k: v for k, v in self.catalog.items() if "{" not in k},
                "numeric": self.numeric,
                "rules": [[pattern.pattern[1:-1], fields, target] for pattern, fields, target in self.rules]}


RUNTIME = r"""
(function(){
'use strict';
var P=__PAYLOAD__,C=P.catalog,N=P.numeric,NUM=/(?<![A-Za-z])[+−-]?\d+(?:[.,]\d+)*|\d+(?:[.,]\d+)*/g;
var phrases=Object.keys(C).filter(function(s){return /[A-Za-z]/.test(s);}).sort(function(a,b){return b.length-a.length;});
function esc(s){return s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');}
var phrase=new RegExp('(^|[^A-Za-z])('+phrases.map(esc).join('|')+')(?=$|[^A-Za-z])','g');
var rules=P.rules.map(function(r){return [new RegExp('^'+r[0]+'$'),r[1],r[2]];});
function tr(s,depth){
 if(typeof s!=='string'||!/[A-Za-z]/.test(s))return s;
 depth=depth||0;var core=s.trim(),pre=s.slice(0,s.indexOf(core)),post=s.slice(s.indexOf(core)+core.length);
 if(Object.prototype.hasOwnProperty.call(C,core))return pre+C[core]+post;
 if(/[\u3400-\u9fff]/.test(core))return s;
 var date=core.match(/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{1,2})$/);if(date)return pre+C[date[2]]+' '+date[3]+' 日，'+C[date[1]]+post;
 var key=core.replace(NUM,'#'),tpl=N[key];
 if(tpl){var vals=core.match(NUM)||[];return pre+tpl[0].map(function(part,i){return part+(i<tpl[1].length?vals[tpl[1][i]]:'');}).join('')+post;}
 if(depth<4){
  for(var i=0;i<rules.length;i++){var m=core.match(rules[i][0]);if(m){var fields=rules[i][1];return pre+rules[i][2].replace(/\{([a-z]+)\}/g,function(_,k){return tr(m[fields.indexOf(k)+1],depth+1);})+post;}}
  var chunks=core.split(/(?<=[.;])(\s+)/);if(chunks.length>1)return pre+chunks.map(function(v,i){return i%2?v:tr(v,depth+1);}).join('')+post;
 }
 return s.replace(phrase,function(_,prefix,word){return prefix+C[word];});
}
window.MFD_I18N={language:'zh-CN',translate:tr};
// 仅翻译图表显示字符串 / Translate display strings; retain values, ids, enums and raw state.
var visible={name:1,text:1,title:1,hovertext:1,hovertemplate:1,ticktext:1,label:1,labels:1,customdata:1,x:1,y:1};
function display(v,key){
 if(typeof v==='string')return visible[key]?tr(v):v;
 if(Array.isArray(v))return v.map(function(x){return display(x,key);});
 if(v&&typeof v==='object'&&Object.getPrototypeOf(v)===Object.prototype){var o={};Object.keys(v).forEach(function(k){o[k]=display(v[k],k);});return o;}return v;
}
if(window.Plotly){['newPlot','react','restyle','relayout'].forEach(function(k){var fn=Plotly[k];if(!fn)return;Plotly[k]=function(){var args=Array.prototype.slice.call(arguments);for(var i=1;i<args.length;i++)args[i]=display(args[i],'');return fn.apply(this,args);};});}
function localize(root){
 if(!root)return;
 if(root.nodeType===3){if(root.parentElement&&root.parentElement.closest('script,style,.language-switch,.language-control'))return;var t=tr(root.nodeValue);if(t!==root.nodeValue)root.nodeValue=t;return;}
 if(root.nodeType!==1&&root.nodeType!==9)return;
 if(root.nodeType===1&&root.matches('script,style,.language-switch,.language-control'))return;
 if(root.nodeType===1)['title','aria-label','alt','placeholder'].forEach(function(a){if(root.hasAttribute(a)){var old=root.getAttribute(a),next=tr(old);if(next!==old)root.setAttribute(a,next);}});
 Array.prototype.forEach.call(root.childNodes,localize);
}
var observer=new MutationObserver(function(changes){changes.forEach(function(c){if(c.type==='characterData')localize(c.target);else Array.prototype.forEach.call(c.addedNodes,localize);});});
observer.observe(document.documentElement,{childList:true,subtree:true,characterData:true});
document.addEventListener('DOMContentLoaded',function(){localize(document.body);});
})();
"""


class ChineseHTML(HTMLParser):
    def __init__(self, translator: Translator):
        super().__init__(convert_charrefs=True)
        self.translator = translator
        self.parts = []
        self.raw = None

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.raw = tag
        changed = False
        out = []
        for key, value in attrs:
            new = "zh-CN" if tag == "html" and key == "lang" else self.translator.text(value) if key in {"title", "aria-label", "alt", "placeholder"} and value else value
            changed |= new != value
            out.append((key, new))
        self.parts.append("<" + tag + "".join(" " + k + ("=\"" + escape(v, quote=True) + "\"" if v is not None else "") for k, v in out) + ">" if changed else self.get_starttag_text())

    def handle_startendtag(self, tag, attrs):
        self.parts.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        self.parts.append("</" + tag + ">")
        if tag == self.raw:
            self.raw = None

    def handle_data(self, data):
        self.parts.append(data if self.raw else escape(self.translator.text(data), quote=False))

    def handle_decl(self, decl):
        self.parts.append("<!" + decl + ">")

    def handle_comment(self, data):
        self.parts.append("<!--" + data + "-->")


PLOTLY_ASSET = "assets/plotly-2.27.0.min.js"
CHART_SCRIPT = '<script id="mfd-charts">'
CHART_FAILURE = "Charts unavailable. Snapshot values and explanations remain available."
CHART_GUARD = ('if(!window.Plotly){var message=' + json.dumps(CHART_FAILURE)
               + ';if(window.MFD_I18N)message=window.MFD_I18N.translate(message);'
               + 'document.querySelectorAll(\'.mfd-chart,[id^="chart-"]\').forEach(function(el){'
               + 'el.textContent=message;el.style.color="#94a3b8";});return;}')


def prepare_plotly(english: str) -> str:
    """迁移旧快照并保持正文先于脚本 / Migrate legacy snapshots and keep content before scripts."""
    english = english.replace('<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>', '')
    if CHART_SCRIPT not in english:
        english = english.replace('<script>\n(function(){\nvar T=',
                                  '<script src="' + PLOTLY_ASSET + '"></script>\n'
                                  + CHART_SCRIPT + '\n(function(){\n' + CHART_GUARD + '\nvar T=', 1)
    return english


def copy_assets(directory: Path) -> None:
    """独立输出目录也可离线打开 / Keep alternate output directories self-contained."""
    source = ROOT / "assets"
    target = directory / "assets"
    if target.resolve() == source.resolve():
        return
    target.mkdir(exist_ok=True)
    for asset in ["plotly-2.27.0.min.js", "plotly-2.27.0.LICENSE", "plotly.min.js.LICENSE.txt", "plotly-2.27.0.provenance.json"]:
        shutil.copyfile(source / asset, target / asset)


def render_pages(english: str, output: str | Path = "index.html") -> tuple[Path, Path]:
    """从同一快照写入双语入口 / Write both language entries from one snapshot."""
    path = Path(output)
    english = strip_language_controls(english)
    english = re.sub(r'<script id="mfd-i18n">.*?</script>\n?', "", english, flags=re.S)
    english = compact_dashboard_layout(apply_light_theme(prepare_plotly(compact_dashboard_copy(english))))
    if CHART_SCRIPT in english:
        copy_assets(path.parent)
    en_path = path.with_name(path.stem + ".en" + path.suffix)
    en_page = language_control(english, path.name, en_path.name, "en")
    translator = Translator()
    parser = ChineseHTML(translator)
    parser.feed(english)
    parser.close()
    zh_page = "".join(parser.parts)
    payload = json.dumps(translator.payload(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    runtime = '<script id="mfd-i18n">' + RUNTIME.replace("__PAYLOAD__", payload) + '</script>'
    if CHART_SCRIPT in zh_page:
        zh_page = zh_page.replace(CHART_SCRIPT, runtime + "\n" + CHART_SCRIPT, 1)
    else:
        zh_page = zh_page.replace("</body>", runtime + "</body>", 1)
    zh_page = language_control(zh_page, path.name, en_path.name, "zh-CN")
    en_path.write_text(en_page, encoding="utf-8")
    path.write_text(zh_page, encoding="utf-8")
    return path, en_path


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="本地化已有英文快照 / Localize an existing English snapshot")
    ap.add_argument("source", type=Path)
    ap.add_argument("--output", type=Path, default=Path("index.html"))
    args = ap.parse_args()
    render_pages(args.source.read_text(encoding="utf-8"), args.output)
