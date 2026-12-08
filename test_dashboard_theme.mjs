/** 图表语义色与锚点回归 / Plotly semantic colors and hash regression. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const html = readFileSync(process.argv[2], 'utf8');
const runtime = html.match(/<script id="mfd-theme-runtime">([\s\S]*?)<\/script>/)?.[1];
assert.ok(runtime, 'Shared light theme runtime is present');
const context = vm.createContext({});
vm.runInContext(`
var window=this,captured,events={};window.location={hash:'#sec-credit'};
var options=[{href:'index.html',getAttribute:function(){return this.href;}},{href:'index.en.html',getAttribute:function(){return this.href;}}];
var document={querySelectorAll:function(){return options;}};window.addEventListener=function(name,fn){events[name]=fn;};
var Plotly={newPlot:function(){captured=Array.from(arguments);return 'ok';},react:function(){captured=Array.from(arguments);},restyle:function(){captured=Array.from(arguments);},relayout:function(){captured=Array.from(arguments);}};
`, context);
vm.runInContext(runtime, context);
vm.runInContext(`
if(options[0].href!=='index.html#sec-credit'||options[1].href!=='index.en.html#sec-credit')throw Error('Hash is not retained by both static links');
window.location.hash='#sec-lpi';events.hashchange();if(options[1].href!=='index.en.html#sec-lpi')throw Error('Hash-change link update failed');
var day=new Date('2027-06-16'),series=new Float64Array([1,2]);
var trace={x:[day],y:series,name:'Original name',line:{color:'#ef4444'},marker:{color:['#10b981','#f59e0b','#f97316','#ef4444']}};
var original={xaxis:{range:[day],showgrid:false,rangeselector:{buttons:[{step:'month',count:3,label:'3M'}]}},font:{color:'#94a3b8',size:13},annotations:[{text:'Original annotation',bgcolor:'rgba(15,19,27,.85)',font:{color:'#cbd5e1'}}]};
if(Plotly.newPlot('chart-test',[trace],original)!=='ok')throw Error('Plotly return value changed');
var data=captured[1][0],layout=captured[2];
if(data.x[0]!==day||data.y!==series||data.name!=='Original name')throw Error('Market data or identities changed');
if(trace.line.color!=='#ef4444'||original.font.color!=='#94a3b8')throw Error('Theme mutated source objects');
if(data.marker.color.join(',')!=='#047857,#92400e,#c2410c,#b91c1c')throw Error('Risk color meanings changed');
if(layout.plot_bgcolor!=='#ffffff'||layout.font.color!=='#475569'||layout.xaxis.gridcolor!=='#e3e9f1')throw Error('Plot or axis retains dark theme');
if(layout.hoverlabel.bgcolor!=='#ffffff'||layout.hoverlabel.font.color!=='#172033'||layout.legend.font.color!=='#475569')throw Error('Hover label or legend is unreadable');
if(layout.annotations[0].bgcolor!=='rgba(255,255,255,.96)'||layout.annotations[0].font.color!=='#334155')throw Error('Annotation retains dark colors');
if(layout.xaxis.showgrid!==false||layout.xaxis.range[0]!==day||layout.xaxis.rangeselector.buttons[0].step!=='month'||layout.xaxis.rangeselector.buttons[0].count!==3)throw Error('Axis interaction settings changed');
Plotly.relayout('chart-test',{'xaxis.range':[day],'font.color':'#e2e8f0'});
if(captured[1]['xaxis.range'][0]!==day||captured[1]['font.color']!=='#172033')throw Error('Dynamic range or color update changed semantics');
window.savedPlot=Plotly.newPlot;
`, context);
vm.runInContext(runtime, context);
vm.runInContext(`if(Plotly.newPlot!==savedPlot)throw Error('Theme wrapper installed twice');`, context);
console.log('PASS light theme: values, risk semantics, axes/hover/legend/annotations, range dates, hash links and idempotence');
