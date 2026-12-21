'use strict'
const $=id=>document.getElementById(id)
const player=$('player')
const rehearsal=$('stagePlayer')
let catalog,film,index=0,section='Camera',writing='create',shotOnly=false,stageTiming,seenJob=null,running=false
const message=(text='',warn=false)=>{
 const where=$('notice')
 where.textContent=text;where.classList.toggle('warn',warn);where.hidden=!text
 if(warn)where.scrollIntoView({block:'nearest'})
}
function handle(fn){
 return async event=>{
  try{await fn(event)}catch(e){
   if($('writing').open)$('writeError').textContent=e.message
   else if($('panel').open)$('panelBody').prepend(el('p',e.message,'warn'))
   else message(e.message,true)
  }
 }
}
const on=(id,fn)=>$(id).onclick=handle(fn)
function el(tag,content,cls){
 const e=document.createElement(tag)
 if(content!=null)e.textContent=content
 if(cls)e.className=cls
 return e
}
function button(label,fn,cls){
 const b=el('button',label,cls)
 b.type='button';b.onclick=handle(fn)
 return b
}
function anchor(label,url){
 const a=el('a',label);a.href=url;a.target='_blank';a.rel='noopener'
 return a
}
function choose(list,selected){
 const select=el('select')
 for(const v of list){
  const [id,label]=Array.isArray(v)?v:[v,v]
  select.add(new Option(label,id,false,id===selected))
 }
 return select
}
function photo(src,desc){
 const img=el('img');img.alt=desc;img.loading='lazy';img.src=src
 return img
}
function time(frames){
 const s=frames/24
 return Math.floor(s/60)+':'+String(Math.floor(s)%60).padStart(2,'0')+'.'+String(Math.round(frames)%24).padStart(2,'0')
}
function sub(obj,key){return obj?.[key]??''}
function showValue(v){return Array.isArray(v)?v.join(','):typeof v==='object'?JSON.stringify(v):String(v??'')}
function shot(){return film.shots[index]}
function working(){return {key:film.key,token:film.token}}
async function api(route,payload={}){
 const file=payload instanceof File
 const response=await fetch(route,{method:'POST',headers:{'Content-Type':file?'application/octet-stream':'application/json'},
    body:file?payload:JSON.stringify(payload)})
 const result=await response.json()
 if(!response.ok)throw Error(result.error||'The operation failed.')
 return result
}
async function upload(file){
 if(!file)throw Error('Choose a local file first.')
 const ext=file.name.slice(file.name.lastIndexOf('.')).toLowerCase()
 return (await api('upload?ext='+encodeURIComponent(ext),file)).upload
}
function panel(title,...content){
 $('panelTitle').textContent=title
 $('panelBody').replaceChildren(...content)
 if(!$('panel').open)$('panel').showModal()
}
on('closePanel',()=>$('panel').close())
$('panel').onclose=()=>$('panelBody').replaceChildren()
async function library(){
 catalog=await api('library')
 const options=catalog.projects.map(p=>[p.key,p.title+'  ·  '+p.key])
 $('projects').replaceChildren(...choose([['','Project library'],...options],film?.key).children)
 $('projects').value=film?.key||''
 $('prior').replaceChildren(...choose([['','Start a new series'],...options.filter(v=>catalog.projects.some(p=>p.key===v[0]&&p.published))]).children)
 const cards=$('cards')
 cards.replaceChildren()
 for(const row of catalog.projects){
  const card=button('',()=>openProject(row.key))
  card.append(el('span',row.key.replaceAll('/','   /   '),'eyebrow'),el('strong',row.title),
              el('small',(row.published?'Movie saved  ·  ':'')+row.phase+'  ·  '+new Date(row.changed*1000).toLocaleDateString()))
  cards.append(card)
 }
 if(!catalog.projects.length)cards.append(button('Write your first story',()=>write('create'),'primary'))
}
function home(){
 compareStage(false)
 player.pause();film=null;index=0;shotOnly=false
 $('skip').hidden=true
 $('projects').value='';$('homeView').hidden=false;$('production').hidden=true
 history.replaceState(null,'',location.pathname)
}
on('home',e=>{e.preventDefault();home()})
on('skip',e=>{e.preventDefault();$('desk').focus()})
$('projects').onchange=handle(()=>openProject($('projects').value))
on('reopen',async()=>{await library();if(film)await openProject(film.key,true)})
async function openProject(key,preserve=false){
 if(!key)return home()
 const item=await api('project',{key})
 player.pause();shotOnly=false
 if(!preserve||film?.key!==item.key){index=0;section='Camera';$('find').value='';$('estimate').hidden=true}
 film=item;index=Math.min(index,film.shots.length-1)
 history.replaceState(null,'','#'+key)
 $('skip').hidden=false
 $('projects').value=key
 $('production').hidden=false;$('homeView').hidden=true
 $('title').textContent=film.title
 $('lineage').textContent=film.key.replaceAll('/','   /   ')+(film.prior?'   ·   follows '+film.prior:'')
 $('continue').disabled=!film.published
 $('phone').hidden=!film.published
 stageInfo()
 const sources=[]
 if(film.movie)sources.push([film.movie,'Latest film'])
 if(film.rehearsal)sources.push([film.rehearsal,'Voiced rehearsal'])
 for(const earlier of [...film.previous_cuts].reverse()){
  if(earlier.id!==film.published)sources.push([earlier.movie,'Film · '+earlier.id])
 }
 const select=$('source')
 select.replaceChildren(...choose(sources).children)
 select.value=((film.latest!==film.published&&film.rehearsal)||film.movie||film.rehearsal||'')
 selectSource()
 showCosts()
 renderShots()
 selectShot(index,true)
 lockButtons()
}
function stageInfo(){
 const notes=[film.phase.toUpperCase(),film.latest]
 if(film.pending)notes.push('Saved changes waiting to render')
 if(film.manual)notes.push('Custom Blender stage')
 if(film.movie&&film.latest!==film.published)notes.push('The last film is an earlier version')
 const reviews=[film.costs,film.movie_costs].filter(Boolean)
 const checks=reviews.flatMap(r=>r.selected_concerns)
 if(checks.length)notes.push('Check motion in '+[...new Set(checks.map(f=>f.shot))].join(', '))
 else if(reviews.some(r=>r.flags.length))notes.push('Review notes below')
 $('stageInfo').textContent=notes.join('   ·   ')
 $('changes').textContent='Saved edits ('+Object.values(film.edits).reduce((n,v)=>n+Object.keys(v).length,0)+')'
}
function syncRehearsal(force=false){
 if(rehearsal.hidden||!rehearsal.readyState||!player.readyState)return
 const paused=player.paused||player.seeking||player.ended
 if(paused)rehearsal.pause()
 rehearsal.playbackRate=player.playbackRate
 if(force||Math.abs(player.currentTime-rehearsal.currentTime)>1/24&&!rehearsal.seeking){
  rehearsal.currentTime=player.currentTime
 }
 if(!paused&&rehearsal.paused)rehearsal.play().catch(e=>{
  if(e.name!=='AbortError'&&!rehearsal.hidden)message('Rehearsal playback failed. '+e.message,true)
 })
}
function compareStage(active){
 $('compareStage').setAttribute('aria-pressed',String(active))
 $('screen').classList.toggle('paired',active)
 $('compareLabels').hidden=rehearsal.hidden=!active
 if(active){
  rehearsal.muted=true
  rehearsal.src=film.rehearsal
 }else if(rehearsal.hasAttribute('src')){
  rehearsal.pause();rehearsal.removeAttribute('src');rehearsal.load()
 }
}
on('compareStage',()=>compareStage(rehearsal.hidden))
rehearsal.onloadedmetadata=()=>syncRehearsal(true)
for(const event of ['pause','playing','seeking','seeked','ratechange'])player.addEventListener(event,()=>syncRehearsal(true))
function selectSource(){
 compareStage(false)
 const url=$('source').value
 shotOnly=false
 player.hidden=!url;$('placeholder').hidden=!!url;$('download').hidden=!url
 const target=url===film.movie?film.published:null
 stageTiming=film.previous_cuts.find(c=>c.movie===url||target&&c.id===target)?.timing??film.timing
 // Rehearsals cannot show footage borrowed across a manually shifted cut.
 $('compareStage').hidden=!(url&&url===film.movie&&film.latest===film.published&&film.rehearsal&&
   stageTiming.frames===film.timing.frames&&stageTiming.starts.every((v,i)=>film.timing.starts[i]===v))
 $('length').textContent=time(stageTiming.frames)
 if(!url){player.removeAttribute('src');player.load();return}
 player.src=url
 player.onloadedmetadata=()=>{if(film)player.currentTime=stageTiming.starts[index]/24}
 $('download').href=url;$('download').download=film.series+'-'+film.episode+'-'+(url===film.movie?'film':url===film.rehearsal?'rehearsal':'take')+'.mp4'
}
$('source').onchange=()=>{selectSource();renderShots();selectShot(index,false)}
function renderShots(){
 const nav=$('shots');nav.replaceChildren()
 film.shots.forEach((s,i)=>{
  const b=button('',()=>selectShot(i,true))
  b.dataset.index=i;b.dataset.search=[s.beat,s.id,s.action,...s.lines.flatMap(l=>[l.text,l.speaker])].join(' ').toLowerCase()
  const tile=s.still||s.guide
  if(tile)b.append(photo(tile,''))
  const caption=el('span')
  caption.append(el('small',String(i+1).padStart(2,'0')+'   /   '+time(stageTiming.starts[i])))
  const hint=el('span',null,'summary')
  if(s.lines.length){
   hint.append(el('b',s.lines[0].speaker+'  '),document.createTextNode(s.lines.map(l=>l.text).join(' ')))
  }else hint.textContent=s.physical?.action||s.action
  caption.append(hint);b.append(caption)
  b.setAttribute('aria-current',i===index)
  nav.append(b)
 })
 filter()
}
function filter(){
 const q=$('find').value.trim().toLowerCase()
 for(const b of $('shots').children)b.hidden=!b.dataset.search.includes(q)
}
$('find').oninput=filter
function selectShot(i,seek){
 if(!film||i<0||i>=film.shots.length)return
 index=i
 if(seek){
  shotOnly=false
  if(!player.hidden)player.currentTime=stageTiming.starts[i]/24
 }
 for(const b of $('shots').children)b.setAttribute('aria-current',+b.dataset.index===i)
 if(!seek&&!$('shots').children[i].hidden)$('shots').children[i].scrollIntoView({block:'nearest',inline:'nearest'})
 $('prev').disabled=i===0;$('next').disabled=i===film.shots.length-1
 $('play').disabled=$('loop').disabled=player.hidden
 const s=shot()
 $('frame').disabled=player.hidden||s.contact==null
 $('take').textContent='Shot '+String(i+1).padStart(2,'0')+' · '+s.beat
 $('cutTime').textContent=(s.frames/24).toFixed(2)+' s'
 $('caption').textContent=s.lines.map(l=>l.speaker+'   “'+l.text+'”').join('  ')||s.action
 showControls()
}
on('prev',()=>selectShot(index-1,true))
on('next',()=>selectShot(index+1,true))
on('play',async()=>{shotOnly=true;player.currentTime=stageTiming.starts[index]/24;await player.play()})
on('loop',()=>{$('loop').setAttribute('aria-pressed',$('loop').getAttribute('aria-pressed')!=='true')})
on('frame',()=>{
 player.pause()
 const s=shot()
 player.currentTime=(stageTiming.starts[index]+(s.contact.frame-s.start)/s.frames*stageTiming.lengths[index])/24
})
function follow(){
 if(!film||player.paused||player.hidden)return
 syncRehearsal()
 const frame=player.currentTime*24
 if(shotOnly&&frame>=stageTiming.starts[index]+stageTiming.lengths[index]-.35){
  if($('loop').getAttribute('aria-pressed')==='true')player.currentTime=stageTiming.starts[index]/24
  else{player.pause();shotOnly=false}
 }else if(!shotOnly&&!$('controls').contains(document.activeElement)){
  const i=stageTiming.starts.findLastIndex(f=>f<=frame)
  if(i>=0&&i!==index)selectShot(i,false)
 }
 if(!player.paused)requestAnimationFrame(follow)
}
player.onplay=follow
player.onseeked=()=>{
 if(!film||shotOnly||$('controls').contains(document.activeElement))return
 const i=stageTiming.starts.findLastIndex(f=>f<=player.currentTime*24+.01)
 if(i>=0&&i!==index)selectShot(i,false)
}
function showCosts(){
 const body=$('costs')
 body.replaceChildren()
 for(const row of [film.costs,film.movie_costs].filter(Boolean)){
  body.append(el('p',row.provider||'Existing direction · director receipt unavailable'))
  const v=[row.seconds!=null?(row.seconds/60).toFixed(1)+' minutes wall time':null,
   row.board_wh!=null?row.board_wh.toFixed(2)+' GPU Wh on last film run':null,row.peak_mib?row.peak_mib+' MiB peak':null,
   row.sync?row.sync+' lip sync':null,row.receipt_usd==null?'API fees unverified':'$'+row.receipt_usd.toFixed(4)+' on saved direction receipts',
   row.local_seconds!=null?(row.local_seconds/60).toFixed(1)+' of '+(row.limit/60).toFixed(1)+' local inference minutes':null]
  body.append(el('p',v.filter(Boolean).join('  ·  ')))
  const total=row.recorded_stages
  if(total){
   const energy=total.board_wh==null?'Energy readings incomplete':total.board_wh.toFixed(2)+' GPU Wh'
   const stops=total.interrupted?' · '+total.interrupted+' interrupted':''
   body.append(el('p',energy+' across all recorded stages of this revision'+stops))
  }
  if(row.corrections.length)body.append(el('p','Automatic corrections included '+row.corrections.join(', ')))
  const reviewButton=(f,tab)=>button(f.shot+' · '+f.issue,()=>{
   const source=row===film.movie_costs||film.latest===film.published?film.movie:film.rehearsal
   if(source&&$('source').value!==source){$('source').value=source;selectSource();renderShots()}
   section=tab
   selectShot(film.shots.findIndex(s=>s.id===f.shot),true)
   $('take').scrollIntoView({block:'nearest'})
  })
  if(row.selected_concerns.length){
   body.append(el('h3','Check the chosen footage'))
   for(const f of row.selected_concerns)body.append(reviewButton(f,'Motion'))
  }
  const uncertain=[]
  for(const f of row.flags){
   const control=reviewButton(f,'Picture')
   if(f.issue.startsWith('Action uncertain.'))uncertain.push(control)
   else body.append(control)
  }
  if(uncertain.length)body.append(fold('Uncertain visual observations ('+uncertain.length+')',uncertain))
 }
 body.append(el('p','Visual review · '+film.checked+'. Check the motion and sound before release. Fees on reused receipts include previous direction.'))
}


const tabs=['Camera','Voice','Cast','Set','Picture','Motion','Edit','Script']
const fileKinds={portrait:'.png',prop_photo:'.png',opening:'.png',ending:'.png',recording:'.wav,.mp3',sfx:'.wav',music:'.wav,.mp3'}
let role,object,fixture
function lineKey(field,target){return film.edits[field]?.[target]}
async function save(changes){
 film=await api('save',{...working(),changes})
 stageInfo()
 const pos=$('controls').scrollTop
 const active=document.activeElement
 const focus=$('controls').contains(active)&&active.closest('.row')?.querySelector('[data-field]')
 showControls()
 $('controls').scrollTop=pos
 if(focus){
  const entry=[...$('controls').querySelectorAll('[data-field]')].find(e=>
   e.dataset.field===focus.dataset.field&&e.dataset.target===focus.dataset.target)
  entry?.focus()
 }
 message('Saved in '+film.key+'. Forecast to check what will change.')
}
function showEdits(){
 const body=el('div')
 for(const [field,items] of Object.entries(film.edits))for(const [target,value] of Object.entries(items)){
  const row=el('div',null,'row')
  row.append(el('b',target+' · '+field.replaceAll('_',' ')),el('p',showValue(value)),
    button('Revert',async()=>{await save([{field,target,remove:true}]);showEdits()}))
  body.append(row)
 }
 if(!body.childElementCount)body.append(el('p','No controls have been changed in this folder.'))
 if(film.manual)body.append(el('p','The working Blender file contains manual changes.'))
 panel('Saved changes',body)
}
on('changes',showEdits)
function describeEdit(){
 const selected=shot(),from=working(),area=el('textarea'),result=el('div')
 area.rows=3;area.maxLength=1000;area.id='noteText'
 const label=el('label','What should change in '+selected.id+'?')
 label.htmlFor=area.id
 area.placeholder='Make the reaction warmer and hold it half a second longer.'
 result.setAttribute('aria-live','polite')
 const ask=button('Preview changes',async()=>{
  if(!area.value.trim())throw Error('Describe a change to this shot.')
  ask.disabled=area.readOnly=true
  result.replaceChildren(el('p','Reading your note locally. This may take a minute.'))
  try{
   const advice=await api('suggest',{...from,shot:selected.id,request:area.value})
   result.replaceChildren(el('p',advice.reason))
   for(const c of advice.changes){
    const previous=film.edits[c.field]?.[c.target]
    result.append(el('b',c.target+' · '+c.field.replaceAll('_',' ')),
      el('p',(previous==null?'':showValue(previous)+' → ')+c.value))
   }
   for(const warning of advice.warnings)result.append(el('p',warning,'tag'))
   if(advice.intent==='direct'){
    result.append(button('Choose director options',()=>{$('panel').close();write('new')}))
   }else if(advice.changes.length){
    result.append(button('Save proposed edits',async()=>{
     if(film.key!==from.key||film.token!==from.token)throw Error('The project changed. Review a fresh proposal.')
     await save(advice.changes)
     $('panel').close()
    },'primary'))
   }
  }catch(e){result.replaceChildren(el('p',e.message,'warn'))}finally{ask.disabled=area.readOnly=false}
 })
 area.oninput=()=>result.replaceChildren()
 panel('Describe an edit',el('p',selected.action),label,area,
  el('p','The local director suggests edits to this shot. Review each change before saving. Nothing renders automatically.','tag'),ask,result)
 area.focus()
}
on('note',describeEdit)
function field(field,target,title,original='',choices=null,multiline=false,hint=''){
 const row=el('div',null,'row')
 const saved=lineKey(field,target)
 let value=showValue(saved??original)
 if(field==='crop'&&saved)value=showValue(saved.crop)
 const label=el('label',title)
 let entry
 if(fileKinds[field]){
  entry=el('input');entry.type='file';entry.accept=fileKinds[field]
 }else if(choices){
  entry=choose(choices,value)
 }else{
  entry=el(multiline?'textarea':'input');entry.value=value
  if(multiline)entry.rows=3
 }
 entry.dataset.field=field;entry.dataset.target=target
 label.append(entry);row.append(label)
 if(hint)row.append(el('small',hint))
 const actions=el('div',null,'flow')
 actions.append(button('Save',async()=>{
  const newValue=fileKinds[field]?await upload(entry.files[0]):entry.value
  await save([{field,target,value:newValue}])
 }))
 if(saved!==undefined){
  actions.append(el('small',fileKinds[field]?'Imported · '+saved.slice(0,8):'Saved'),
    button('Revert',()=>save([{field,target,remove:true}])))
 }
 row.append(actions)
 if(field==='line_voice'||field==='voice'){
  const line=shot().lines.find(l=>l.id===target||l.speaker===target)||film.shots.flatMap(s=>s.lines).find(l=>l.speaker===target)
  const text=line?(lineKey('line',line.id)??line.text):'Did you know I was coming today?'
  actions.append(button('Audition',async e=>{
   const btn=e.currentTarget;btn.disabled=true;btn.textContent='Preparing…'
   try{
    const reply=await api('audition',{text,voice:entry.value})
    const audio=row.querySelector('audio')||el('audio')
    audio.controls=true;audio.setAttribute('aria-label','Voice audition for '+target);audio.src=reply.audio;row.append(audio)
    try{await audio.play()}catch(error){
     if(error.name==='NotAllowedError')message('Audition ready. Press Play below the voice selector.')
     else throw error
    }
   }finally{btn.disabled=false;btn.textContent='Audition'}
  }))
 }
 for(const action of actions.querySelectorAll('button')){
  action.setAttribute('aria-label',action.textContent+' '+title+' for '+target)
 }
 return row
}
function pick(title,list,selected,update){
 const lab=el('label',title)
 const select=choose(list,selected)
 select.dataset.pick=title
 select.onchange=()=>{
  update(select.value);showControls()
  Array.from($('controls').querySelectorAll('[data-pick]')).find(el=>el.dataset.pick===title)?.focus()
 }
 lab.append(select)
 return lab
}
function fold(title,children){
 const e=el('details');e.append(el('summary',title),...children);return e
}
function facts(object){
 return el('pre',JSON.stringify(object,null,2))
}
function compare(title,guide,image){
 const group=el('div',null,'pair pics')
 for(const [note,url] of [['Blender',guide],['Photograph',image]]){
  const fig=el('figure')
  fig.append(el('figcaption',title+' · '+note))
  if(url){const a=anchor('',url);a.append(photo(url,title+' '+note));fig.append(a)}
  else fig.append(el('small','No frame yet'))
  group.append(fig)
 }
 return group
}
function showControls(){
 const s=shot(),id=s.id,c=s.camera||{},physical=s.physical||{}
 const control=$('controls')
 $('tabs').replaceChildren(...tabs.map(tab=>{
  const b=button(tab,()=>{section=tab;showControls();$('tabs').children[tabs.indexOf(tab)].focus()})
  b.setAttribute('aria-pressed',tab===section)
  return b
 }))
 control.replaceChildren()
 const add=(...content)=>control.append(...content)
 const local=(fieldName,...args)=>field(fieldName,id,...args)
 const views=Array.isArray(c)?{}:c
 if(section==='Camera'){
  add(el('p',s.action),el('p',[s.place,views.framing||views.view,views.lens?views.lens+' mm':null,views.move].filter(Boolean).join(' · '),'tag'))
  const links=el('div',null,'flow')
  if(film.stage)links.append(button('Open in Blender',async()=>{await api('camera',working());message('Select the '+id+' timeline marker. Save stage.blend, then click Refresh here.')}))
  if(film.layout)links.append(anchor('Edit floor plan',film.layout))
  if(s.guideMovie)links.append(button('Watch motion guide',()=>{const v=el('video');v.src=s.guideMovie;v.controls=true;panel('Blender · '+id,v)}))
  add(links)
  if(film.manual)add(el('p','Your saved Blender file controls the camera. Check the rehearsal after changes.'))
  add(local('lens','Lens in mm',views.lens||42))
  if(physical.op){
   add(local('camera_view','Angle',views.framing||'medium',s.lines.length?['close','medium','shoulder']:catalog.views),
       local('camera_move','Camera travel',views.move||'still',catalog.moves),
       local('gesture','Performance',physical.gesture||'still',catalog.gestures))
   if(['walk','carry'].includes(physical.op))add(local('waypoint','Walk via floor point in metres','',null,false,'X, Y with the room centre at 0, 0'))
   if(['take','aim','place','give','touch','press','open','close'].includes(physical.op))add(local('contact','Contact fraction',physical.contact,null,false,'0.24 to '+(physical.op==='take'?'0.64':'0.73')+' of the shot'))
   if(s.contact)add(fold('Contact and grip',[facts(s.contact)]))
  }
  add(fold('Saved camera',[facts(c)]))
 }else if(section==='Voice'){
  if(!s.lines.length)add(el('p','This is a silent angle. Choose a spoken line in the shot list to change its performance.'))
  for(const l of s.lines){
   add(el('h3',l.speaker+' · '+(l.voice||l.source)))
   if(l.audio){
    const a=el('audio')
    a.controls=true;a.preload='metadata';a.setAttribute('aria-label',l.speaker+' · '+l.text)
    a.src=l.audio;add(a)
   }
   add(field('line',l.id,'Words',l.text,null,true),
       field('line_voice',l.id,'Voice for this line',l.voice,catalog.voices),
       field('recording',l.id,'Use a recorded line'),
       field('delivery',l.id,'Delivery',l.delivery,['early','tight','after_beat']),
       field('pause',l.id,'Pause before speech in seconds',l.pause??0))
   if(index<film.shots.length-1)add(field('cut_before',l.id,'Cut to the next angle before these final words',l.cut_before||'',null,false,'Copy the exact final words with punctuation, or type off. The listener stays silent until their reply.'))
  }
  add(el('h3','Practical sound'),el('p',s.effects.map(e=>e.cue+' at '+(e.at_sample/48000).toFixed(2)+' s').join(', ')),
      local('sound','Effect',s.effects[0]?.cue||s.cue,catalog.cues),local('sfx','Replacement WAV'),
      local('sfx_time','Seconds after the cut',s.effects[0]?Math.max(0,s.effects[0].at_sample/48000-s.start/24).toFixed(2):0))
 }else if(section==='Cast'){
  const names=Object.keys(film.people)
  if(!names.includes(role))role=s.lines[0]?.speaker||s.visible[0]||names[0]
  if(!role)return add(el('p','No cast in this production.'))
  const p=film.people[role]
  add(pick('Role',names,role,v=>role=v))
  const actor=el('div',null,'actor')
  if(p.picture)actor.append(photo(p.picture,role+' portrait'))
  actor.append(el('p',p.appearance+' · '+p.voice))
  add(actor)
  const options=catalog.cast.map(item=>[item.id,item.id.split('@')[0]+' · '+item.voice])
  if(options.length){
   const selector=field('cast',role,'Recast from the library',p.actor||options[0][0],options)
   const list=selector.querySelector('select')
   const preview=el('div',null,'actor')
   list.onchange=()=>{const o=catalog.cast.find(v=>v.id===list.value);preview.replaceChildren(photo(o.portrait,'Actor portrait'),el('p',o.appearance))}
   list.onchange()
   add(selector,preview,el('p','Recasting keeps the current speaking voice.'))
  }
  add(field('portrait',role,'Replace portrait'),field('voice',role,'Default voice',p.voice,catalog.voices),
      field('appearance',role,'Appearance',p.appearance,null,true),field('wardrobe',role,'Outfit throughout',p.wardrobe,null,true),
      field('wardrobe_from',role+'@'+id,'Outfit from this shot',s.wardrobe[role]||p.wardrobe,null,true))
  if(film.canSaveActor){
   const actorName=el('input');actorName.value=role
   const label=el('label','Save rendered performer to the cast library');label.append(actorName)
   add(label,button('Save performer',async()=>{const res=await api('save-actor',{...working(),role,actor:actorName.value});await library();showControls();message('Saved '+res.actor+' in the digital cast.')}))
  }
 }else if(section==='Set'){
  add(el('h3',s.place))
  if(film.layout)add(anchor('Open the editable floor plan',film.layout),el('p','Save the new layout and attach it to a fresh director pass. For a smaller move, shift a fixture below.'))
  const fixtures=Object.keys(film.fixtures)
  if(!fixtures.includes(fixture))fixture=fixtures.includes(physical.at)?physical.at:fixtures[0]
  if(fixture){
   const f=film.fixtures[fixture]
   add(pick('Fixture',fixtures,fixture,v=>fixture=v),el('p',[f.form,f.label,'at '+showValue(f.xy)+' m'].filter(Boolean).join(' · ')))
   if(!['portal','window'].includes(f.form))add(field('set_shift',fixture,'Offset X, Y, turn in degrees','0,0,0',null,false,'Metres from the original position, then rotation. The route will be checked again.'))
  }
  const props=Object.keys(film.objects)
  if(!props.includes(object))object=props.includes(physical.item)?physical.item:props[0]
  if(object){
   const p=film.objects[object]
   add(el('hr'),pick('Story object',props,object,v=>object=v))
   const intro=el('div',null,'actor')
   if(p.picture)intro.append(photo(p.picture,object))
   intro.append(el('p',[p.appearance,p.owner?'Ends with '+p.owner:null,showValue(p.size)+' m'].filter(Boolean).join(' · ')))
   add(intro,field('prop_description',object,'Appearance',p.appearance,null,true),
       field('prop_photo',object,'Reference PNG'),field('prop_scale',object,'Scale factor',1),
       field('prop_asset',object,'Library asset ID or build',p.asset||'build'),
       field('grip',object,'Grip point X, Y, Z in metres',p.anchors.grip),
       field('target_point',object,'Target point X, Y, Z in metres',p.anchors.target))
  }
  if(!props.length&&!fixtures.length)add(el('p','This scene uses the earlier stage system. Open its Blender stage from Camera.'))
  if(physical.before)add(fold('Before and after the action',[facts(physical.before),facts(physical.after)]))
 }else if(section==='Picture'){
  add(compare('Start',s.guide,s.still),fold('Exact opening prompt and references',[facts(s.opening)]),
      local('photo_prompt','Add to the opening prompt','',null,true),local('opening','Replace the opening PNG'),
      compare('End',s.guideEnd,s.end),fold('Endpoint prompt and references',[facts(s.ending)]),
      local('ending_prompt','Add to the ending prompt','',null,true),local('ending','Replace the ending PNG'),
      local('restage','New photograph seed',s.opening.seed??4101))
  if(s.evidence){
   const img=photo(s.evidence,'Retained frames in order');img.className='reference'
   add(el('h3','Retained footage'),img,facts(s.comparison))
  }
 }else if(section==='Motion'){
  const checks=($('source').value===film.movie?film.movie_costs||film.costs:film.costs).selected_concerns
  if($('source').value===film.movie)for(const f of checks)if(f.shot===s.id)add(el('p',f.issue,'warn'))
  add(el('p',s.action),el('p',[s.motion.model||'Model pending',s.attempts+' retained attempts',s.seed!=null?'seed '+s.seed:null].filter(Boolean).join(' · '),'tag'),
      local('motion_prompt','Additional motion direction','',null,true),
      local('retake','New motion seed',s.seed??s.motion.seed??4101),
      fold('Exact motion and guide inputs',[facts(s.motion)]))
  if(film.previous_cuts.length)add(local('keep','Use take from a finished film',film.published,film.previous_cuts.map(c=>[c.id,c.id===film.published?'Current · '+c.id:c.id]),false,'A kept take must agree with the sound and edit length.'))
  if(s.take)add(el('p','Chosen take · '+s.take.slice(0,16)))
 }else if(section==='Edit'){
  if(index<film.shots.length-1){
   const head=film.shots[index+1].handles?.head,tail=s.handles?.tail
   const range=head!=null&&tail!=null?('Available from −'+head+' to +'+tail+' frames. '):'Forecast checks retained frames. '
   add(local('cut_shift','Move the cut after this shot · frames',0,null,false,
    range+'Negative shows the next angle earlier. Positive holds this one longer. Audio stays in place.'))
  }
  add(local('hold','Shot duration in seconds',(s.frames/24).toFixed(3)),local('crop','Crop · left, top, width, height','0,0,1,1',null,false,'Fractions of a finished frame. This remains attached to the selected take.'),
      field('music','film','Background music'),field('gain','music','Music level',1),
      field('gain','effects','Effects level',1),field('gain','speech','Dialogue level',1))
 }else{
  add(el('h3','Interpreted action'),el('p',s.action))
  if(physical.source)add(el('p','Source · '+physical.source))
  add(el('h3','Original production script'),el('p',film.original,'reading'))
  if(film.original!==film.source)add(el('h3','Rewritten source on disk'),el('p',film.source,'reading'))
  add(button('Direct a revised script',()=>write('new')))
 }
}


function setPrior(){
 const previous=$('prior').value
 $('series').disabled=!!previous
 if(previous)$('series').value=previous.split('/')[0]
}
function directionChoice(){
 $('consequence').textContent=$('fork').value==='new'
  ?'The director starts a separate cut for this episode. Your saved changes stay here.'
  :'This replaces '+film.key+' and all its working edits after a successful run. External originals and other cuts remain intact.'
}
function providerChoice(){
 const remote=$('provider').value!=='local'
 $('remote').hidden=!remote
 $('budget').required=$('send').required=remote
 $('send').checked=false
}
function write(action){
 writing=action
 $('storyForm').reset();$('writeError').textContent=''
 const redo=action==='new'
 $('destination').hidden=redo;$('choice').hidden=!redo
 $('series').required=!redo
 $('writeTitle').textContent=redo?'Run director again':action==='continue'?'Next episode':'New story'
 $('target').textContent=redo?film.key:'A text script to a vertical film'
 $('script').value=redo?film.source:''
 $('prior').value=action==='continue'?film.key:''
 $('size').disabled=redo
 if(redo)$('size').value=film.settings.preview?'preview':'full'
 $('floorKeep').textContent=redo&&film.floor?'The saved layout will be used unless you supply another file.':''
 $('preview').hidden=true
 setPrior();providerChoice();directionChoice()
 $('writing').showModal()
}
on('new',()=>write('create'))
on('continue',()=>write('continue'))
on('redirect',()=>write('new'))
on('closeWrite',()=>$('writing').close())
on('folder',()=>api('folder',working()))
$('provider').onchange=providerChoice
$('prior').onchange=setPrior
$('fork').onchange=directionChoice
$('storyFile').onchange=handle(async()=>{const file=$('storyFile').files[0];if(file)$('script').value=await file.text()})
$('floor').onchange=()=>{
 const file=$('floor').files[0],image=$('preview')
 if(image.src)URL.revokeObjectURL(image.src)
 image.hidden=!file||!file.type.startsWith('image/')
 if(!image.hidden)image.src=URL.createObjectURL(file)
}
$('storyForm').onsubmit=handle(async e=>{
 e.preventDefault()
 const action=writing==='new'?$('fork').value:'create'
 if(action==='overwrite'&&!confirm('Replace the production '+film.key+' and discard its working edits when this run succeeds?'))return
 $('writeError').textContent=''
 $('start').disabled=true
 try{
  const floor=$('floor').files[0]
  if(!floor&&!$('floorKeep').textContent&&($('width').value||$('note').value))throw Error('Attach a drawing or saved floor plan.')
  await launch({action,...(writing==='new'?working():{}),series:$('series').value,prior:$('prior').value,
   text:$('script').value,confirm:action==='overwrite'?film.key:'',director:$('provider').value,
   budget:$('budget').value,send:$('send').checked,through:$('until').value,preview:$('size').value==='preview',
   minutes:$('localMinutes').value,width:$('width').value,note:$('note').value,
   floor:floor?await upload(floor):null})
  $('writing').close()
 }finally{lockButtons()}
})
function lockButtons(){
 for(const id of ['start','forecast','render','sample','phone'])$(id).disabled=running
}
on('phone',()=>{
 if(film.pending||film.latest!==film.published)return panel('Render changes first',
  el('p','Choose Finished film and Render changes to include your latest edits. You can still save the earlier movie with Save MP4.'))
 const choice=el('label',null,'flow'),captions=el('input')
 captions.type='checkbox'
 choice.append(captions,document.createTextNode('Burn captions into this copy'))
 const go=button('Create phone MP4',async()=>{
  go.disabled=true
  try{
   await launch({...working(),action:'export',captions:captions.checked})
   $('panel').close()
  }finally{go.disabled=false}
 },'primary')
 const score=film.edits.music?'your music':Number(film.edits.gain?.music)===0?'no added music':'a quiet score'
 panel('Export for phone',el('p',film.title+' · '+film.key),
  el('p','Create a vertical copy of the latest finished film with stereo sound and '+score+'. No new shots will be generated. Save MP4 keeps the original mix.'),
  choice,go)
})
function showForecast(f){
 const body=$('forecastBody');body.replaceChildren()
 $('estimate').hidden=false;$('estimate').open=true
 body.append(el('p',f.possible_motion.length+' of '+Object.keys(f.shots).length+' shots may need motion. '+
  (f.prior_motion_seconds!=null?'Their previous generation took '+f.prior_motion_seconds.toFixed(1)+' seconds. ':'Prior motion time is unavailable. ')+
  'Cached shots can finish sooner. Each affected shot renders as a whole.'))
 for(const warning of f.photo_warnings||[]){
  body.append(el('p','Check '+warning.shot+' · '+warning.issue,'warn'))
 }
 for(const [id,row] of Object.entries(f.shots)){
  const reasons=Array.isArray(row.why)?row.why.join(', '):row.why
  body.append(el('p',[id,row.action,reasons].filter(Boolean).join('   ·   ')))
 }
}
async function launch(form){
 if(running)throw Error('A render is in progress.')
 const job=await api('run',form)
 $('progress').hidden=false;$('running').textContent='Starting '+form.action+'…'
 $('progress').open=false;$('logs').textContent=''
 $('estimate').hidden=true
 running=true;seenJob=job.number-1
 lockButtons();message(form.action==='export'?'Preparing the stereo phone copy locally.':'Rendering locally. You can continue watching the saved footage.')
}
for(const action of ['forecast','render','sample'])on(action,()=>launch({
 ...working(),action,through:$('through').value,shot:shot().id,minutes:$('minutes').value,refresh:$('refreshRenderer').checked}))
async function poll(){
 try{
  const job=await api('status')
  if(seenJob==null)seenJob=job.number-(job.running?1:0)
  if(job.number===seenJob&&!job.running)return
  running=job.running;lockButtons()
  $('progress').hidden=false
  $('running').textContent=running?'Working · '+(job.log.at(-1)||job.action):job.error?'Run stopped · open the log':'Finished · '+job.action
  $('logs').textContent=job.log.join('\n');$('logs').scrollTop=$('logs').scrollHeight
  if(!running){
   seenJob=job.number
   if(job.error){$('progress').open=true;return message(job.error,true)}
   if(!$('writing').open){
    await library()
    if(job.key)await openProject(job.key,true)
   }
   message('Finished '+job.action+(job.key?' · '+job.key:''))
   if(job.forecast){
    showForecast(job.forecast)
    if(job.action==='forecast')$('estimate').scrollIntoView({behavior:'smooth',block:'nearest'})
   }
   if(job.sample){
    const v=el('video');v.controls=true;v.src=job.sample
    panel('Rendered sample · '+job.shot,v,anchor('Open this sample',job.sample))
   }
   if(job.phone){
    const v=el('video');v.controls=true;v.src=job.phone;v.playsInline=true
    const link=el('a','Download phone MP4')
    link.href=job.phone;link.download=job.filename
    panel('Phone copy · '+job.key,link,v)
   }
  }
 }catch(e){message('Could not refresh the local render. '+e.message,true)}
 finally{setTimeout(poll,running?1350:4300)}
}
handle(async()=>{
 await library()
 if(location.hash.length>1)await openProject(location.hash.slice(1))
 poll()
})()
