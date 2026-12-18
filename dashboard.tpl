<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>LinkedIn Desk · Workspace</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f6ef;color:#153e32;font:15px/1.5 Arial,sans-serif}main{width:min(1120px,92%);margin:auto;padding:25px 0}
header,section,nav,footer{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{padding-bottom:22px;border-bottom:1px solid #cedad3}b{letter-spacing:-.7px;font-size:20px}i{font:bold 19px Georgia;background:#143e31;color:#dafa9a;padding:7px 11px;border-radius:9px;margin-right:9px}
small{font:12px monospace;text-transform:uppercase;letter-spacing:1px}h1{font:normal clamp(40px,5vw,64px) Georgia;letter-spacing:-3px;margin:26px 0}
h2{font-size:18px;letter-spacing:-.5px;margin:0 0 16px}#stats,#panels{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}
article{padding:23px;border-radius:18px;background:white;border:1px solid #dae2da;min-width:0;overflow-wrap:anywhere}
article strong{display:block;font:43px Georgia;margin-top:6px}#stats article:first-child{background:#164b39;color:#e3ffb1}
#panels{grid-template-columns:1.15fr 1fr;margin:16px 0}button,select,input{font:inherit;color:inherit;border:1px solid #cedad3;border-radius:24px;padding:9px 16px;background:white;max-width:100%}
button,select{cursor:pointer}button[aria-pressed=true]{background:#174e3d;color:#fff}button:hover{background:#ddedce}nav{justify-content:flex-start;gap:6px}nav button{font-size:14px}
p{color:#557165;margin:8px 0}.line{display:flex;align-items:center;justify-content:space-between;gap:12px;border-top:1px solid #e5ebe6;padding:12px 0}mark{background:#e6f4d6;color:#235141;border-radius:16px;padding:5px 12px;font-size:13px;white-space:nowrap}
#chart{display:flex;align-items:end;height:132px;gap:10px;margin:10px 0}.bar{background:#80aa8b;border-radius:7px 7px 0 0;flex:1;min-height:2px}.bar:last-child{background:#175641}.bar:hover{background:#b5df73}
#list{margin:15px 0;padding-block:10px}summary{cursor:pointer}details{padding:13px 0;border-bottom:1px solid #e3ebe4}details:last-child{border:0}details p{white-space:pre-wrap}footer{font-size:13px;color:#597465}
@media(max-width:760px){#stats{grid-template-columns:repeat(2,1fr);gap:8px}#panels{grid-template-columns:1fr}article{padding:15px}input{width:100%}header small{font-size:10px}}
</style>
<main><header><b><i>D</i>LinkedIn Desk</b><small>Local snapshot / 2.0</small></header>
<section><h1>Workspace</h1><select aria-label="Channel" id="channel"><option value="">All channels</option><option value="linkedin">LinkedIn</option><option value="instagram">Instagram</option><option value="x">X</option></select></section>
<div id="stats"></div><div id="panels">
<article><h2>Impressions by day</h2><div id="chart"></div><section id="range"></section></article>
<article><h2>Next follow-ups</h2><div id="due"></div></article></div>
<section><nav aria-label="Records"></nav><input type="search" placeholder="Search records" aria-label="Search records"></section>
<article id="list"></article><footer>Generated from your local records. Run dashboard again to refresh.<span>Private data · Keep this file local</span></footer></main>
<script type="application/json" id="data">@DATA@</script>
<script>
const $=s=>document.querySelector(s),data=JSON.parse($('#data').textContent);
const add=(parent,tag,label,cls)=>{let el=document.createElement(tag);el.textContent=label??'';if(cls)el.className=cls;parent.append(el);return el};
let active='calendar';
const channel=r=>!r.channel||!$('#channel').value||r.channel===$('#channel').value;
const order=(a,b)=>(a.day||'').localeCompare(b.day||'');
const title=r=>r.name||r.title||r.label||r.body||data.drafts.find(d=>d.id===r.draft)?.body||'Draft';
function list(){
 const q=$('input').value.toLowerCase(),box=$('#list');box.replaceChildren();
 document.querySelectorAll('nav button').forEach(btn=>btn.setAttribute('aria-pressed',btn.textContent.toLowerCase()===active));
 for(const r of data[active].filter(channel).sort(order)){
  const body=Object.entries(r).map(([k,v])=>k.replaceAll('_',' ')+': '+(v??'—')).join('\n');
  if(!(body+' '+title(r)).toLowerCase().includes(q))continue;
  const item=add(box,'details');add(item,'summary',[r.day,r.channel,title(r).slice(0,80),r.stage||r.status].filter(Boolean).join('  ·  '));
  add(item,'p',r.draft?title(r)+'\n\n'+body:body);
 }
 if(!box.children.length)add(box,'p','No matching records.');
}
for(const name of ['Calendar','Drafts','Jobs','Contacts','Metrics']){
 const b=add($('nav'),'button',name);b.onclick=()=>{active=name.toLowerCase();$('input').value='';list()};
}
function draw(){
 const rows=data.metrics.filter(channel),days={},stats=$('#stats');stats.replaceChildren();
 let views=0,events=0;
 for(const r of rows){views+=r.impressions;events+=r.reactions+r.comments+r.reposts;days[r.day]=(days[r.day]||0)+r.impressions}
 const rate=views&&rows.every(r=>r.impressions)?(100*events/views).toFixed(2)+'%':'—';
 for(const [k,v] of [['Impressions',views.toLocaleString()],['Interaction rate',rate],['Planned posts',data.calendar.filter(channel).filter(r=>['ready','planned'].includes(r.status)).length],['Open jobs',data.jobs.filter(r=>r.stage!=='closed').length]]){
 const a=add(stats,'article');add(a,'small',k);add(a,'strong',v)}
 const keys=Object.keys(days).sort().slice(-14),chart=$('#chart'),range=$('#range');chart.replaceChildren();range.replaceChildren();
 const max=Math.max(1,...keys.map(k=>days[k]));
 for(const k of keys){const bar=add(chart,'div','','bar');bar.style.height=(100*days[k]/max)+'%';bar.title=k+' · '+days[k];bar.tabIndex=0;bar.setAttribute('aria-label',bar.title)}
 if(keys.length){add(range,'small',keys[0]);add(range,'small',keys.at(-1))}else add(chart,'p','Import post metrics to see a trend.');
 list()
}
const next=[...data.contacts,...data.jobs].map(r=>({...r,day:r.due||r.follow_up})).filter(r=>r.day&&r.stage!=='closed').sort(order).slice(0,4);
for(const r of next){const line=add($('#due'),'div','','line');add(line,'span',title(r));add(line,'mark',r.day)}
if(!next.length)add($('#due'),'p','No follow-ups scheduled.');
$('#channel').onchange=draw;$('input').oninput=list;draw();
</script></html>
