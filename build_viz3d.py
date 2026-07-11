#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成离线、自包含的 Marble 数学前置依赖图 3D 交互可视化(纯 vanilla JS + SVG,零依赖)。
- 3D 力导向布局(x,y,z)
- 自动旋转;拖拽改变视角,滚轮缩放
- 大气透视景深:远的节点变小变淡;按深度排序保证遮挡正确
- 点击节点 -> 查看详情 + 追溯前置依赖链
界面全部中文化;正文/名称/理由优先用 _tr/zh_overrides.json 的机翻,缺失时回退英文。
"""
import json, pathlib

ROOT = pathlib.Path(__file__).parent
topics = json.load(open(ROOT/"data/topics.json"))
deps = json.load(open(ROOT/"data/dependencies.json"))
topics = topics.get("topics", topics)
deps = deps.get("dependencies", deps)

math = [t for t in topics if t.get("subject") == "Mathematics"]
mids = {t["id"] for t in math}
# 中文覆盖(机翻):若 _tr/zh_overrides.json 存在则替换正文/名称/理由,缺失回退英文
ZH = {}
_zhp = ROOT/"_tr"/"zh_overrides.json"
if _zhp.exists():
    try: ZH = json.loads(_zhp.read_text(encoding="utf-8"))
    except Exception as ex: print("!! 中文覆盖读取失败:", ex)
ZT, ZE = ZH.get("topics", {}), ZH.get("edges", {})
def _topic(t):
    ov = ZT.get(t["id"], {})
    return {"id":t["id"],"name":ov.get("name", t.get("name","")),"domain":t.get("domain",""),"type":t.get("type",""),
            "a0":t.get("ageRangeStart"),"a1":t.get("ageRangeEnd"),"c":round((t.get("centrality",0) or 0),3),
            "desc":ov.get("description", t.get("description","")),"evidence":ov.get("evidence", t.get("evidence",[])),
            "prompt":ov.get("assessmentPrompt", t.get("assessmentPrompt","")),"standards":t.get("standards",[])}
NODES = [_topic(t) for t in math]
def _edge(e):
    k = f'{e["topicId"]}>{e["prerequisiteId"]}'
    return {"s":e["topicId"],"t":e["prerequisiteId"],"k":e.get("strength","soft"),"r": ZE.get(k, e.get("reason",""))}
EDGES = [_edge(e) for e in deps if e["topicId"] in mids and e["prerequisiteId"] in mids]
print(f"中文覆盖:课题 {len(ZT)}/{len(math)}, 理由 {len(ZE)}/{len(EDGES)}")
json_blob = json.dumps({"nodes":NODES,"edges":EDGES}, ensure_ascii=False)

DOMAINS = sorted({n["domain"] for n in NODES})
PAL = ["#e45756","#4c78a8","#f58518","#72b7b2","#54a24b","#eeca3b","#b279a2","#ff9da6","#9d755d","#bab0ac","#72b7b2","#d67177"]
DCOL = {d:PAL[i%len(PAL)] for i,d in enumerate(DOMAINS)}
DOMAIN_COLORS = json.dumps(DCOL, ensure_ascii=False)

# 领域 / 类型 / 依赖强度 中英映射(数据 key 仍用英文,显示用中文)
DOMAIN_ZH = {
  "Addition & Subtraction":"加减法","Multiplication & Division":"乘除法","Geometry":"几何",
  "Measurement":"测量","Fractions":"分数","Number Representation & Place Value":"数的表示与位值",
  "Mathematical Thinking":"数学思维","Algebra":"代数","Data & Statistics":"数据与统计",
  "Ratio & Proportion":"比与比例","Probability":"概率","Counting & Cardinality":"计数与基数",
}
TYPE_ZH = {"CONCEPTUAL":"概念性","PROCEDURAL":"程序性","REPRESENTATIONAL":"表征性","LANGUAGE":"语言性","META":"元认知"}
DOMAIN_ZH_JS = json.dumps(DOMAIN_ZH, ensure_ascii=False)
TYPE_ZH_JS = json.dumps(TYPE_ZH, ensure_ascii=False)

HTML = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Marble · 数学知识图谱 3D</title>
<style>
:root{--bg:#070a0f;--panel:#11161d;--ink:#e6edf3;--dim:#8b949e;--edge:#2a313a;--accent:#58a6ff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 -apple-system,"PingFang SC","Microsoft YaHei",Segoe UI,Roboto,sans-serif;display:flex;flex-direction:column;height:100vh;overflow:hidden}
header{padding:9px 16px;background:var(--panel);border-bottom:1px solid var(--edge);display:flex;gap:14px;align-items:center;flex-wrap:wrap}
header h1{font-size:15px;margin:0;font-weight:600}
header .sub{color:var(--dim);font-size:12px}
.ctrl{display:flex;gap:8px;align-items:center;font-size:12px;color:var(--dim)}
select,input,button{background:#0d1117;color:var(--ink);border:1px solid var(--edge);border-radius:6px;padding:4px 8px;font-size:12px}
.hint{margin-left:auto;color:var(--dim);font-size:11px}
.main{flex:1;display:flex;min-height:0}
#graph{flex:1;position:relative;cursor:grab;background:radial-gradient(circle at 50% 45%,#101a2e 0%,var(--bg) 75%)}
#graph:active{cursor:grabbing}
#side{width:340px;background:var(--panel);border-left:1px solid var(--edge);padding:14px;overflow:auto;flex-shrink:0}
#side h2{margin:0 0 4px;font-size:14px;line-height:1.35}
#side .badge{display:inline-block;font-size:10px;padding:2px 6px;border-radius:10px;margin:2px 4px 2px 0;background:#21262d;color:var(--dim)}
#side .sect{margin-top:10px}
#side .sect b{color:var(--accent);font-size:11px;letter-spacing:.02em}
#side ul{margin:4px 0;padding-left:18px} #side li{margin:2px 0}
#side .chain .row{display:flex;gap:6px;align-items:flex-start;padding:2px 0;font-size:12px}
#side .chain .ind{color:var(--dim);white-space:nowrap}
#side .empty{color:var(--dim);font-size:13px}
.legendbar{position:absolute;left:14px;bottom:12px;background:rgba(17,22,29,.85);padding:8px 10px;border-radius:8px;border:1px solid var(--edge);max-width:55%;display:flex;gap:8px;flex-wrap:wrap;font-size:11px}
.legendbar span{display:inline-flex;align-items:center;gap:4px}
.legendbar i{width:9px;height:9px;border-radius:50%;display:inline-block}
svg{display:block}
svg .edge{fill:none;transition:stroke .12s,stroke-width .12s}
svg .edge.hi{stroke:var(--accent)!important;stroke-width:2.6}
svg .node{stroke:#fff;cursor:pointer}
svg .node.hi{stroke:#fff;stroke-width:2.6}
.credit{position:absolute;right:14px;bottom:12px;background:rgba(17,22,29,.85);padding:6px 9px;border-radius:8px;border:1px solid var(--edge);font-size:10px;color:var(--dim);max-width:46%;line-height:1.5}
.credit a{color:var(--accent)}
</style></head><body>
<header>
  <div><h1>Marble · 数学知识图谱 <span style="color:var(--accent)">3D</span></h1><div class="sub" id="sub">加载中…</div></div>
  <div class="ctrl">领域 <select id="dom"><option value="">全部</option></select></div>
  <div class="ctrl">起始年龄 <select id="age"><option value="0">不限</option><option>4</option><option>5</option><option>6</option><option>7</option><option>8</option><option>9</option><option>10</option><option>11</option></select></div>
  <div class="ctrl"><label><input type="checkbox" id="soft" checked> 软依赖</label></div>
  <div class="ctrl"><label><input type="checkbox" id="spin" checked> 自动旋转</label></div>
  <div class="ctrl"><label><input type="checkbox" id="labels"> 显示名称</label></div>
  <div class="ctrl"><button id="reheat">重新布局</button></div>
  <div class="hint">拖拽=旋转 · 滚轮=缩放 · 单击=详情 · 双击=只看路径 · 双击空白=全部</div>
</header>
<div class="main">
  <div id="graph"><div class="legendbar" id="legend"></div><div class="credit">数据:<a href="https://withmarble.com" target="_blank">Marble Skill Taxonomy</a> v1 · © Generative Spark, Inc. · ODbL 1.0 + CC BY-SA 4.0<br>中文为机翻·未经人工校对,仅供参考</div></div>
  <aside id="side"><div class="empty">点击节点查看详情并追溯前置依赖链。</div></aside>
</div>
<script>
const DATA=__DATA__, DCOL=__DCOL__, DZ=__DZ__, TZ=__TZ__, SVGNS='http://www.w3.org/2000/svg';
const dz=d=>DZ[d]||d, tz=t=>TZ[t]||t, SK={hard:'硬',soft:'软'};
const EMPTY_HTML='<div class="empty">点击节点查看详情并追溯前置依赖链。</div>';
const NMAP=new Map(DATA.nodes.map(n=>[n.id,n]));
const PREREQ=new Map(), UNLOCK=new Map();
DATA.edges.forEach(e=>{(PREREQ.get(e.s)||PREREQ.set(e.s,[]).get(e.s)).push(e);(UNLOCK.get(e.t)||UNLOCK.set(e.t,[]).get(e.t)).push(e);});
function esc(s){return (s==null?'':''+s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function ancestors(id,seen=new Set()){let out=[];for(const e of (PREREQ.get(id)||[])){if(seen.has(e.t))continue;seen.add(e.t);out.push({e,up:ancestors(e.t,seen)});}return out;}
function flatten(tree,depth,out){for(const b of tree){out.push({depth,e:b.e,name:(NMAP.get(b.e.t)||{}).name||'?'});flatten(b.up,depth+1,out);}return out;}

const domsel=document.getElementById('dom');
[...new Set(DATA.nodes.map(n=>n.domain))].sort().forEach(d=>{const o=document.createElement('option');o.value=d;o.textContent=dz(d);domsel.appendChild(o);});
const leg=document.getElementById('legend');
[...new Set(DATA.nodes.map(n=>n.domain))].sort().forEach(d=>{const s=document.createElement('span');s.innerHTML=`<i style="background:${DCOL[d]}"></i>${dz(d)}`;leg.appendChild(s);});

const graph=document.getElementById('graph');
const svg=document.createElementNS(SVGNS,'svg');svg.setAttribute('width','100%');svg.setAttribute('height','100%');graph.appendChild(svg);
let W=graph.clientWidth,H=graph.clientHeight,CX=W/2,CY=H/2;
function fit(){W=graph.clientWidth;H=graph.clientHeight;CX=W/2;CY=H/2;svg.setAttribute('viewBox',`0 0 ${W} ${H}`);}
window.addEventListener('resize',fit);fit();
const gE=document.createElementNS(SVGNS,'g'), gN=document.createElementNS(SVGNS,'g'), gL=document.createElementNS(SVGNS,'g');
svg.appendChild(gE);svg.appendChild(gN);svg.appendChild(gL);

let view=[], vmap=new Map(), elist=[];
let nodeEl=new Map(), edgeEl=new Map(), nodeLab=new Map();
let selected=null;
let downNode=null;  // 鼠标按下时捕获的目标节点;若指针未拖动则在 mouseup 时选中

function buildElements(){
  gE.innerHTML='';gN.innerHTML='';nodeEl.clear();edgeEl.clear();
  const ef=document.createDocumentFragment();
  elist.forEach(e=>{const l=document.createElementNS(SVGNS,'line');
    l.setAttribute('class','edge');l.setAttribute('stroke','#2f3942');l.setAttribute('stroke-width',1);
    ef.appendChild(l);edgeEl.set(e.s+'>'+e.t,l);});
  gE.appendChild(ef);
  const nf=document.createDocumentFragment();
  view.forEach(n=>{const c=document.createElementNS(SVGNS,'circle');
    c.setAttribute('class','node');c.setAttribute('fill',DCOL[n.domain]||'#888');c.setAttribute('stroke-width',1);
    c.dataset.id=n.id;c.addEventListener('mousedown',()=>{downNode=n;});c.addEventListener('dblclick',ev=>{ev.stopPropagation();isolatePath(n);});
    nf.appendChild(c);nodeEl.set(n.id,c);});
  gN.appendChild(nf);
  gL.innerHTML='';nodeLab.clear();
  const lf=document.createDocumentFragment();
  view.forEach(n=>{const tx=document.createElementNS(SVGNS,'text');
    tx.setAttribute('text-anchor','middle');tx.setAttribute('fill','#e6edf3');
    tx.setAttribute('stroke','#070a0f');tx.setAttribute('stroke-width','2.5');tx.setAttribute('paint-order','stroke');
    tx.setAttribute('font-family','"PingFang SC",-apple-system,sans-serif');
    tx.style.pointerEvents='none';tx.textContent=n.name;lf.appendChild(tx);nodeLab.set(n.id,tx);});
  gL.appendChild(lf);
}
function select(n){
  const chain=flatten(ancestors(n.id),0,[]);
  const es=new Set(chain.map(c=>c.e.s+'>'+c.e.t));
  selected={id:n.id,es};
  const ul=(n.evidence||[]).map(x=>`<li>${esc(x)}</li>`).join('');
  document.getElementById('side').innerHTML=
    `<h2>${esc(n.name)}</h2>
     <div><span class="badge">${esc(dz(n.domain))}</span><span class="badge">${esc(tz(n.type))}</span><span class="badge">年龄 ${n.a0}–${n.a1}</span><span class="badge">中心度 ${n.c}</span></div>
     <div class="sect"><b>说明</b><div>${esc(n.desc)}</div></div>
     ${n.prompt?`<div class="sect"><b>评估提问</b><div style="color:var(--dim)">${esc(n.prompt)}</div></div>`:''}
     ${ul?`<div class="sect"><b>掌握判据</b><ul>${ul}</ul></div>`:''}
     ${(n.standards||[]).length?`<div class="sect"><b>课标对齐</b><div style="color:var(--dim);font-size:11px">${n.standards.map(esc).join(' · ')}</div></div>`:''}
     <div class="sect"><b>前置依赖链</b><div class="chain">${
       chain.length?chain.map(c=>`<div class="row"><span class="ind">${'↳ '.repeat(c.depth+1)}</span><span><span style="color:var(--dim)">[${SK[c.e.k]||c.e.k}]</span> ${esc(c.name)}<br><span style="color:var(--dim);font-size:11px">${esc(c.e.r)}</span></span></div>`).join(''):'<span class="empty">无 —— 基础知识点</span>'
     }</div></div>
     <div class="sect"><b>可解锁</b><div style="color:var(--dim)">有 ${(UNLOCK.get(n.id)||[]).length} 个微课题依赖于此</div></div>`;
}
let isolated=null;  // 双击节点后:只显示该节点及其全部前置依赖
function isolatePath(n){
  const ids=new Set([n.id]);
  (function add(id){for(const e of (PREREQ.get(id)||[])){if(!ids.has(e.t)){ids.add(e.t);add(e.t);}}})(n.id);
  isolated=ids;filter();select(n);alpha=1;
}
function resetIsolation(){if(!isolated)return;isolated=null;filter();alpha=1;}

// ---- 相机 + 点击/拖拽判定 ----
// 自动旋转每帧都在移动节点屏幕坐标,普通 click 事件(要求 mousedown/mouseup 落在同一元素)不可靠。
// 改为:按下时记录目标节点,松开时若指针几乎没动则选中 —— 把"选中"和"移动的目标"解耦。
// svg 的 mousedown 用捕获阶段,确保在节点的冒泡处理之前先运行(先置空再赋值 downNode)。
let yaw=0.6, pitch=0.35, zoom=1.0, autoSpin=true;
let dragging=false, lastX=0, lastY=0, totalMove=0;
svg.addEventListener('mousedown',e=>{dragging=true;lastX=e.clientX;lastY=e.clientY;totalMove=0;downNode=null;},true);
window.addEventListener('mousemove',e=>{if(!dragging)return;const dx=e.clientX-lastX,dy=e.clientY-lastY;totalMove+=Math.abs(dx)+Math.abs(dy);if(totalMove>4){yaw+=dx*0.006;pitch=Math.max(-1.4,Math.min(1.4,pitch+dy*0.006));}lastX=e.clientX;lastY=e.clientY;});
window.addEventListener('mouseup',()=>{if(!dragging)return;dragging=false;if(totalMove<5){if(downNode)select(downNode);else{selected=null;document.getElementById('side').innerHTML=EMPTY_HTML;}}downNode=null;});
svg.addEventListener('wheel',e=>{e.preventDefault();zoom*=Math.exp(-e.deltaY*0.0012);zoom=Math.max(0.3,Math.min(4,zoom));},{passive:false});

function filter(){
  const dom=domsel.value, age=+document.getElementById('age').value, soft=document.getElementById('soft').checked;
  let vs=DATA.nodes.filter(n=>(!dom||n.domain===dom)&&(n.a0>=age));
  if(isolated) vs=vs.filter(n=>isolated.has(n.id));
  const vids=new Set(vs.map(n=>n.id));
  view=vs;vmap=new Map(vs.map(n=>[n.id,n]));
  elist=DATA.edges.filter(e=>vids.has(e.s)&&vids.has(e.t)&&(soft||e.k!=='soft'));
  vs.forEach(n=>{const r=120+Math.random()*120,th=Math.acos(2*Math.random()-1),ph=Math.random()*Math.PI*2;
    n.x=r*Math.sin(th)*Math.cos(ph);n.y=r*Math.sin(th)*Math.sin(ph);n.z=r*Math.cos(th);n.vx=0;n.vy=0;n.vz=0;});
  document.getElementById('sub').textContent=isolated?`已隔离路径:${vs.length} 个节点 · 双击空白处显示全部`:`${vs.length} 个微课题 · ${elist.length} 条前置依赖边`;
  selected=null;document.getElementById('side').innerHTML=EMPTY_HTML;
  buildElements();
}
// ---- 3D 力导向 ----
let alpha=1;
function step(){
  if(alpha<0.01){alpha=0;return;}
  // MINR2 封顶 1/d^2 奇异点;MAXV 限制发散速度 -> 防止大 N 时爆炸
  const REP=5200,LEN=40,K=0.018,GRAV=0.010,DAMP=0.84,MINR2=140,MAXV=38;
  for(let i=0;i<view.length;i++)for(let j=i+1;j<view.length;j++){
    const a=view[i],b=view[j];let dx=b.x-a.x,dy=b.y-a.y,dz=b.z-a.z,d2=dx*dx+dy*dy+dz*dz;
    if(d2<MINR2)d2=MINR2;const d=Math.sqrt(d2);
    const f=REP/d2*alpha,fx=f*dx/d,fy=f*dy/d,fz=f*dz/d;a.vx-=fx;a.vy-=fy;a.vz-=fz;b.vx+=fx;b.vy+=fy;b.vz+=fz;}
  for(const e of elist){const a=vmap.get(e.s),b=vmap.get(e.t);if(!a||!b)continue;let dx=b.x-a.x,dy=b.y-a.y,dz=b.z-a.z,d2=Math.max(dx*dx+dy*dy+dz*dz,MINR2),d=Math.sqrt(d2);const f=(d-LEN)*K*alpha,fx=f*dx/d,fy=f*dy/d,fz=f*dz/d;a.vx+=fx;a.vy+=fy;a.vz+=fz;b.vx-=fx;b.vy-=fy;b.vz-=fz;}
  for(const n of view){n.vx-=n.x*GRAV*alpha;n.vy-=n.y*GRAV*alpha;n.vz-=n.z*GRAV*alpha;n.vx*=DAMP;n.vy*=DAMP;n.vz*=DAMP;
    let sp=Math.sqrt(n.vx*n.vx+n.vy*n.vy+n.vz*n.vz);if(sp>MAXV){const s=MAXV/sp;n.vx*=s;n.vy*=s;n.vz*=s;}
    n.x+=n.vx;n.y+=n.vy;n.z+=n.vz;}
  alpha*=0.985;
}
// ---- 投影 + 渲染 ----
const FOV=720, DIST=1100;
function render(){
  if(autoSpin && !dragging) yaw+=0.0022;
  const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
  const proj=new Map(); let zmin=Infinity,zmax=-Infinity;
  for(const n of view){
    const x=n.x*cy-n.z*sy, z=n.x*sy+n.z*cy, y=n.y;
    const y2=y*cp-z*sp, z2=y*sp+z*cp;
    const f=FOV/(FOV+z2+DIST);
    proj.set(n.id,{sx:CX+x*f*zoom, sy:CY-y2*f*zoom, f, z2});
    if(z2<zmin)zmin=z2; if(z2>zmax)zmax=z2;
  }
  const dzr=(zmax-zmin)||1;
  for(const e of elist){const l=edgeEl.get(e.s+'>'+e.t);if(!l)continue;const a=proj.get(e.s),b=proj.get(e.t);if(!a||!b)continue;
    l.setAttribute('x1',a.sx);l.setAttribute('y1',a.sy);l.setAttribute('x2',b.sx);l.setAttribute('y2',b.sy);
    const dt=((a.z2+b.z2)/2-zmin)/dzr, hi=selected&&selected.es.has(e.s+'>'+e.t);
    l.setAttribute('stroke',hi?'#58a6ff':'#2f3942');l.setAttribute('stroke-width',hi?2.6:1);l.setAttribute('opacity',(0.55-0.45*dt).toFixed(2));}
  const order=view.slice().sort((p,q)=>proj.get(q.id).z2-proj.get(p.id).z2);
  for(const n of order){const c=nodeEl.get(n.id);if(!c)continue;const p=proj.get(n.id);const dt=(p.z2-zmin)/dzr;
    const r=(3+(n.c||0)*11)*(1.7-1.0*dt)*Math.sqrt(zoom);
    c.setAttribute('cx',p.sx);c.setAttribute('cy',p.sy);c.setAttribute('r',Math.max(1,r));
    c.setAttribute('opacity',(1-0.62*dt).toFixed(2));
    c.classList.toggle('hi',!!(selected&&selected.id===n.id));
    gN.appendChild(c);}
  for(const n of view){const tx=nodeLab.get(n.id);if(!tx)continue;const p=proj.get(n.id);const dt=(p.z2-zmin)/dzr;
    const r=(3+(n.c||0)*11)*(1.7-1.0*dt)*Math.sqrt(zoom);
    tx.setAttribute('x',p.sx);tx.setAttribute('y',p.sy-r-4);
    tx.setAttribute('font-size',(8.5*Math.sqrt(zoom)).toFixed(1));
    tx.setAttribute('opacity',(1-0.62*dt).toFixed(2));}
}
function loop(){step();render();requestAnimationFrame(loop);}
svg.addEventListener('dblclick',()=>resetIsolation());
domsel.onchange=()=>{isolated=null;filter();alpha=1;};
document.getElementById('age').onchange=()=>{isolated=null;filter();alpha=1;};
document.getElementById('soft').onchange=()=>{filter();alpha=1;};
document.getElementById('spin').onchange=function(){autoSpin=this.checked;};
const labelsCb=document.getElementById('labels');
function syncLabels(){gL.style.display=labelsCb.checked?'':'none';}
labelsCb.onchange=syncLabels;syncLabels();
document.getElementById('reheat').onclick=()=>{alpha=1;};
domsel.value='Addition & Subtraction';
filter();alpha=1;loop();
</script></body></html>
"""
out = ROOT/"viz3d.html"
out.write_text(HTML.replace("__DATA__", json_blob).replace("__DCOL__", DOMAIN_COLORS)
                    .replace("__DZ__", DOMAIN_ZH_JS).replace("__TZ__", TYPE_ZH_JS), encoding="utf-8")
print(f"已生成 {out} ({out.stat().st_size//1024} KB) · 节点={len(NODES)} 边={len(EDGES)}")
