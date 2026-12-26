const $=id=>document.getElementById(id)
const names={type:"Gamme",air:"Air (K)",process:"Procédé (K)",rpm:"Rotation (tr/min)",torque:"Couple (Nm)",wear:"Usure (min)",load:"Charge",power:"Puissance",delta:"Écart thermique"}
const modes={HDF:"Dissipation thermique",OSF:"Surcharge mécanique",PWF:"Puissance",TWF:"Usure de l’outil",RNF:"Panne aléatoire"}
const presets=[['L',302.1,309.8,1250,64,213],['M',298.1,308.6,1551,42.8,0],['H',300,311,1490,42,242]]
const keys=Object.keys(names).slice(0,6)
const pct=x=>(100*x).toFixed(1).replace('.',',')+' %'
const set=(id,value)=>$(id).textContent=value
let config,rows=[],visible=[],page=0,draft={},version=0
let token=location.hash.slice(1)||sessionStorage.getItem('key')
history.replaceState(null,'','/')
function fail(e){$('notice').hidden=false;set('notice',e.message);window.scrollTo(0,0)}
function action(id,fn){$(id).onclick=async()=>{
  $('notice').hidden=true;$(id).disabled=true
  try{await fn()}catch(e){fail(e)}finally{$(id).disabled=false}
}}
async function api(path,data,raw=false){
  const res=await fetch('/v1/'+path,{method:data===undefined?'GET':'POST',
    headers:{'X-API-Key':token,'Content-Type':raw?'text/csv':'application/json'},
    body:raw?data:JSON.stringify(data)})
  if(res.status===401){$('login').showModal();throw Error('Clé incorrecte')}
  if(!res.ok){const problem=await res.json();throw Error(typeof problem.detail==='string'?problem.detail:'Vérifie les valeurs du formulaire.')}
  return path==='sample'?res.blob():res.json()
}
function tab(i){
  document.querySelectorAll('section').forEach((el,j)=>el.hidden=i!==j)
  Array.from($('tabs').children).forEach((el,j)=>el.classList.toggle('active',i===j))
  $('notice').hidden=true
  if(i===4)$('refresh').click()
}
;['Diagnostic','Historique CSV','Assistant','Évaluation','Supervision'].forEach((label,i)=>{
  const btn=document.createElement('button');btn.textContent=label;btn.onclick=()=>tab(i);$('tabs').append(btn)
})
$('fields').innerHTML=keys.map((k,i)=>'<label>'+names[k]+(i?'<input id="'+k+'" required type="number" min="'+(i<4?0.01:0)+'" max="'+[0,500,600,10000,300,1000][i]+'" step="any">':'<select id="type" required><option value="">—</option><option>L</option><option>M</option><option>H</option></select>')+'</label>').join('')
function clearResult(){
  version++
  for(const id of ['score','life','margin','mode','status','bars','base','threshold'])set(id,'')
  set('mode','À analyser');$('dial').style.setProperty('--pct','0%')
}
$('cycle').oninput=()=>{clearResult();$('preset').selectedIndex=-1}
function fill(values){clearResult();keys.forEach((k,i)=>$(k).value=values[i]??'')}
async function run(){
  const rev=++version
  const row=Object.fromEntries(keys.map(k=>[k,k==='type'?$(k).value:Number($(k).value)]))
  const r=await api('explain',row)
  if(rev!==version)return
  set('score',pct(r.probability));set('life',r.rul_proxy_min+' min');set('margin',Number(r.threshold_min.toFixed(1))+' min')
  set('mode',modes[r.mode]||'Sous le seuil d’alerte')
  set('status',r.alert?'Alerte · '+r.mode:'Sans alerte')
  $('status').className=r.alert?'warn':''
  $('dial').style.setProperty('--tone',r.alert?'#e67839':'#008577')
  $('dial').style.setProperty('--pct',100*r.probability+'%')
  set('threshold','Seuil '+pct(config.seuil)+' · score non calibré')
  set('base','Score initial des arbres '+pct(r.base))
  const factors=Object.entries(r.contributions).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]))
  $('bars').innerHTML=factors.map(([k,v])=>'<div class="factor">'+names[k]+'<div class="track"><i style="background:'+(v>0?'#e67839':'#008577')+';width:'+Math.abs(v)*100+'%"></i></div>'+(v>0?'+':'')+(v*100).toFixed(2)+' pts</div>').join('')
}
$('cycle').onsubmit=e=>{e.preventDefault();$('notice').hidden=true;run().catch(fail)}
$('preset').onchange=()=>{fill(presets[$('preset').selectedIndex]);run().catch(fail)}
function table(id,headers,values){
  const el=document.createElement('table')
  for(const [i,row] of [headers,...values].entries()){
    const tr=el.insertRow()
    for(const v of row){const cell=document.createElement(i?'td':'th');cell.textContent=v??'—';tr.append(cell)}
  }
  $(id).replaceChildren(el)
}
function evaluate(){
  const a=config.modele,b=config.reference
  table('metrics',['Indicateur','Modèle','Règle','Objectif'],[
    ['Rappel',pct(a.rappel),pct(b.rappel),'≥ 90 %'],['Précision',pct(a.precision),pct(b.precision),'≥ 80 %'],
    ['Pannes manquées',a.pannes_manquees,b.pannes_manquees,'—'],['Fausses alertes',a.fausses_alertes,b.fausses_alertes,'—'],
    ['F1 macro isolé',a.F1_macro.toFixed(3),b.F1_macro,'≥ 0,82'],['MAE théorique (min)',a.MAE_proxy.toFixed(2),b.MAE_proxy,'≤ 8'],['R² théorique',a.R2_proxy.toFixed(4),b.R2_proxy,'≥ 0,88']])
  set('details','Objectif de rappel non atteint. Diagnostic sur 65 cas à mode unique dont 4 RNF. La règle donne directement la cible théorique de la régression.')
  $('slider').max=config.sweep.length-1
  $('slider').oninput=()=>{
    const s=config.sweep[$('slider').value]
    set('cost','Seuil '+pct(s.threshold)+' · '+s.fn+' pannes manquées · '+s.fp+' fausses alertes · coût '+s.cost+' · précision '+pct(s.precision))
  }
  $('reset').onclick=()=>{$('slider').value=config.sweep.findIndex(s=>s.threshold===config.seuil);$('slider').oninput()}
  $('reset').click()
}
async function load(file){
  if(!file||file.size>2000000)throw Error('Choisis un CSV de 2 Mo maximum.')
  set('summary','Analyse en cours…');$('csvView').hidden=true
  try{rows=await api('csv',file,true)}catch(e){set('summary','Import interrompu');throw e}
  rows.forEach((r,i)=>r.cycle=i+1)
  $('csvView').hidden=false
  set('summary',rows.length+' cycles · '+rows.filter(r=>r.alert).length+' alertes · Score de panne par cycle')
  view(0)
}
function view(n){
  visible=rows.filter(r=>!$('only').checked||r.alert)
  page=Math.max(0,Math.min(n,Math.ceil(visible.length/25)-1))
  const fields=['cycle',...keys,'probability','mode','threshold_min']
  table('table',['Cycle',...keys.map(k=>names[k]),'Score','Mode','Marge (min)'],visible.slice(page*25,page*25+25).map(r=>fields.map(k=>k==='probability'?pct(r[k]):r[k])))
  set('page',visible.length?(page+1)+' / '+Math.ceil(visible.length/25):'Aucun cycle')
  $('chart').innerHTML='<polyline stroke="#008577" stroke-width="1.5" fill="none" points="'+visible.map((r,i)=>[i*960/Math.max(1,visible.length-1),98-r.probability*96].join(',')).join(' ')+'"/><path stroke="#e67839" stroke-dasharray="5 3" d="M0 '+(98-96*config.seuil)+'h960"/>'
}
$('file').onchange=()=>load($('file').files[0]).catch(fail)
action('sample',async()=>load(await api('sample')))
$('only').onchange=()=>view(0);$('prev').onclick=()=>view(page-1);$('next').onclick=()=>view(page+1)
action('export',()=>{
  if(!visible.length)throw Error('Sélection vide')
  const cols=Object.keys(visible[0]),a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([[cols,...visible.map(r=>cols.map(k=>r[k]))].map(line=>line.join(',')).join('\n')],{type:'text/csv'}))
  a.download='cycles.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
})
async function ask(parse){
  $('transfer').hidden=true
  set('answer','Recherche en cours…')
  try{
    const r=await api(parse?'extract':'ask',{text:$('question').value,ai:$('ai').checked})
    if(parse){
      draft=r.fields
      set('answer',Object.entries(draft).map(([k,v])=>names[k]+' : '+v).join(' · ')+' — '+(r.missing.length?'À compléter : '+r.missing.map(k=>names[k]).join(', '):'Relevé complet. Vérifie les valeurs.'))
      $('transfer').hidden=false
    }else set('answer',r.answer+(r.sources.length?' [Fiche '+r.sources[0]+']':''))
  }catch(e){set('answer',e.message)}
}
action('ask',()=>ask(false));action('parse',()=>ask(true))
$('demo').onclick=()=>{$('question').value='Gamme L, air 302,1 K, procédé 309,8 K, vitesse 1250 tr/min, couple 64 Nm, usure 213 min.';$('transfer').hidden=true}
$('question').oninput=()=>$('transfer').hidden=true
$('transfer').onclick=()=>{fill(keys.map(k=>draft[k]));$('preset').selectedIndex=-1;tab(0)}
action('refresh',async()=>{
 const m=await api('monitor')
 set('lat',m.p95_ms+' ms · '+m.requests+' requêtes · '+m.cycles+' cycles individuels')
 if(m.cycles<20)set('drift','La détection de dérive s’active après 20 cycles individuels.')
 else table('drift',['Mesure','Écart à l’entraînement (σ)','Signal'],Object.entries(m.drift).map(([k,v])=>[names[k],v.toFixed(2),Math.abs(v)>1?'À examiner':'Stable']))
})
async function connect(){
  config=await api('report')
  sessionStorage.setItem('key',token);$('login').close()
  set('logout',(config.role==='admin'?'Responsable':'Opérateur')+' · Quitter')
  $('tabs').lastChild.hidden=config.role!=='admin'
  $('docs').replaceChildren()
  for(const [k,v] of Object.entries(config.docs)){
    const d=document.createElement('details'),s=document.createElement('summary');s.textContent=k;d.append(s,v);$('docs').append(d)
  }
  tab(0);evaluate();fill(presets[0]);await run()
}
$('logout').onclick=()=>{sessionStorage.removeItem('key');location.reload()}
$('auth').onsubmit=e=>{e.preventDefault();token=$('password').value.trim();$('password').value='';connect().catch(e=>set('error',e.message))}
if(token)connect().catch(fail);else $('login').showModal()

