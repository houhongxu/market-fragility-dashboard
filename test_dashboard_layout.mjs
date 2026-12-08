/** 深链接、回退与焦点回归 / Deep-link, history and keyboard-focus regression. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const html = readFileSync(process.argv[2], 'utf8');
const runtime = html.match(/<script id="mfd-layout-runtime">([\s\S]*?)<\/script>/)?.[1];
assert.ok(runtime, 'Compact layout runtime is included');
const context = vm.createContext({});
vm.runInContext(`
var window=this,docEvents={},events={},queue=[],resized=[],pushed=[],focuses=[],scrolled=[];
window.location={hash:'#sofr-hero'};window.history={pushState:function(state,title,hash){pushed.push(hash);window.location.hash=hash;}};
window.addEventListener=function(name,fn){events[name]=fn;};window.requestAnimationFrame=function(fn){queue.push(fn);};
function flush(){var limit=100;while(queue.length&&limit--)queue.shift()();if(!limit)throw Error('Unbounded animation callbacks');}
function Node(tag,id,classes){this.tagName=tag;this.id=id;this.attrs={};this.children=[];this.parentElement=null;this.open=false;this.hidden=false;var self=this;this.classList={contains:function(c){return (classes||[]).includes(c);},add:function(c){if(!(classes||[]).includes(c))classes.push(c);},toggle:function(){}};}
Node.prototype.append=function(child){child.parentElement=this;this.children.push(child);return child;};
Node.prototype.getAttribute=function(key){return this.attrs[key]||'';};Node.prototype.setAttribute=function(key,value){this.attrs[key]=value;};Node.prototype.hasAttribute=function(key){return key in this.attrs;};
Node.prototype.focus=function(options){focuses.push(this.id);document.activeElement=this;};Node.prototype.scrollIntoView=function(){scrolled.push(this.id);};
Node.prototype.closest=function(selector){if(selector.includes('.stage')&&this.tagName==='A')return this;for(var n=this;n;n=n.parentElement)if(selector==='details'&&n.tagName==='DETAILS')return n;return null;};
Node.prototype.querySelectorAll=function(selector){var out=[];function walk(n){n.children.forEach(function(child){if(selector==='.js-plotly-plot'&&child.classList.contains('js-plotly-plot'))out.push(child);walk(child);});}walk(this);return out;};
Node.prototype.getClientRects=function(){for(var n=this;n;n=n.parentElement)if(n.tagName==='DETAILS'&&!n.open)return [];return [{}];};
var funding=new Node('DETAILS','sec-funding',[]),fundSummary=funding.append(new Node('SUMMARY','fund-summary',[])),body=funding.append(new Node('DIV','fund-body',[])),hero=body.append(new Node('DIV','sofr-hero',[])),chart=hero.append(new Node('DIV','chart-sofr-hero',['js-plotly-plot']));
var credit=new Node('DETAILS','sec-credit',[]),creditSummary=credit.append(new Node('SUMMARY','credit-summary',[])),creditChart=credit.append(new Node('DIV','chart-credit',['js-plotly-plot']));
var stage=new Node('A','stage-transmission',['stage']);stage.attrs.href='#sec-credit';
var links=[{href:'index.html',getAttribute:function(){return this.href;}},{href:'index.en.html',getAttribute:function(){return this.href;}}];
var nodes={'sec-funding':funding,'sofr-hero':hero,'sec-credit':credit};
var document={readyState:'loading',getElementById:function(id){return nodes[id]||null;},querySelectorAll:function(selector){return selector==='.language-control a'?links:[];},addEventListener:function(name,fn,capture){docEvents[name]={fn:fn,capture:capture};}};
var Plotly={Plots:{resize:function(el){resized.push(el.id);}}};
`, context);
vm.runInContext(runtime, context);
vm.runInContext(`
if(funding.open)throw Error('Sections should stay initially closed before initial hash restoration');
docEvents.DOMContentLoaded.fn();flush();
if(!funding.open||document.activeElement!==hero||hero.attrs.tabindex!=='-1')throw Error('Initial nested hash failed to reveal section and focus target');
if(!resized.includes('chart-sofr-hero'))throw Error('Initial hash did not resize formerly hidden chart');
if(links[1].href!=='index.en.html#sofr-hero')throw Error('Language switch loses initial deep hash');
var prevented=0,stopped=0;docEvents.click.fn({button:0,target:stage,preventDefault:function(){prevented++;},stopPropagation:function(){stopped++;}});flush();
if(!prevented||!stopped||!docEvents.click.capture)throw Error('Legacy navigation handlers were not safely superseded');
if(!credit.open||document.activeElement!==creditSummary||pushed[0]!=='#sec-credit')throw Error('Stage keyboard activation failed to open/focus section summary and record history');
if(links[0].href!=='index.html#sec-credit')throw Error('Language switch loses pushState hash');
funding.open=false;var before=focuses.length;window.location.hash='#sofr-hero';events.popstate();events.hashchange();flush();
if(!funding.open||document.activeElement!==hero||focuses.length!==before+1)throw Error('History/hash restore failed or focused twice');
resized=[];docEvents.toggle.fn({target:funding});flush();if(!resized.includes('chart-sofr-hero'))throw Error('Reopened section did not resize chart');
window.Plotly=undefined;window.location.hash='#sec-credit';credit.open=false;events.hashchange();flush();if(!credit.open||document.activeElement!==creditSummary)throw Error('Chart failure broke content navigation');
window.location.hash='#missing';events.hashchange();flush();
`, context);
console.log('PASS compact layout: initial/change hash, native stage activation, history, keyboard focus, language hash and hidden-chart resize');
