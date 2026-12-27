import {icon,color,symbols} from './icons.js'
import {atlas} from './atlas.js'
const $=id=>document.getElementById(id),esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const fmt=n=>n.toLocaleString('en-US'),pop=$('popup'),dialog=$('panel'),search=$('search')
for(const k of ['menu','settings','glass','fold','plus','minus','full','fit','layers','add','undo','redo','info'])$(k).innerHTML=icon(k)
let toastId
function tell(msg,delay=2700){clearTimeout(toastId);$('toast').textContent=msg;$('toast').hidden=false;if(delay)toastId=setTimeout(()=>$('toast').hidden=true,delay)}
async function api(path,body){
 let r=await fetch('/'+path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
 if(!r.ok)throw Error((await r.text()).slice(0,160))
 return r.json()
}
const offsets=fetch('/data/spacing.bin').then(r=>r.ok?r.arrayBuffer():null).then(bytes=>bytes&&new Float64Array(bytes)).catch(()=>null)
const [data,groups,geo,rules,initial,seed]=await Promise.all(['markers','categories','regions','completion'].map(k=>api('data/'+k+'.json')).concat(api('state'),offsets)).catch(e=>{tell('Cannot load local files. '+e,0);throw e})
let {state:S,rev}=initial,dirty=false,sending=false,conflict=false,saveId,placing=false,rows,byId,byCat,list,map,opened,timer
if(innerWidth<820&&rev===0)S.closed=true
async function flush(){
 if(sending||!dirty||conflict)return
 dirty=false;sending=true
 try{rev=(await api('save',{state:S,rev})).rev}
 catch(e){dirty=true;conflict=e.message.includes('changed');tell('Save pending. '+e.message,0)}
 finally{sending=false;if(dirty&&!conflict)setTimeout(flush,250)}
}
function save(later=false){dirty=true;clearTimeout(saveId);saveId=setTimeout(flush,later?220:0)}
function finish(){if(dirty&&!conflict)navigator.sendBeacon('/save',new Blob([JSON.stringify({state:S,rev:rev+(sending?1:0)})],{type:'application/json'}))}
window.addEventListener('pagehide',finish)
window.addEventListener('beforeunload',e=>{if(conflict){e.preventDefault();e.returnValue=true}})
document.onvisibilitychange=()=>{if(document.hidden)flush();else clock()}
const eligible=m=>m.score&&(!m.score.startsWith('sea-')||S.version==='current')
let link={},synced=new Set(),scope=''
const manualKey=id=>scope+id,checked=id=>synced.has(id)||!!S.found[manualKey(id)]
const automatic=m=>synced.has(m.id)||(S.mode==='required'&&rules.equivalents[m.id]?.some(id=>synced.has(id)))
const inScope=a=>scope?a.ids[0].startsWith(scope):!a.ids[0].startsWith('slot/')
function found(m){return checked(m.id)||(S.mode==='required'&&!!rules.equivalents[m.id]?.some(checked))}
const active=c=>!S.hidden[S.mode].includes(c)
function model(){
 rows=data.concat(S.custom)
 byId=new Map(rows.map(m=>[m.id,m]))
 byCat=new Map()
 for(let m of rows){
  if(S.mode==='required'&&!eligible(m))continue
  for(const cat of S.mode==='all'?[m.cat,...(m.also||[])]:[m.cat]){
   if(!byCat.has(cat))byCat.set(cat,[])
   byCat.get(cat).push(m)
  }
 }
 list={...groups,'Personal':S.cats.map(c=>c.name)}
}
function update(){
 const visible=[...new Set([...byCat].filter(([k])=>active(k)).flatMap(([,v])=>v))],n=visible.length,f=visible.filter(found).length
 $('numbers').textContent=fmt(f)+' / '+fmt(n)
 $('percent').textContent=(f===n&&n?100:n?Math.min(99.9,Math.round(1000*f/n)/10):0)+'%'
 document.querySelector('.track i').style.width=(n?f/n*100:0)+'%'
 $('undo').disabled=!S.undo.some(inScope);$('redo').disabled=!S.redo.some(inScope)
 map.set(visible,rows)
 for(const b of document.querySelectorAll('.row')){
  const a=byCat.get(b.dataset.cat)||[]
  const count=a.filter(found).length
  const small=b.querySelector('small'),text=count+' / '+a.length
  if(small.textContent!==text)small.textContent=text
  b.classList.toggle('complete',a.length>0&&count===a.length)
  const on=active(b.dataset.cat)
  if(b.getAttribute('aria-pressed')!==String(on)){
   b.classList.toggle('off',!on);b.setAttribute('aria-pressed',on);b.querySelector('i').textContent=on?'✓':''
  }
 }
 for(const group of document.querySelectorAll('.group')){
  const items=list[group.dataset.group].flatMap(cat=>byCat.get(cat)||[])
  group.querySelector('h3').classList.toggle('complete',items.length>0&&items.every(found))
 }
 if(search.value)results()
}
function sidebar(){
 model();document.body.classList.toggle('closed',S.closed)
 for(let k of ['all','required'])$(k).classList.toggle('active',k===S.mode)
 const div=$('categories'),scroll=div.scrollTop;div.replaceChildren()
 for(const [name,all] of Object.entries(list)){
  const cats=all.filter(k=>S.mode==='all'||byCat.has(k))
  if(!cats.length)continue
  const group=document.createElement('div'),fold=S.fold.includes(name)
  group.className='group';group.dataset.group=name
  group.innerHTML='<h3><button>'+icon(fold?'next':'down')+'<span class="categoryName">'+esc(name)+'</span></button><button class="switch" title="Toggle group">'+icon('eye')+'</button></h3>'
  group.querySelector('button').onclick=()=>{S.fold=fold?S.fold.filter(x=>x!==name):[...S.fold,name];sidebar();save()}
  group.querySelector('.switch').onclick=()=>visibility(cats,!cats.every(active))
  if(!fold)for(const cat of cats){
   let b=document.createElement('button'),v=byCat.get(cat),custom=S.cats.find(c=>c.name===cat)
   b.className='row';b.dataset.cat=cat;b.style.setProperty('--c',custom?.color||color(cat))
   b.innerHTML=icon(custom?.icon||cat)+'<span class="categoryName">'+esc(cat)+'</span><small></small><i></i>'
   if(!v)b.title='No verified placements in this dataset'
   b.onclick=()=>visibility([cat],!active(cat));group.append(b)
   if(cat==='Achievement'){
    const btn=document.createElement('button')
    btn.className='ledger';btn.onclick=ledger;btn.textContent='All 56 achievements →';group.append(btn)
   }
  }
  div.append(group)
 }
 update();div.scrollTop=scroll
}
function visibility(cats,on){
 if(on)map.restore()
 const set=new Set(S.hidden[S.mode])
 for(let cat of cats)on?set.delete(cat):set.add(cat)
 S.hidden[S.mode]=[...set];close();update();save()
}
function close(){pop.hidden=true;opened=null}
function mode(k){map.restore();S.mode=k;close();sidebar();save()}
$('all').onclick=()=>mode('all');$('required').onclick=()=>mode('required')
$('menu').onclick=()=>{S.closed=!S.closed;document.body.classList.toggle('closed',S.closed);save()}
$('show').onclick=()=>visibility(Object.values(list).flat(),true)
$('hide').onclick=()=>visibility(Object.values(list).flat(),false)
$('fold').onclick=()=>{S.fold=S.fold.length?[]:Object.keys(list);sidebar();save()}
const categoryLabel=m=>[m.cat,...(m.also||[])].join(' · ')
function confidence(m,n=0){
 const level=m.confidence?.[n]
 return level?'<span class="level '+level.toLowerCase()+'">'+(level==='Confirmed'?'● ':'≈ ')+esc(level)+'</span>':''
}
function surveyInfo(m,n){
 const ref=m.measuredLocal?.[n],basis=m.siteEvidence?.[n]||m.evidence
 const pct=(x,y)=>esc(x)+'% from left · '+esc(y)+'% from bottom'
 let html=''
 const point=m.display?.[n]?.point||m.pos[n]
 if(m.locator?.[n])html+='<p class="roomCoords">'+esc(m.locator[n])+' · Map XY '+esc(point.join(', '))+'</p>'
 const photo=m.photos?.[n]
 if(photo){
  html+='<details class="reveal"><summary>'+(photo.adjusted?'Adjusted from screenshot':'Compare screenshot pins')+'</summary><p>Estimated from room outlines. Icon identity and interaction point remain uncertain. A pin may be across a wall.</p>'
  for(const [i,p] of photo.refs.entries()){
   const time=p.time.replace(/(..)(..)(..)/,'$1:$2:$3')
   html+='<p>'+esc(time+' · '+p.symbol+' · '+p.point.join(', '))+' <button class="btn photoJump" data-photo="'+i+'">Locate</button></p>'
  }
  if(photo.adjusted)html+='<p>Previous XY '+esc(photo.previous.join(', '))+' <button class="btn photoJump" data-photo="previous">Locate</button></p>'
  html+='</details>'
 }
 if(basis)html+='<p class="basis">'+esc(basis)+'</p>'
 if(ref)html+='<p class="roomCoords"><strong>'+esc(ref[0])+'</strong><br>'+pct(ref[1],ref[2])+'</p>'
 if(m.revealRefs?.length)html+='<details class="reveal"><summary>Reveal areas in this room ('+m.revealRefs.length+')</summary><p>Relative positions of the revealed areas. The entrances may be elsewhere.</p>'+m.revealRefs.map(([x,y],i)=>'<p>'+pct(x,y)+(m.revealXY?.[i]?' <button class="btn refJump" data-ref="'+i+'">Locate</button>':'')+'</p>').join('')+'</details>'
 return html
}
function hit(p,extra=''){
 const m=p.m
 return '<button class="hit"><span style="color:'+esc(m.color||color(m.cat))+'">'+icon(m.icon||m.cat)+'</span><span>'+esc(m.name)+'<small>'+esc(categoryLabel(m))+' · '+esc(p.n?m.other[p.n-1][0]:m.region)+esc(extra)+(m.confidence?' · '+confidence(m,p.n):'')+'</small></span><b>'+(found(m)?'✓':'')+'</b></button>'
}
function results(){
 const q=search.value.trim().toLowerCase(),div=$('results')
 div.hidden=!q;$('categories').hidden=!!q
 if(!q){div.replaceChildren();return}
 const query=q.replace(/\bdiversos\b/g,'miscellaneous').replace(/\beaster eggs\b/g,'easter egg')
 const level=query.match(/\b(confirmed|approximate|confirmadas?|aproximadas?)\b/)?.[0]
 const term=level?query.replace(level,'').trim():query
 const wanted=level?(level.startsWith('c')?'Confirmed':'Approximate'):null
 const matches=[]
 for(const m of rows){
  if(wanted&&!m.confidence?.includes(wanted))continue
  const base=[m.name,categoryLabel(m),m.description,m.detail,...m.requirements].join(' ').toLowerCase()
  const n=m.pos.findIndex((_,i)=>{
   if(wanted&&m.confidence[i]!==wanted)return false
   const place=i?m.other[i-1]:[m.region,m.scene]
   return [base,...place,m.locator?.[i],m.measuredLocal?.[i]?.[0]].join(' ').toLowerCase().includes(term)
  })
  if(n>=0)matches.push({m,n})
 }
 matches.sort((a,b)=>Number(!a.m.name.toLowerCase().startsWith(term))-Number(!b.m.name.toLowerCase().startsWith(term)))
 div.innerHTML='<p>'+matches.length+' results across all content</p>'+matches.map(p=>hit(p)).join('')
 div.onclick=e=>{const b=e.target.closest('button');if(!b)return
 const {m,n}=matches[Array.prototype.indexOf.call(div.querySelectorAll('button'),b)]
 search.value='';results();if(!byCat.has(m.cat))mode('all')
 if(!active(m.cat)&&!m.also?.some(active))visibility([m.cat],true)
 if(innerWidth<820)$('menu').click()
 requestAnimationFrame(()=>map.focus(m,n))}
}
search.oninput=results
search.onkeydown=e=>{if(e.key==='Enter')$('results').querySelector('button')?.click()}
function record(id,val){if(val)S.found[id]=true;else delete S.found[id]}
function toggle(m){
 if(automatic(m))return tell('Checked by your save. Switch to manual mode to track separately.')
 const changes=[m.id,...(S.mode==='required'?rules.equivalents[m.id]||[]:[])].map(manualKey).filter(id=>S.found[id])
 const ids=changes.length?changes:[manualKey(m.id)],on=!changes.length
 for(let id of ids)record(id,on)
 S.undo.push({ids,on});S.undo=S.undo.slice(-600);S.redo=S.redo.filter(a=>!inScope(a))
 after()
}
function after(){
 update();save()
 if(opened){let {item,x,y}=opened;open(item,x,y)}
}
function history(from,to){
 const i=S[from].findLastIndex(inScope);if(i<0)return
 let [a]=S[from].splice(i,1)
 for(const id of a.ids)record(id,from==='redo'?a.on:!a.on)
 S[to].push(a);after()
}
$('undo').onclick=()=>history('undo','redo');$('redo').onclick=()=>history('redo','undo')
function position(x,y){
 pop.hidden=false;const w=$('map').clientWidth,h=$('map').clientHeight
 pop.style.left=Math.max(5,Math.min(w-pop.offsetWidth-5,x+pop.offsetWidth+26>w?x-pop.offsetWidth-20:x+20))+'px'
 pop.style.top=Math.max(5,Math.min(h-pop.offsetHeight-6,y-pop.offsetHeight*.42))+'px'
}
const cross='<button class="close" aria-label="Close">'+icon('close')+'</button>'
function open(item,x,y){
 opened={item,x,y}
 const {m,n=0}=item
 {
  const site=n?m.other[n-1]:[m.region,m.accuracy,m.scene]
  const isAnchor=site[1]==='Room anchor'
  pop.innerHTML=cross+'<div class="badge">'+icon(m.icon||m.cat)+esc(categoryLabel(m))+'</div><h2>'+esc(m.name)+'</h2><div>'+esc(site[0])+(m.confidence?' · '+confidence(m,n):'')+'</div><p>'+esc(isAnchor?'Approximate room location':site[1])+(site[2]?' · '+esc(site[2]):'')+'</p><p>'+esc(m.description)+'</p>'+
  (m.detail?'<p>'+esc(m.detail)+'</p>':'')+
  surveyInfo(m,n)+
  (['Interior entrance','Other entrance','Memory access'].includes(site[1])?'<p>Access point only. The interior has no mapped outline.</p>':'')+
  (m.display?.[n]?'<p>Map reference · '+esc(m.display[n].method)+'. Original XY '+esc(m.pos[n].join(', '))+'.</p>':m.outside&&!n?'<p>Source position needs verification.</p>':'')+
  (m.local&&site[1]!=='Alternate habitat'?'<p>Local reference · '+esc(m.local.fromLeft)+'% from left, '+esc(m.local.aboveBottom)+'% above bottom of scene.</p>':'')+
  (m.requirements.length?'<p>Requirements · '+esc(m.requirements.join(' · '))+'</p>':'')+
  (eligible(m)?'<p class="badge">'+(rules.groups[m.score]?'1 of '+rules.groups[m.score]+' pieces per point':'1 completion point')+'</p>':'')+
  (m.pos.length>1?'<button class="btn" id="site">Site '+(n+1)+' of '+m.pos.length+' · Next →</button>':'')+
  '<div class="flex"><button id="mark" class="'+(found(m)?'action':'btn')+'">'+(found(m)?'✓ Found · Undo':'Mark as found')+'</button>'+(m.custom?'<button id="edit" class="btn">Edit</button>':'')+'</div><h4>Personal notes</h4><textarea id="note" placeholder="Add a note…"></textarea>'
  for(const btn of pop.querySelectorAll('.photoJump'))btn.onclick=()=>{
   const photo=m.photos[n],i=btn.dataset.photo
   map.reference(...(i==='previous'?photo.previous:photo.refs[i].point))
   tell(i==='previous'?'Previous map reference':'Screenshot reference · unverified')
  }
  for(const btn of pop.querySelectorAll('.refJump'))btn.onclick=()=>{
   const [a,b]=m.revealXY[btn.dataset.ref]
   map.reference(a,b)
   tell('Measured reveal area · entrance unconfirmed')
  }
  $('note').value=S.notes[m.id]||'';$('note').oninput=e=>{S.notes[m.id]=e.target.value;save()}
  if(automatic(m)){$('mark').textContent='✓ From save';$('mark').disabled=true}
  else if(scope&&found(m))$('mark').textContent='✓ Manual · Undo'
  $('mark').onclick=()=>toggle(m)
  if($('edit'))$('edit').onclick=()=>editor(m)
  if($('site'))$('site').onclick=()=>map.focus(m,(n+1)%m.pos.length)
  pop.scrollTop=0
 }
 pop.querySelector('.close').onclick=close;position(x,y)
}
function panel(title,body){
 close();dialog.innerHTML=cross+'<h2>'+esc(title)+'</h2>'+body
 dialog.querySelector('.close').onclick=()=>dialog.close()
 if(!dialog.open)dialog.showModal()
}
function ledger(){
 const all=rules.achievements
 panel('Achievements','<p id="achCount"></p><p>Check each unlock manually. Only the 30 with a related site appear on the map. All 56 are independent of the game completion estimate.</p><div id="ledger">'+all.map(a=>'<button class="hit" data-award="'+esc(a.id)+'"><span>'+esc(a.name)+'<small>'+esc(a.description)+' · '+(a.mapped?'Mapped':'Checklist only')+'</small></span><b></b></button>').join('')+'</div>')
 function sync(){
  $('achCount').textContent=all.filter(a=>checked(a.id)).length+' of '+all.length+' unlocked'
  $('ledger').querySelectorAll('button').forEach((el,i)=>{
   const on=checked(all[i].id)
   el.setAttribute('aria-pressed',on)
   el.querySelector('b').textContent=on?'✓':'○'
   el.onclick=()=>{toggle(all[i]);sync()}
  })
 }
 sync()
}
function points(){
 const tally={}
 for(let m of data)if(eligible(m)&&(checked(m.id)||rules.equivalents[m.id]?.some(checked)))tally[m.score]=(tally[m.score]||0)+1
 return Object.entries(tally).reduce((a,[k,v])=>a+Math.floor(v/(rules.groups[k]||1)),0)+(S.version==='current'&&checked('evolution')?1:0)
}
$('progress').onclick=()=>{
 panel('Game completion','<h2>'+points()+'% <small> / '+rules[S.version]+'%</small></h2><p>Checklist estimate across all categories. The green bar counts selected map entries. This estimate uses whole sets of four Mask Shards and two Spool Fragments. Tool upgrades share a point with the base tool.</p><p>Steel Heart requires 100% and a Steel Soul finish. Speed Completion requires 100% and a finish in under 30 hours. The save percentage appears separately in Game connection. Achievements remain manual.</p>'+
 (S.version==='current'?'<p>Sea of Sorrow allows any 100 of 107 points. One is off the map. Bind after the final Captain Blueblood encounter at Hatchery Rock.</p><button id="evolve" class="action">'+(checked('evolution')?'✓ ':'')+'Evolved Seafarer Crest</button>':'')+
 '<p>Uncheck Curveclaw while it is handed in. Use the base tool marker for any equivalent upgrade in completion mode.</p><button class="btn" id="go">Show completion markers</button>')
 if($('evolve'))$('evolve').onclick=()=>{toggle({id:'evolution'});$('progress').click()}
 $('go').onclick=()=>{dialog.close();mode('required')}
}
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'){close();placing=false;$('toast').hidden=true}
 if(e.target.matches('input,select,textarea,[contenteditable]')||dialog.open)return
 const k=e.key.toLowerCase()
 if(e.ctrlKey&&['z','y'].includes(k)){e.preventDefault();$(k==='z'?'undo':'redo').click()}
 if(e.key==='/'){e.preventDefault();if(S.closed)$('menu').click();search.focus()}
})
map=atlas(geo,S.view,{seed,late:()=>S.late,found,toggle,open,close,save:()=>save(true),placing:()=>placing,place:pt=>{
 placing=false;$('toast').hidden=true
 if(pt.some((x,i)=>x<0||x>geo.bounds[i]))return tell('Choose a point inside the map.')
 editor(null,pt)
}})
sidebar()
function locate(){
 if(!/^#P\d{3}$/i.test(location.hash))return
 search.value=location.hash.slice(1);results()
 $('results').querySelector('button')?.click()
 window.history.replaceState(null,'',location.pathname)
}
window.addEventListener('hashchange',locate)
requestAnimationFrame(()=>requestAnimationFrame(locate))
if(initial.warning)tell(initial.warning,8000)
$('info').onclick=()=>panel('About this atlas','<p>Drag to pan, scroll to zoom. Click a marker for details. Right-click an individual marker to toggle it. Ctrl+Z undoes a change and Ctrl+Y redoes it. The pin button adds a personal marker.</p><p>Based on Pharloom Calculator by Albert (betorzdev). Select the layers button to inspect room contours without changing your filters or progress. Zoom in and hover a transition for the destination. Gold diamonds mark doors. Small dots indicate verified transitions. Hover a displaced icon to see the map reference. Routes can depend on story progress. Interior entrance pins locate the door, not the item inside.</p><p>Unofficial companion. Silksong and game names © Team Cherry. See the included reports for provenance, gaps and license notices.</p>')
function duration(seconds){return [Math.floor(seconds/3600),Math.floor(seconds/60)%60,Math.floor(seconds)%60].map(x=>String(x).padStart(2,'0')).join(':')}
let showRespawn=false,busy=false,lastLink='',lastData='|',polling=false
async function gameRequest(body){
 const headers={'X-Atlas':'local','Content-Type':'application/json'}
 const r=await fetch('/game',{headers,method:body?'POST':'GET',body:body?JSON.stringify(body):undefined})
 if(!r.ok)throw Error('Could not read this selection. Check the folder or save format.')
 return r.json()
}
function drawStatus(){
 const snap=link.snapshot,label=link.slots?.find(s=>s.id===link.selected)?.label
 const state=timer?.error?'Game status unknown':timer?.detected?'Game running':'Game closed'
 const live=link.status==='Synchronized'
 $('timer').classList.toggle('running',!!timer?.detected)
 $('timer').querySelector('strong').textContent=snap?duration(snap.seconds):link.connected?'Select slot':'Connect'
 $('timer').querySelector('span').innerHTML='<i></i> '+(snap?(live?'SAVE TIME':link.selected==='import'?'IMPORTED':'LAST SYNC'):state.toUpperCase())
 $('timer').title=[label,state,link.status,'Game connection'].filter(Boolean).join(' · ')
 if($('runtime'))$('runtime').textContent=duration(timer.seconds)+' / 30:00:00 · '+(timer.error?'Unavailable':timer.paused?'Paused':timer.running?'Running':'Waiting for game')
 if(!$('gameStatus'))return
 $('gameStatus').textContent=state
 $('gameStatus').classList.toggle('online',!!timer?.detected)
 $('installState').textContent=link.installed?'Installation detected':'Installation not detected'
 $('linkStatus').textContent=link.status||'Checking…'
 $('playTime').textContent=snap?duration(snap.seconds):'—'
 $('actualScore').textContent=snap?.completion!=null?snap.completion+'%':'—'
 $('syncDate').textContent=snap?'Last successful sync · '+new Date(snap.synced*1000).toLocaleString('en-US'):'No verified save yet'
 $('readings').textContent=snap?[snap.found.length+' automatic checks',snap.visits+' visited scenes',snap.areas.length+' mapped regions'].join(' · '):''
 $('lastRoom').textContent=snap?.room?'Saved respawn · '+[snap.region,snap.room].filter(Boolean).join(' / '):''
 $('savedPin').hidden=!snap?.anchor
 $('pinOn').checked=showRespawn
 $('visitedAreas').textContent=snap?.areas.join(' · ')||''
 $('areaList').hidden=!snap?.areas.length
 if($('slots')){
  const options=(link.slots||[]).map(o=>[o.id,o.label])
  if(link.selected&&!label)options.unshift([link.selected,link.selected==='import'?'Imported snapshot':'Selected slot unavailable'])
  const html='<option value="" disabled>Choose a save slot</option>'+options.map(([id,l])=>'<option value="'+esc(id)+'">'+esc(l)+'</option>').join('')
  if(html!==lastLink){$('slots').innerHTML=html;lastLink=html}
  $('slots').value=link.selected||''
  $('auto').checked=link.auto;$('auto').disabled=link.selected==='import'
 }
}
function applyLink(value){
 const rebuild=!!value.connected!==!!link.connected
 link=value
 const snap=link.snapshot,next=snap?(link.selected==='import'?'import-'+snap.fingerprint:link.selected):''
 const key=next+'|'+(snap?.fingerprint||'')
 if(lastData!==key){
  lastData=key;scope=next?'slot/'+next+'/':''
  synced=new Set(snap?.found||[])
  if(!snap?.anchor)showRespawn=false
  map.respawn(showRespawn?snap.anchor:null)
  if(opened)close()
  update()
 }
 if(rebuild&&dialog.open&&$('gameStatus'))connection()
 drawStatus()
}
async function clock(){
 if(polling||busy)return
 polling=true
 try{
  timer=await api('time')
  const value=await gameRequest()
  if(!busy)applyLink(value)
 }catch{timer={...timer,error:true};link.status='Connection unavailable';drawStatus()}
 finally{polling=false}
}
clock();setInterval(()=>{if(!document.hidden)clock()},1750)
async function action(op,payload={}){
 if(busy)return
 busy=true
 if($('linkStatus'))$('linkStatus').textContent='Checking…'
 try{applyLink(await gameRequest({op,...payload}))}
 catch(e){if($('linkStatus'))$('linkStatus').textContent=e.message;else tell(e.message)}
 finally{busy=false}
}
function connection(){
 lastLink=''
 panel('Game connection',`<div class="game-head"><b id="gameStatus"></b><small id="installState"></small></div>
 <div class="save-card"><div>Save playtime<strong id="playTime"></strong></div><div>Completion<strong id="actualScore"></strong></div></div>
 <div id="linkStatus"></div><small id="syncDate"></small>
 <p id="readings"></p><p id="lastRoom"></p><div id="savedPin" hidden><label class="switch"><input type="checkbox" id="pinOn"> Highlight saved bench</label><button id="goBench" class="btn">Show bench</button></div><details id="areaList"><summary>Regions visited</summary><p id="visitedAreas"></p></details>`+
 (!link.connected?`<p>Allow read-only access to local Silksong save slots? Your files stay on this PC. Only the selected slot is read. The last verified summary is stored locally until you disconnect.</p>
 <button id="connect" class="action">Allow read-only access &amp; connect</button>
 <p>Close this window to continue with your manual checklist.</p>`:
 `<label>Active save<select id="slots"></select></label>
 <label class="switch"><input id="auto" type="checkbox"> Sync when the game saves</label>
 <div class="flex"><button class="action" id="refresh">Detect &amp; refresh</button><button class="btn" id="importGame">Import save</button></div>
 <input type="file" hidden id="importSlot" accept=".dat,.json">
 <details class="paths"><summary>Choose folders manually</summary><div class="flex"><button class="btn" id="gameFolder">Game folder</button><button class="btn" id="saveFolder">Save folder</button></div></details>
 <p>Save checks update after a write. The saved respawn is not a live position. Manual checks are separate for each slot. Imports are snapshots.</p>
 <button class="btn danger" id="disconnect">Disconnect · return to manual</button>`)+
 '<details id="legacy"><summary>Steel Soul · process timer</summary><h4 id="runtime"></h4><p>Separate runtime estimate including menus. It never adds time to a save.</p><div class="flex"><button class="btn" id="pause">'+(timer?.paused?'Resume detection':'Pause')+'</button><button class="btn danger" id="reset">Reset</button></div><label>Adjust runtime<input id="elapsed" value="'+duration(timer?.seconds||0)+'"></label><button class="btn" id="adjust">Apply time</button></details>')
 drawStatus()
 $('pinOn').onchange=e=>{showRespawn=e.target.checked;map.respawn(showRespawn?link.snapshot.anchor:null)}
 $('goBench').onclick=()=>{dialog.close();showRespawn=true;map.restore();map.respawn(link.snapshot.anchor);map.move(...link.snapshot.anchor,4.5)}
 if($('connect'))$('connect').onclick=()=>action('connect',{consent:true})
 else{
  $('slots').onchange=e=>action('select',{id:e.target.value})
  $('auto').onchange=e=>action('auto',{on:e.target.checked})
  $('refresh').onclick=()=>action('refresh')
  $('disconnect').onclick=()=>action('disconnect')
  $('gameFolder').onclick=()=>action('install')
  $('saveFolder').onclick=()=>action('folder')
  $('importGame').onclick=()=>$('importSlot').click()
  $('importSlot').onchange=e=>{
   const f=e.target.files[0];e.target.value=''
   if(!f)return
   if(f.size>6291456||!(/\.(json|dat)$/i.test(f.name))){$('linkStatus').textContent='Select a .dat or JSON save up to 6 MB.';return}
   const reader=new FileReader()
   reader.onload=()=>action('import',{file:reader.result.split(',')[1]})
   reader.onerror=()=>{$('linkStatus').textContent='Could not open file.'}
   reader.readAsDataURL(f)
  }
 }
 async function timeChange(b){
  try{timer=await api('timer',b);await clock();connection();$('legacy').open=true}catch(e){alert(e.message)}
 }
 $('pause').onclick=()=>timeChange({paused:!timer.paused})
 $('reset').onclick=()=>{if(confirm('Reset accumulated game runtime to zero?'))timeChange({seconds:0})}
 $('adjust').onclick=()=>{
  let a=$('elapsed').value
  if(!/^\d{1,6}:[0-5]\d:[0-5]\d$/.test(a))return alert('Enter hours, minutes and seconds as HH:MM:SS.')
  if(confirm('Set the timer to '+a+'?'))timeChange({seconds:a.split(':').reduce((v,n)=>60*v+Number(n),0)})
 }
}
$('timer').onclick=connection
function picker(v){
 return '<div class="flex"><label>Symbol<select id="symbol">'+symbols.map(x=>'<option '+(x===v.icon?'selected':'')+'>'+x+'</option>').join('')+'</select></label><label>Color<input type="color" id="color" value="'+esc(v.color)+'"></label></div>'
}
function checkCat(name,ignore){
 return name&&![...Object.values(groups).flat(),...S.cats.filter(v=>v!==ignore).map(c=>c.name),'__proto__','constructor','prototype','toString'].some(c=>c.toLowerCase()===name.toLowerCase())
}
function editor(m,pt){
 const cat=S.cats.find(c=>c.name===m?.cat)||S.cats[0]||{name:'My pins',icon:'pin',color:'#fb967d'}
 const [x,y]=pt||m.pos[0]
 panel(m?'Edit marker':'New marker','<label>Name<input id="name" maxlength="100" value="'+esc(m?.name)+'"></label><label>Category<select id="cat">'+(S.cats.length?S.cats:[cat]).map(c=>'<option '+(c===cat?'selected':'')+'>'+esc(c.name)+'</option>').join('')+'<option value="">+ New category</option></select></label><input id="newCat" hidden maxlength="100" placeholder="Category name">'+picker(m||cat)+'<div class="flex"><label>X<input type="number" id="x" value="'+x.toFixed(3)+'"></label><label>Y<input type="number" id="y" value="'+y.toFixed(3)+'"></label></div><textarea id="notes" placeholder="Personal notes">'+esc(S.notes[m?.id])+'</textarea><div class="flex"><button id="store" class="action">Save marker</button>'+(m?'<button id="delete" class="btn danger">Delete</button>':'')+'</div>')
 $('cat').onchange=()=>{
  let c=S.cats.find(a=>a.name===$('cat').value)
  $('newCat').hidden=!!$('cat').value
  if(c){$('color').value=c.color;$('symbol').value=c.icon}
 }
 $('name').focus()
 $('store').onclick=()=>{
  let name=$('name').value.trim(),category=$('cat').value||$('newCat').value.trim(),id=m?.id||'user:'+crypto.randomUUID()
  let pos=[$('x').valueAsNumber,$('y').valueAsNumber]
  if(!name||!category||pos.some((z,i)=>!Number.isFinite(z)||z<0||z>geo.bounds[i]))return alert('Enter a name, category and valid coordinates.')
  let style={color:$('color').value,icon:$('symbol').value}
  if(!S.cats.some(c=>c.name===category)){
   if(!checkCat(category))return alert('Choose a unique category name.')
   S.cats.push({name:category,...style})
  }
  const obj={name,cat:category,id,pos:[pos],...style,description:'Personal marker',region:'Pharloom',accuracy:'Personal coordinates',custom:true,requirements:[],other:[],score:''}
  if(m)Object.assign(m,obj);else S.custom.push(obj)
  S.notes[id]=$('notes').value
  dialog.close();mode('all');visibility([category],true);map.focus(m||obj)
 }
 if(m)$('delete').onclick=()=>{
  if(!confirm('Delete this personal marker and its notes?'))return
  S.custom=S.custom.filter(a=>a!==m);delete S.found[m.id];delete S.notes[m.id]
  for(let k of ['undo','redo'])S[k]=S[k].filter(a=>!a.ids.includes(m.id))
  dialog.close();sidebar();save()
 }
}
$('add').onclick=()=>{
 close();placing=!placing
 if(placing)tell('Click the map to place a personal marker · Esc to cancel',0)
 else $('toast').hidden=true
}
function categories(){
 panel('Personal categories','<div class="list">'+S.cats.map(c=>'<button class="hit"><span style="color:'+esc(c.color)+'">'+icon(c.icon)+'</span>'+esc(c.name)+'</button>').join('')+'</div><div class="flex"><button id="new" class="btn">New category</button></div><div id="detail"></div>')
 function edit(c){
  let i=S.cats.indexOf(c)
  $('detail').innerHTML='<label>Category name<input id="name" maxlength="100" value="'+esc(c?.name)+'"></label>'+picker(c||{icon:'pin',color:'#8fd5ff'})+'<div class="flex"><button id="apply" class="action">Save</button>'+(c?'<button id="up" class="btn">↑</button><button id="down" class="btn">↓</button><button class="btn danger" id="del">Delete</button>':'')+'</div>'
  const commit=()=>{save();sidebar();categories()}
  $('apply').onclick=()=>{
   const v={name:$('name').value.trim(),icon:$('symbol').value,color:$('color').value}
   if(!checkCat(v.name,c))return alert('Choose a unique category name.')
   if(c){
    for(let m of S.custom)if(m.cat===c.name)m.cat=v.name
    S.hidden.all=S.hidden.all.map(n=>n===c.name?v.name:n);S.cats[i]=v
   }else S.cats.push(v)
   commit()
  }
  if(!c)return
  function shift(j){if(j<0||j>=S.cats.length)return;S.cats.splice(i,1);S.cats.splice(j,0,c);commit()}
  $('up').onclick=()=>shift(i-1);$('down').onclick=()=>shift(i+1)
  $('del').onclick=()=>{
   if(S.custom.some(m=>m.cat===c.name))return alert('Move or delete its markers before deleting this category.')
   if(confirm('Delete '+c.name+'?')){S.cats.splice(i,1);S.hidden.all=S.hidden.all.filter(k=>k!==c.name);commit()}
  }
 }
 dialog.querySelectorAll('.hit').forEach((v,i)=>v.onclick=()=>edit(S.cats[i]))
 $('new').onclick=()=>edit(null);if(!S.cats.length)edit(null)
}
async function saved(){
 await flush()
 for(let i=0;i<50&&(sending||dirty);i++)await new Promise(r=>setTimeout(r,50))
 if(sending||dirty)throw Error('Wait for pending saves to finish.')
}
async function replace(action,b){
 if(!confirm('Replace your progress, settings and timer? The current run will be backed up.'))return
 try{await saved();await api(action,{...b,rev});location.reload()}catch(e){alert(e.message)}
}
$('settings').onclick=()=>{
 panel('Settings','<label>Marker size <output id="pinValue"></output><input type="range" min="70" max="150" step="5" id="pinSize" style="width:100%"></label><label>Geography<select id="era"><option value="0">Acts 1 and 2</option><option value="1">Act 3 · Changed rooms</option></select></label><p>Changes mapped room variants only. All markers remain available across Acts.</p><label>Completion rules<select id="version"><option value="current">Sea of Sorrow · 107 points</option><option value="legacy">Base game · 100 points</option></select></label><p>Rules change the completion filters and estimate. All Content always includes expansion locations.</p><div class="flex"><button class="btn" id="personal">Personal categories</button><button class="btn" id="score">Game completion</button></div><button class="btn" id="achievements">Achievements · 56</button><h4>Local saves</h4><p>Changes save to the application folder. Backups include the timer and personal notes.</p><div class="flex"><button class="btn" id="backup">Back up</button><button class="btn" id="restore">Restore</button><button class="btn" id="export">Export</button><button class="btn" id="import">Import</button></div><input id="file" type="file" accept=".json" hidden><p id="status"></p><button class="btn" id="about">Controls & sources</button>')
 $('era').value=Number(S.late);$('era').onchange=e=>{S.late=e.target.value==='1';map.repaint();save()}
 $('achievements').onclick=ledger
 const slider=$('pinSize')
 slider.value=Math.round(map.markerScale*100)
 $('pinValue').textContent=slider.value+'%'
 slider.oninput=()=>{map.scalePins(Number(slider.value)/100);$('pinValue').textContent=slider.value+'%'}
 $('version').value=S.version;$('version').onchange=e=>{S.version=e.target.value;sidebar();save()}
 $('personal').onclick=categories;$('score').onclick=()=>$('progress').click();$('about').onclick=()=>$('info').click()
 $('backup').onclick=async()=>{try{await saved();await api('backup',{});$('status').textContent='Backup saved.'}catch(e){alert(e.message)}}
 $('restore').onclick=async()=>{
  const names=await api('backups')
  panel('Restore backup','<div class="list">'+(names.map(n=>'<button class="hit">'+esc(new Date(Number(n.slice(4,-5))/1e6).toLocaleString('en-US'))+'</button>').join('')||'<p>No backups yet.</p>')+'</div>')
  dialog.querySelectorAll('.hit').forEach((el,i)=>el.onclick=()=>replace('restore',{name:names[i]}))
 }
 $('export').onclick=async()=>{
  try{await saved();let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(await api('export'))],{type:'application/json'}));a.download='Pharloom-run.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000)}catch(e){alert(e.message)}
 }
 $('import').onclick=()=>$('file').click()
 $('file').onchange=async e=>{try{const f=e.target.files[0];if(f)await replace('import',{doc:JSON.parse(await f.text())})}catch{alert('Choose a valid Pharloom JSON export.')}}
}

