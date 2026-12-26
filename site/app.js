"use strict";
const {cards,items,sources,manual,desks,taxonomy:tax,updated}=window.DATA;
const repo="https://github.com/Sebastian-Bian/ai-research-observatory";
const user="https://github.com/Sebastian-Bian/", lab=user+"frontier-ai-lab/blob/main/lessons/";
const lessons="00-start 01-history 02-probability 03-learning 04-transformer 05-pretrain 06-systems 07-alignment 08-reasoning 09-agents 10-multimodal 11-evaluation 12-frontier".split(" ");
const names="起点诊断 发展史 条件概率 反向传播 Transformer 预训练 训练系统 偏好对齐 推理与验证 检索与智能体 多模态 可信评估 前沿拆解".split(" ");
const HOME="https://sebastian-bian.github.io/ai-research-observatory/";
const qAtlas="https://sebastian-bian.github.io/quant-research-observatory/";
const $=q=>document.querySelector(q);
const $$=q=>[...document.querySelectorAll(q)];
const e=t=>String(t??"").replace(/[<>"'&]/g,x=>({"<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;","&":"&amp;"})[x]);
const icons={
 search:"M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6",save:"M6 3h12a1 1 0 0 1 1 1v17l-7-4.5L5 21V4a1 1 0 0 1 1-1Z",
 arrow:"M4 12h16m-6-6 6 6-6 6",go:"M6 18 18 6M7 6h11v11",left:"m15 6-6 6 6 6",right:"m9 6 6 6-6 6",close:"M5 5l14 14M19 5 5 19",
 news:"m12 2 2.8 7.2L22 12l-7.2 2.8L12 22l-2.8-7.2L2 12l7.2-2.8Z",
 bolt:"M14 2 3 14h8l-1 8 11-13h-8l1-7Z",check:"m4 12 5 5L20 6",clock:"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0Zm-9-5v5l3 2",
 compare:"M9 4H3v16h6zM21 4h-6v16h6z",note:"M14 3H4v18h16V9Zm0 0v6h6M8 13h8m-8 4h5",share:"M8.5 12a5 5 0 0 1 5-5h4a5 5 0 0 1 0 10H16M15.5 12a5 5 0 0 1-5 5h-4a5 5 0 0 1 0-10H8",
 chart:"M3 3v18h18M6 15l5-6 4 3 6-8",down:"M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
 book:"M12 6C9 3 5 3 2 4v15q5-2 10 1 5-3 10 1V4q-6-2-10 2Zm0 0v14",
 layers:"m2 7 10-5 10 5-10 5Zm0 5 10 5 10-5M2 17l10 5 10-5",
 filter:"M4 6h7m4 0h5M4 18h3m4 0h9M11 4v4h4V4zM7 16v4h4v-4z"
};
const ico=(k,size=18,fill=false)=>`<svg aria-hidden="true" viewBox="0 0 24 24" width="${size}" height="${size}" stroke-width="1.8" fill="${fill?"currentColor":"none"}" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[k]}"/></svg>`;
const ext=(url,label,cls="link")=>`<a class="${cls}" href="${e(url)}" target="_blank" rel="noopener noreferrer">${e(label)}${ico('go',15)}</a>`;
const jump=(path,title,cls="link")=>`<a href="#${e(path)}" class="${cls}">${e(title)}${ico('arrow',16)}</a>`;
const dateText=d=>d?d.replaceAll("-","."):"日期未提供";
const human=s=>s?new Date(Date.parse(s)+28800000).toISOString().slice(0,16).replace("T"," "):"暂无成功记录";
const lessonLink=no=>ext(lab+lessons[+no]+".md","第 "+no+" 课 · "+names[+no]);
const nav={home:"前沿总览",models:"模型发布",library:"研究文库",qf:"AI × QF",sources:"信息源"};
const src=new Map(sources.map(s=>[s.id,s]));
const all=cards.concat(items);
const byId=new Map(all.map(r=>[r.id,r]));
const org=p=>p.org||src.get(p.source)?.name||p.source;
const href=p=>p.links?.[0].url||p.url;
const ttl=p=>p.original||p.title;
const num=n=>n.toLocaleString("en-US");
const from=Date.parse(updated);
const stale=Date.now()-from>43200000;
const health=sources.filter(x=>x.ok).length;
const sinceDays=(d,n)=>d?.length===10 && (Date.parse(updated.slice(0,10))-Date.parse(d))/86400000<n;
const byDate=(a,b)=>b.date.localeCompare(a.date);
const read=p=>!!p.summary;
const badge=p=>`<span class="badge b${tax.kind.indexOf(p.kind)}">${e(p.kind)}</span>`;
const qftext=p=>read(p)?p.relevance==="直接研究"?"金融原题":p.relevance==="可迁移"?"迁移假设":"通用技术":p.qf.length?"金融线索":"自动分类";
let state={saved:{},notes:{},checked:{},seen:{},pick:[]},timer;
const storeKey="ai-atlas-reader-1";
try{const v=JSON.parse(localStorage.getItem(storeKey));if(v)state={...state,...v}}catch{}
const obj=id=>byId.get(id)||(Object.hasOwn(state.saved,id)?state.saved[id]:null);
const selected=()=>state.pick.map(obj).filter(Boolean);
function toast(message){
  $("#toast").textContent=message;$("#toast").classList.add("on");clearTimeout(timer);
  timer=setTimeout(()=>$("#toast").classList.remove("on"),2150);
}
function persist(){
  try{localStorage.setItem(storeKey,JSON.stringify(state));return true}
  catch{toast("浏览器无法保存，请导出笔记备份");return false}
}
function exportData(){
  const data={exported:new Date().toISOString(),...state};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
  const a=document.createElement("a");a.download="ai-atlas-notes-"+updated.slice(0,10)+".json";a.href=url;a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1500)
}
const saved=id=>!!state.saved[id];
const picked=id=>state.pick.includes(id);
function saveButton(p){
  const s=saved(p.id),t=s?"取消收藏":"收藏";
  return `<button class="ghost mark ${s?"on":""}" data-save="${p.id}" aria-label="${t} · ${e(p.title)}" aria-pressed="${s}" title="${t}">${ico("save",18,s)}</button>`;
}
function compareButton(p){
  return `<button class="ghost pick ${picked(p.id)?"on":""}" data-pick="${p.id}" aria-pressed="${picked(p.id)}" title="${picked(p.id)?"移出对比":"加入对比"}" aria-label="对比 · ${e(p.title)}">${ico("compare",17)}</button>`;
}
function header(){
  $("#nav").innerHTML=Object.entries(nav).map(([k,v])=>`<a ${view===k?'aria-current="page"':''} href="#${k}">${v}</a>`).join("");
  $("#actions").innerHTML=`<a class="quick" href="#library?focus=1" aria-label="搜索全部内容">${ico("search",19)}<span>搜索</span><kbd>/</kbd></a>
  <a class="pair ${view==="compare"?"on":""}" href="#compare" aria-label="对比清单">${ico("compare")}<span>对比</span>${selected().length?'<b>'+selected().length+'</b>':""}</a>
  <a class="shelf ${view==="saved"?"on":""}" href="#saved" aria-label="我的收藏">${ico("save")}<span>我的收藏</span></a>`;
  document.title=(nav[view]||({saved:"我的收藏",compare:"对比清单"}[view])||"前沿总览")+" · AI Atlas";
}
function heading(title,sub,extra=""){
  return `<div class="pagehead"><div><h1>${title}</h1><p>${sub}</p></div>${extra}</div>`;
}
const btnTitle=(ic,t,more="")=>`<div class="between section-h"><h2>${ico(ic,20)}${t}</h2>${more}</div>`;
const noData=(t,h)=>`<div class="empty"><strong>${t}</strong><p>${h}</p></div>`;
const tabset=(name,values,current,blank="全部")=>`<div class="tabs">${["",...values].map(v=>`<button data-key="${name}" data-value="${e(v)}" aria-pressed="${(current||"")===v}">${e(v||blank)}</button>`).join("")}</div>`;
function card(p,thumb=true){
  const n=tax.kind.indexOf(p.kind), tags=p.tasks?.length?p.tasks:p.topics;
  return `<div class="article ${thumb?"":"flat"}">
    ${thumb?`<a class="pic" href="#read/${p.id}" aria-label="阅读 · ${e(p.title)}">${tile(n,p.id.charCodeAt(0)+p.id.length)}</a>`:""}
    <div class="copy"><div class="meta">${badge(p)} <span>${e(org(p))}</span><time>${dateText(p.date)}</time>${state.seen[p.id]?'<span class="seen">已读</span>':""}</div>
    <h3><a href="#read/${p.id}">${e(p.title)}</a></h3>
    <p>${e(p.summary)}</p>
    <div class="labels">${p.qf.length?`<span class="fin">${qftext(p)} · ${e(p.qf[0])}</span>`:""}${tags.slice(0,2).map(t=>`<span>${e(t)}</span>`).join("")}</div>
    </div><div class="mini">${saveButton(p)}${compareButton(p)}</div></div>`;
}
function candidate(p,small=false){
  return `<div class="brief ${small?"compact":""}"><div>
    <div class="meta">${small?"":badge(p)}<span>${e(org(p))}</span><time>${dateText(p.date)}</time></div>
    <a class="brief-title" href="#read/${p.id}">${e(p.title)}</a>
    ${small?"":`<div class="labels">${p.qf.length?`<span class="fin">线索 · ${e(p.qf.join(" / "))}</span>`:""}${[...p.mods,...p.topics].slice(0,3).map(t=>`<span>${e(t)}</span>`).join("")}${ext(p.url,"原文")}</div>`}
  </div>${small?ico("right",15):saveButton(p)}</div>`;
}
const renderEntry=p=>read(p)?card(p):candidate(p);
const findCard=id=>byId.get(id);
let feature=0;
function heroList(){
  const newest=cards.find(p=>p.relevance==="直接研究");
  return [...new Set([newest,cards.find(p=>p.relevance==="直接研究"&&p.kind!==newest?.kind),cards.find(p=>p.kind==="模型发布"&&p.id!==newest?.id)].filter(Boolean))];
}
function hero(){
  const lead=heroList(),p=lead[feature%lead.length];
  $("#hero").innerHTML=`<canvas aria-hidden="true"></canvas><div class="hero-text">
    <div class="hero-meta"><span class="eyebrow">${ico('news',15,true)} 本期焦点</span>${e(p.org)} <i></i> ${dateText(p.date)}</div>
    <h1>${e(p.title)}</h1><p>${e(p.summary)}</p><div class="hero-links">${jump("read/"+p.id,"阅读分析","white-btn")}${jump("qf","探索 AI × QF","hero-link")}</div>
    </div><div class="pager"><button aria-label="上一条焦点" data-slide="-1">${ico("left",16)}</button><span>0${feature+1} <small>/ 0${lead.length}</small></span><button aria-label="下一条焦点" data-slide="1">${ico("right",16)}</button></div>`;
  illustrate($("#hero canvas"),feature);
}
function diverse(group,limit){
  const unique=new Set(),list=[];
  for(const row of group){if(!unique.has(org(row))){list.push(row);unique.add(org(row))}if(list.length===limit)return list}
  return list.concat(group.filter(p=>!list.includes(p))).slice(0,limit)
}
function homeList(){
  const group=filter.home||"", choices=cards.filter(p=>group==="AI × QF"?p.qf.length&&p.relevance==="直接研究":group==="其他"? !["模型发布","论文"].includes(p.kind):!group||p.kind===group);
  let featured=choices;
  if(!group){
    const preferred=[...new Set([choices.find(p=>p.kind==="模型发布"),choices.find(p=>p.kind==="论文"&&p.relevance==="直接研究"&&p.id!==heroList()[0].id),choices.find(p=>p.kind==="论文"&&!p.qf.length),choices.find(p=>p.kind==="数据与评测")].filter(Boolean))];
    featured=preferred.concat(choices.filter(p=>!preferred.includes(p)&&p.id!==heroList()[0].id));
  }
  $("#featured").innerHTML=btnTitle("book","精选研读",jump("library?mode=研读","全部 "+cards.length+" 篇"))+
    tabset("home",["AI × QF","模型发布","论文","其他"],group,"推荐")+featured.slice(0,7).map(p=>card(p)).join("")+
    `<div class="bottom-link">${jump(group==="AI × QF"?"qf":group==="模型发布"?"models":group==="论文"?"library?kind=论文&mode=研读":"library?mode=研读","进入文库")}</div>`;
}
function recent(){
  const finance=filter.recent==="AI × QF";
  const recent=diverse(items.filter(p=>!finance||p.qf.length).sort(byDate),7);
  $("#latest").innerHTML=btnTitle("bolt","最新收录",jump("library?mode=题录"+(finance?"&finance=是":""),"查看全部"))+
    tabset("recent",["AI × QF"],filter.recent,"全领域")+
    `<p class="caption">按原文日期排列，优先展示不同来源。题录待核。</p>`+recent.map(p=>candidate(p,true)).join("");
}
function home(){
  const qc=cards.filter(r=>r.relevance==="直接研究").length;
  $("#main").innerHTML=`<div class="status between"><span><i class="dot ${stale?"warn":""}"></i>${stale?"同步可能延迟 · ":""}最近同步　${human(updated)} UTC+8</span>
    <a href="#sources">${health} / ${sources.length} 源正常　·　每 4 小时采集 ${ico("right",14)}</a></div>
    <section id="hero" class="hero" aria-label="本期焦点"></section>
    <div class="metric-row">
      ${[["library?mode=题录",num(items.length),"待核题录"],["library?mode=研读",cards.length,"精选研读"],["models",cards.filter(p=>p.kind==="模型发布").length,"模型解读"],["qf?relevance=直接研究",qc,"金融原题"]].map(([url,n,name])=>`<a href="#${url}"><strong>${n}</strong>${name}${ico("right",15)}</a>`).join("")}
    </div>
    <div class="cols"><section class="panel" id="featured"></section>
      <aside><section class="panel" id="latest"></section>
        <section class="panel slim">${btnTitle("chart","金融研究任务",jump("qf","专题"))}${desks.map(d=>`<a class="desk-link" href="#qf?qf=${d.name}">${d.name}<span>${cards.filter(p=>p.qf.includes(d.name)).length} 篇 ${ico("right",14)}</span></a>`).join("")}</section>
        <section class="panel slim">${btnTitle("layers","继续学习")}<p>从技术更新回到原理，再把金融假设写成最小实验。</p>
        ${ext(user+"frontier-ai-lab","AI 课程与 CPU 实验")}${ext(qAtlas,"Quant Atlas 量化研究")}</section>
      </aside></div>`;
  hero();homeList();recent();
}

function selectBox(key,title,choices){
  return `<label><span>${title}</span><select data-field="${key}" aria-label="${title}"><option value="">${title}</option>${choices.map(v=>{
    const [value,t]=Array.isArray(v)?v:[v,v];return `<option value="${e(value)}" ${filter[key]===value?"selected":""}>${e(t)}</option>`
  }).join("")}</select></label>`;
}
const titleOf=p=>p.kind==="模型发布"?"模型解读":p.kind;
const normalize=t=>t.toLowerCase().replace(/[‐‑–—−]/g,"-").replace(/[\s-]/g,"");
const index=new Map(all.map(p=>[p.id,normalize([org(p),p.original,p.title,p.authors,p.summary,p.change,p.evidence,p.limit,p.transfer,p.test,p.kind,...p.topics,...p.mods,...p.qf,...p.tasks||[]].filter(Boolean).join(" "))]));
const constraints={models:[["kind","模型发布"]],qf:[["finance","是"]]};
function matches(p,ignore=""){
  for(const [k,v] of Object.entries({...filter,...Object.fromEntries(constraints[view]||[])})){
    if(!v||k===ignore)continue;
    if(k==="q"&&!v.trim().split(/\s+/).every(t=>(index.get(p.id)||normalize(p.title)).includes(normalize(t))))return false;
    if(["kind","relevance","level","source"].includes(k)&&p[k]!==v)return false;
    if(["topics","qf","mods","tasks"].includes(k)&&!(p[k]||[]).includes(v))return false;
    if(k==="finance"&&!p.qf.length)return false;
    if(k==="when"&&!sinceDays(p.date,Number(v)))return false;
    if(k==="mode"&&((v==="题录"&&read(p))||(v==="研读"&&!read(p))))return false;
    if(k==="org"&&org(p)!==v)return false;
    if(k==="progress"&&((v==="已读")!==!!state.seen[p.id]))return false;
  }
  return true;
}
function deskInfo(){
  const desk=desks.find(d=>d.name===filter.qf);
  const tabs=`<div class="desk-tabs">${tabset("qf",tax.qf,filter.qf,"全部任务")}</div>`;
  if(!desk)return tabs+`<div class="method intro"><h2>怎样读一条金融结论？</h2><p>选一项任务，查看基线、验收标准与反例。<b>金融原题</b>研究金融数据、市场或实际业务，<b>迁移假设</b>给出待验证的用途。两者都不代表已经验证的投资收益。</p><div class="links">${jump("compare?with=finance-search,claude-finance,numerical-grounding","对读 · 财报工作流")}${jump("compare?with=factor-llm,equity-constraints,queue-position","对读 · 从因子到成交")}${jump("compare?with=neural-deamericanisation,neural-tree,deep-hedging","对读 · 期权与对冲")}</div></div>`;
  return tabs+`<div class="method"><h2>${desk.question}</h2><div class="three">
    ${[["对照基线",desk.baseline],["验收指标",desk.metrics],["停止条件",desk.stop]].map(([t,v])=>`<section><b>${t}</b><p>${v}</p></section>`).join("")}
    </div><div class="links">${lessonLink(desk.lesson)}${ext(user+desk.repo,"关联实验")}${ext(qAtlas,"Quant Atlas")}</div></div>`;
}
function library(){
  const isq=view==="qf",model=view==="models",shelf=view==="saved";
  const allOrgs=[...new Set(cards.filter(p=>!model||p.kind==="模型发布").map(org))].sort();
  const top=model?heading("模型发布","按模型实际做的任务查找。模态包含输入和输出，生成能力单独标注。",jump("compare","打开对比","btn")):
    isq?heading("AI × QF","从一个金融问题出发，沿数据、模型和决策追到可复核的证据。",ext("qf.xml","金融 RSS","btn")):
    shelf?heading("我的收藏","收藏、笔记、已读和核查进度保存在此浏览器。更换设备或清理缓存前请导出。",`<button class="btn" id="export">${ico("down",16)}导出记录</button>`):
    heading("研究文库","可组合筛选原文、论文、工程、产品和监管动态。研读内容与自动收录分开标注。",ext(repo+"/blob/main/docs/method.md","分类与核查规则","btn"));
  const modes=`<div class="between mode">${tabset("mode",["研读","题录"],filter.mode,"全部记录")}
   <button id="reset" class="clear">清除筛选</button></div>`;
  const fields=[
    !model&&selectBox("kind","内容类型",tax.kind),
    !isq&&selectBox("mods","输入与输出",tax.mods),selectBox("topics","技术环节",tax.topics),
    !isq&&selectBox("qf","金融任务",tax.qf),
    filter.mode!=="题录"&&selectBox("relevance","金融关联",[["直接研究","金融原题"],["可迁移","迁移假设"],["通用","通用技术"]].filter(r=>!isq||r[0]!=="通用")),
    selectBox("when","原文时间",[["7","近 7 天"],["30","近 30 天"],["90","近 90 天"],["365","近一年"]]),
    filter.mode!=="题录"&&selectBox("level","核查范围",tax.level),
    filter.mode!=="题录"&&selectBox("org","研读机构或作者",allOrgs),
    filter.mode!=="研读"&&selectBox("source","自动收录来源",sources.map(s=>[s.id,s.name])),
    shelf&&selectBox("progress","阅读进度",["已读","未读"])
  ].filter(Boolean).join("");
  $("#main").innerHTML=top+
    (isq?deskInfo():"")+
    (model?`<div class="task">${tabset("tasks",tax.tasks.filter(t=>cards.some(c=>c.kind==="模型发布"&&c.tasks?.includes(t))),filter.tasks,"全部能力")}</div>`:"")+
    `<div class="panel filter">${modes}<label class="input">${ico("search",19)}<input type="search" id="search" autocomplete="off" aria-label="搜索标题、机构、作者与研读内容" placeholder="搜索模型、论文、机构或实验，例如 订单簿、DeepSeek、agent…" value="${e(filter.q||"")}"></label>
    <div class="fields">${fields}</div>
    ${filter.finance?'<button data-key="finance" data-value="" class="token">仅金融线索与研读 ×</button>':""}
    </div>
    <div class="between result-tools"><span id="totals" role="status"></span>${selectBox("order","默认顺序",[["date","按原文日期"],["seen","新收录题录优先"],["qf","金融原题优先"]])}</div>
    <section class="panel" id="results"></section>`;
  results();
  $("#search").oninput=ev=>{filter.q=ev.target.value;shown=16;syncUrl();results()};
  $("#reset").onclick=()=>{filter={};shown=16;syncUrl();library()};
  if(shelf)$("#export").onclick=exportData;
  if(filter.focus){$("#search").focus();delete filter.focus;syncUrl()}
}
function results(){
  const savedRows=Object.keys(state.saved).reverse().map(obj).filter(Boolean);
  const rows=(view==="saved"?savedRows:all).filter(p=>matches(p));
  const reviews=rows.filter(read).length;
  const prioritize=p=>p.relevance==="直接研究"?3:p.relevance==="可迁移"?2:p.qf.length?1:0;
  if(filter.order==="date")rows.sort(byDate);
  else if(filter.order==="seen")rows.sort((a,b)=>(b.seen||"").localeCompare(a.seen||"")||byDate(a,b));
  else if(filter.order==="qf")rows.sort((a,b)=>prioritize(b)-prioritize(a)||byDate(a,b));
  else if(view==="qf")rows.sort((a,b)=>Number(read(b))-Number(read(a))||prioritize(b)-prioritize(a)||byDate(a,b));
  $("#totals").textContent=`${num(rows.length)} 条结果　·　研读 ${reviews}　/　题录 ${num(rows.length-reviews)}`;
  const none=view==="saved"&&!savedRows.length?noData("还没有收藏","用书签按钮保留记录，写笔记时也会自动收藏。"):noData("暂无匹配结果","尝试清除筛选。能力、金融关联、核查范围和研读机构仅适用于研读记录。");
  let last=-1;
  $("#results").innerHTML=!rows.length?none:rows.slice(0,shown).map(p=>{
    const sep=last!==Number(read(p))&&!filter.order&&view!=="saved"?`<div class="separator">${read(p)?"精选研读 · AI 辅助核查":"自动题录 · 关键词分类，待查原文"}</div>`:"";
    last=Number(read(p));
    return sep+renderEntry(p)+(view==="saved"&&state.notes[p.id]?`<div class="excerpt">我的笔记　${e(state.notes[p.id])}</div>`:"");
  }).join("")+(rows.length>shown?`<div class="bottom-link"><button class="btn" id="more">继续加载 · 还剩 ${num(rows.length-shown)} 条</button></div>`:"");
  if($("#more"))$("#more").onclick=()=>{shown+=20;results()};
}
function compare(){
  const list=filter.with?filter.with.split(",").map(obj):selected();
  const fields=[["发布日期",r=>dateText(r.date)+" · "+e(r.org)],["原始资料",r=>ext(href(r),r.level+" · "+r.original)],["能力与模态",r=>e((r.tasks||r.mods).join(" / ")||"未指定")],
   ["核心变化",r=>e(r.change)],["证据与口径",r=>e(r.evidence)],["不能推出",r=>e(r.limit)],["金融关联",r=>qftext(r)+" · "+e(r.qf.join(" / ")||"无指定任务")],
   ["迁移判断",r=>e(r.transfer)],["最小检验",r=>e(r.test)]];
  const pickers=[0,1,2].map((n)=>`<label><span>对照 ${n+1}</span><select data-column="${n}" aria-label="对照 ${n+1}"><option value="">选择一项研读</option>${cards.map(c=>`<option value="${c.id}" ${list[n]?.id===c.id?"selected":list.includes(c)?"disabled":""}>${e(c.title)}</option>`).join("")}</select></label>`).join("");
  $("#main").innerHTML=heading("并排对比","最多选择三份研读。先核对任务、版本、工具与成本，再判断数字是否可比。",jump("library?mode=研读","挑选研读","btn"))+
    `<div class="panel choices"><div class="examples"><strong>对比示例</strong>${[["模型与推理","gpt-63-astra,claude-56,gemini-4-neon"],["财报工作流","finance-search,claude-finance,numerical-grounding"],["预测到执行","factor-llm,equity-constraints,queue-position"],["训练方法","training-stages,distillation-order,synthetic-warmup"],["视频生成","seedance-25,omni-12-flash"]].map(([t,ids])=>`<button data-set="${ids}">${t}</button>`).join("")}<button data-set="">清空</button></div><div class="three">${pickers}</div></div>`+
    (list.length?`<div class="panel matrix"><table><thead><tr><th>比较维度</th>${list.map(c=>`<th><a href="#read/${c.id}">${e(c.title)} ${ico("go",15)}</a></th>`).join("")}</tr></thead><tbody>${fields.map(([t,fn])=>`<tr><th>${t}</th>${list.map(c=>`<td>${fn(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`:noData("选择上方示例开始","也可直接用三个下拉框，或点击任意研读旁的对比图标。"));
  $$("[data-column]").forEach(s=>s.onchange=()=>{const v=list.map(p=>p.id);v[+s.dataset.column]=s.value;setCompare(v.filter(Boolean))});
}
function setCompare(a){
  delete filter.with;history.replaceState(null,"","#compare");
  state.pick=[...new Set(a)].filter(id=>read(byId.get(id)||{})).slice(0,3);persist();header();compare()
}
function sourcePage(){
  const onManual=filter.channel==="手查入口";
  let list=onManual?manual:sources;
  const groups=[...new Set(list.map(s=>s.group))];
  if(filter.group)list=list.filter(x=>x.group===filter.group);
  const detail=s=>onManual?
    `<div class="src-card">${ext(s.url,s.name)}<p>${e(s.focus)}</p></div>`:
    `<div class="src-card"><div class="between">${ext(s.home,s.name)}<span class="health ${s.ok?"":"down"}">${s.ok?"正常":"未成功"}</span></div>
     <p>上次成功　${human(s.success)}<br>本轮匹配　${s.count||0} 条 ${!s.ok?" · "+e(s.error):""}</p>
     <div class="between">${ext(s.url,"采集入口")}${jump("library?mode=题录&source="+encodeURIComponent(s.id),"浏览题录")}</div></div>`;
  $("#main").innerHTML=heading("信息源与同步","自动采集和手查入口分列。时间采用 UTC+8。",ext(repo+"/actions/workflows/atlas.yml","运行日志","btn"))+
    `<div class="method"><h2>${health} / ${sources.length} 个自动源正常　·　${manual.length} 个手查入口</h2>
    <p>快照时间 ${human(updated)}。计划每 4 小时运行，任务可能延迟。失败时保留旧记录。匹配数包含跨源重复与已研读文献，零条表示筛选后无匹配。手查入口可与自动源属于同一机构。</p>
    <div class="links">${ext(repo+"/blob/main/docs/sources.md","收录范围与盲区")}${ext(repo+"/blob/main/docs/method.md","分类规则")}${ext("feed.xml","全部 RSS")}${ext("qf.xml","金融 RSS")}</div></div>
    <div class="between mode">${tabset("channel",["手查入口"],filter.channel,"自动采集")}${selectBox("group","全部分组",groups)}</div>`+
    groups.map(g=>{const a=list.filter(s=>s.group===g);return a.length?`<h2 class="cat">${e(g)} <small>${a.length}</small></h2><div class="three">${a.map(detail).join("")}</div>`:""}).join("");
}

let view="home",filter={},shown=16,opened=null,originHash="",dirty=false;
const dialog=$("#reader");
const checks=["找到原文、日期和具体版本","核对输入、基线和计算预算","核验样本时点与评价指标","想过成本、失败条件或反例"];
function readerTools(p){
  return `<div class="read-actions">${saveButton(p)}${read(p)?compareButton(p):""}
    <button class="ghost" id="copy" title="复制公开链接" aria-label="复制公开链接">${ico("share")}</button>
    <button class="ghost" id="close" aria-label="关闭">${ico("close",21)}</button></div>`;
}
function openRecord(p){
  opened=p;
  const full=read(p),related=desks.filter(d=>p.qf.includes(d.name));
  const sections=[["技术变化",p.change],["证据与比较",p.evidence],["适用边界",p.limit],
    [p.qf.length?"量化金融视角":"如何迁移",p.transfer],["最小验证实验",p.test]];
  const details=full?`<p class="lead">${e(p.summary)}</p>
    ${sections.map(([title,body],i)=>`<section class="rblock s${i}"><h3>${title}</h3><p>${e(body)}</p>${i===1&&p.id==="financial-world-models"?'<div id="protocol"></div>':""}</section>`).join("")}
    <section class="rblock"><h3>原文与证据</h3>
     <div class="refs">${p.links.map(l=>ext(l.url,l.name)).join("")}</div>
     <p class="caption">AI 辅助研读，核对范围为${e(p.level)}${p.level==="正文"?"中的相关段落或表格":""}。结果取自标注的材料，验证方案供独立复核。${p.level==="摘要"?"仅掌握摘要，细节以全文为准。":""}</p>
    </section>`:
    `<p class="lead">这是按关键词分组的自动题录。尚未核对方法和结论，分类可能有误。</p>
     <section class="rblock"><h3>核查起点</h3><p>${p.authors?e(p.authors)+"<br>":""}收录于 ${human(p.seen)} UTC+8</p>
     <div class="refs">${ext(p.url,"查看原始资料")}</div>
     <p>${related.length?e(related[0].question+" "+related[0].baseline):"这次变化来自训练数据、模型架构，还是推理时额外调用的工具？先找到固定其他条件的对照，再核对适用范围。"}</p></section>`;
  dialog.innerHTML=`<div class="rbar between"><div class="meta">${badge(p)}<span>${full?"研读 · "+e(p.level):"待核题录"}</span></div>${readerTools(p)}</div>
    <article><div class="meta">${e(org(p))}　${dateText(p.date)}</div><h2 id="rt">${e(p.title)}</h2>
    ${full?`<div class="original">${ext(href(p),p.original)}</div>`:""}
    <div class="labels"><span class="${p.qf.length?'fin':''}">${qftext(p)}</span>${[...new Set([...(p.tasks||[]),...p.mods,...p.topics])].map(v=>`<span>${e(v)}</span>`).join("")}</div>
    ${details}
    <div class="links further">${related.map(d=>jump("qf?qf="+d.name,d.name)).join("")}${lessonLink(p.lesson||related[0]?.lesson||"12")}${full?jump("compare","对比清单"):""}</div>
    <section class="journal"><div class="between"><h3>我的复核记录</h3>
    <button id="seen" class="btn" aria-pressed="${!!state.seen[p.id]}">${state.seen[p.id]?"已读 · 撤销":"标为已读"}</button></div>
    <div class="checks">${checks.map((t,i)=>`<label><input type="checkbox" data-check="${i}" ${state.checked[p.id]?.includes(i)?"checked":""}>${t}</label>`).join("")}</div>
    <textarea id="notes" rows="4" aria-label="我的笔记" placeholder="写下证据出处、尚未解决的问题或一个实验…">${e(state.notes[p.id]||"")}</textarea>
    <p id="persist" class="caption">笔记与勾选会自动收藏，仅存于当前浏览器。可在「我的收藏」导出。</p></section>
    </article>`;
  if($("#protocol"))protocolChart();
  if(!dialog.open)dialog.showModal();
  dialog.scrollTop=0;
  document.title=p.title+" · AI Atlas";
  $("#close").onclick=closeRecord;
  $("#seen").onclick=ev=>{
    if(state.seen[p.id])delete state.seen[p.id];else state.seen[p.id]=true;
    ev.currentTarget.textContent=state.seen[p.id]?"已读 · 撤销":"标为已读";
    ev.currentTarget.setAttribute("aria-pressed",!!state.seen[p.id]);persist();dirty=true
  };
  function updateNote(){
    state.saved[p.id]=p;
    state.checked[p.id]=$$("[data-check]:checked").map(c=>+c.dataset.check);
    state.notes[p.id]=$("#notes").value;
    $("#persist").textContent=persist()?"已收藏，记录已保存到此浏览器。":"本地保存失败，请及时导出。";
    dirty=true;updateTools(p);
  }
  $("#notes").oninput=updateNote;
  $$("[data-check]").forEach(c=>c.onchange=updateNote);
  $("#copy").onclick=async ev=>{
    const button=ev.currentTarget,link=HOME+"#read/"+p.id;
    try{await navigator.clipboard.writeText(link);button.innerHTML=ico("check");button.title="已复制"}
    catch{window.prompt("复制公开链接",link)}
  };
}
function updateTools(p){
  $$(`[data-save="${p.id}"]`).forEach(b=>b.outerHTML=saveButton(p));
  $$(`[data-pick="${p.id}"]`).forEach(b=>b.outerHTML=compareButton(p));
}
const keys="home recent mode q topics qf kind mods when org relevance level tasks source order finance progress channel group focus".split(" ");
function syncUrl(){
  const pairs=new URLSearchParams(Object.entries(filter).filter(([,v])=>v));
  if(view==="models"&&!filter.mode)pairs.set("mode","全部");
  history.replaceState(null,"","#"+view+(pairs.size?"?"+pairs:""));
}
function render(){
  header();
  if(view==="home")home();
  else if(view==="compare")compare();
  else if(view==="sources")sourcePage();
  else library();
}
function closeRecord(){
  if(originHash)history.back();
  else location.hash="home";
}
dialog.addEventListener("cancel",ev=>{ev.preventDefault();closeRecord()});
dialog.addEventListener("click",ev=>{
  const b=dialog.getBoundingClientRect();
  if(ev.target===dialog&&(ev.clientX<b.left||ev.clientX>b.right||ev.clientY<b.top||ev.clientY>b.bottom))closeRecord();
});
function route(ev){
  const hash=location.hash||"#home",at=hash.indexOf("?");
  const path=hash.slice(1,at<0?undefined:at);
  const params=new URLSearchParams(at<0?"":hash.slice(at+1));
  if(path.startsWith("read/")){
    const id=path.slice(5),p=/^[a-z0-9-]+$/.test(id)&&obj(id);
    if(!$("#main").querySelector(".hero,.pagehead"))render();
    originHash=ev?.oldURL?new URL(ev.oldURL).hash||"#home":"";
    if(p){openRecord(p);return}
    toast("此题录已更新或已归档，可在文库重新搜索");
    location.replace("#library");return;
  }
  if(dialog.open){
    dialog.close();opened=null;
    if(hash===originHash){
      const y=scrollY;
      if(dirty)render();else header();
      dirty=false;scrollTo(0,y);return;
    }
  }
  view=[...Object.keys(nav),"saved","compare"].includes(path)?path:"home";
  filter=Object.fromEntries([...params].filter(([key])=>keys.includes(key)));
  if(view==="models"&&!params.has("mode"))filter.mode="研读";
  if(view==="compare"&&params.has("with")){
    const ids=[...new Set(params.get("with").split(","))].filter(id=>read(byId.get(id)||{})).slice(0,3);
    if(ids.length)filter.with=ids.join(",");
  }
  if(filter.mode==="全部")delete filter.mode;
  shown=16;dirty=false;
  render();scrollTo(0,0);
}
function choose(key,value){
  if(!keys.includes(key))return;
  if(key==="channel")delete filter.group;
  if(key==="mode"&&value==="题录")for(const k of ["org","level","relevance","tasks"])delete filter[k];
  if(key==="mode"&&value==="研读")delete filter.source;
  if(["tasks","org","level","relevance"].includes(key)&&value){filter.mode="研读";delete filter.source}
  if(key==="source"&&value){filter.mode="题录";for(const k of ["org","level","relevance","tasks"])delete filter[k]}
  if(value)filter[key]=value;else delete filter[key];
  shown=16;syncUrl();
  if(key==="home")homeList();
  else if(key==="recent")recent();
  else if(view==="sources")sourcePage();
  else library();
  const active=$$(".tabs [aria-pressed=true]").find(b=>b.dataset.key===key);
  if(active)active.parentElement.scrollLeft=Math.max(0,active.offsetLeft-active.parentElement.offsetLeft-10);
}
document.addEventListener("change",ev=>{
  const k=ev.target.dataset.field;
  if(k)choose(k,ev.target.value)
});
document.addEventListener("click",ev=>{
  const button=ev.target.closest("button");if(!button)return;
  const d=button.dataset;
  if(d.key)choose(d.key,d.value);
  if(d.slide){const n=heroList().length;feature=(feature+Number(d.slide)+n)%n;hero()}
  if(d.set!==undefined)setCompare(d.set.split(","));
  const p=obj(d.pick||d.save);
  if(!p)return;
  if(d.save){
    if(saved(p.id))delete state.saved[p.id];else state.saved[p.id]=p;
    if(persist()&&!opened)toast(saved(p.id)?"已加入我的收藏":"已移出收藏，笔记保留在导出记录中");
  }else if(d.pick){
    if(picked(p.id))state.pick=state.pick.filter(k=>k!==p.id);
    else if(selected().length>=3){if(opened)dialog.querySelector(".rbar .meta").textContent="已满 3 项，请先移出一项。";toast("最多对比三份研读，请先移出一项");return}
    else state.pick.push(p.id);
    if(persist()&&!opened)toast(picked(p.id)?"已加入对比清单":"已移出对比清单");
  }
  dirty=true;updateTools(p);
  if(!opened){header();if(view==="saved")results()}
  if(opened&&d.save)$("#persist").textContent=saved(p.id)?"已收藏。可在「我的收藏」导出记录。":"已取消收藏，已写的笔记仍保留在导出记录中。";
});
document.addEventListener("keydown",ev=>{
  if(ev.key!=="/"||ev.metaKey||ev.ctrlKey||ev.altKey||ev.target.matches("input,textarea,select")||dialog.open)return;
  ev.preventDefault();
  if($("#search"))$("#search").focus();else location.hash="library?focus=1";
});
window.addEventListener("hashchange",route);
route();


// Read the reported aggregates in context. No interpolation between protocols.
function protocolChart(pooled=false){
  const host=$("#protocol");
  const set=pooled?[5.93,6.84,2.54]:[8.55,6.81,7.43];
  const groups=["金融世界模型","冻结收益预测器","直接优化夏普率"];
  const ref=pooled?"表 4":"表 3";
  const top=Math.max(...set);
  host.innerHTML=`<div class="between"><strong>净夏普率随口径怎样变化？</strong><small>${ref} · 流动性较好的美股</small></div>
  <div class="tabs"><button data-protocol="0" aria-pressed="${!pooled}">逐年平均 · 日内</button><button data-protocol="1" aria-pressed="${pooled}">十年合并 · 日频</button></div>
  <div aria-live="polite">${groups.map((g,i)=>`<div class="meas ${set[i]===top?"best":""}"><span>${g}</span><i><b style="width:${set[i]*10}%"></b></i><strong>${set[i].toFixed(2)}</strong></div>`).join("")}
  <p class="caption">${pooled?"同一方法内先统一总敞口，再平均模型仓位，拼接 2015–2024 年的日收益。收益预测组领先。":"用 15 分钟盈亏计算每年的年化净夏普率，再跨年份和随机种子取平均。世界模型领先。"} 两组同时改变了仓位合并方式与统计口径，无法据此分离各自影响。${ext("https://arxiv.org/html/2612.41421v1#A3.T"+(pooled?4:3),"核对"+ref)}</p></div>`;
  host.querySelectorAll("button").forEach(b=>b.onclick=()=>{protocolChart(b.dataset.protocol==="1");host.querySelector('[aria-pressed=true]').focus({preventScroll:true})});
}
