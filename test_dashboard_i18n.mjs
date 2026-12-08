/** 本地化运行时回归 / Localization runtime regression without a browser. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';

const html = readFileSync(process.argv[2] || 'index.html', 'utf8');
const runtime = html.match(/<script id="mfd-i18n">([\s\S]*?)<\/script>/)?.[1];
assert.ok(runtime, 'Chinese artifact contains its self-contained runtime');
const context = vm.createContext({});
vm.runInContext(`
var window=this, observed, captured;
var document={documentElement:{},addEventListener:function(){}};
var MutationObserver=function(callback){observed=callback;this.observe=function(){};};
var Plotly={newPlot:function(){captured=Array.from(arguments);return 'plot-result';},relayout:function(){captured=Array.from(arguments);}};
`, context);
vm.runInContext(runtime, context);
vm.runInContext(`
var tr=MFD_I18N.translate;
var title='市场脆弱性看板（Market Fragility Dashboard）';
if(tr(title)!==title)throw Error('Chinese title is not idempotent');
var node={nodeType:3,nodeValue:title,parentElement:{closest:function(){return null;}}};
for(var i=0;i<10;i++)observed([{type:'characterData',target:node}]);
if(node.nodeValue!==title)throw Error('MutationObserver rewrites localized text');
var mixed='30-year Treasury yield · 30年期国债收益率';
if(tr(mixed)!=='30 年期国债收益率')throw Error('Existing bilingual source missed exact lookup');
if(tr('Wed Jun 16')!=='6 月 16 日，周三')throw Error('New calendar date is not localized');
if(tr('Top-10 / Top-5 · 98 locally archived daily snapshot(s)').includes('archived'))throw Error('Changed snapshot count fell back to English');
if(tr('Stage 2 reserve scarcity moved from quiet to confirmed.').includes('confirmed'))throw Error('New stage state is not localized');
var day=new Date('2027-06-16'),typed=new Float64Array([1,2]);
var result=Plotly.newPlot('chart-test',[{name:'Raw daily',x:[day],y:typed,hovertemplate:'raw %{y:.1f} bp<extra></extra>'}],{title:'Funding stress index'});
if(result!=='plot-result')throw Error('Plotly return value changed');
if(captured[0]!=='chart-test')throw Error('Plotly chart ID changed');
if(captured[1][0].name!=='日度原始值')throw Error('Plotly trace name missed');
if(captured[1][0].x[0]!==day||captured[1][0].y!==typed)throw Error('Date or typed-array instance changed');
if(!captured[1][0].hovertemplate.includes('%{y:.1f}'))throw Error('Hover placeholder changed');
if(captured[2].title!=='资金压力指数 FSI')throw Error('Plotly title missed');
Plotly.relayout('chart-test',{'xaxis.range':[day,new Date('2027-07-01')]});
if(captured[1]['xaxis.range'][0]!==day)throw Error('Range date instance changed');
`, context);
// 库缺失时仍保留中文正文 / A missing library retains readable Chinese snapshot content.
const chartInit = html.match(/<script id="mfd-charts">([\s\S]*?)<\/script>/)?.[1];
assert.ok(chartInit, 'Chart initialization follows the local library');
vm.runInContext(`window.Plotly=undefined;var emptyPanels=[{textContent:'',style:{}},{textContent:'',style:{}}];document.querySelectorAll=function(selector){return selector.startsWith('.mfd-chart')?emptyPanels:[];};`, context);
vm.runInContext(chartInit, context);
vm.runInContext(`if(!emptyPanels.every(function(el){return el.textContent==='图表暂不可用。快照数值与指标解释仍可阅读。';}))throw Error('Missing library shows an English or empty fallback');`, context);
console.log('PASS localization runtime: idempotence, fresh dates/states, Plotly labels, numeric objects and range dates');
