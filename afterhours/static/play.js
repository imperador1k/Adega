'use strict'
const $=id=>document.getElementById(id), stage=$('stage'),info=$('info')
function ticket(value){
 try{
  if(value===undefined)return sessionStorage.getItem('after.key')
  if(value)sessionStorage.setItem('after.key',value)
  else sessionStorage.removeItem('after.key')
 }catch{return null}
}
let failures=0
let key=ticket(),socket,version='',current,catalog,retry,epoch=0
function el(tag,content='',parent=stage,cls=''){
 const e=document.createElement(tag);e.className=cls;e.textContent=content;parent.append(e);return e
}
function button(label,fn,cls='',parent=stage){
 const b=el('button',label,parent,cls);b.onclick=fn;return b
}
async function request(op,data){
 const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),8000)
 try{
 const response=await fetch('/api/party/'+op,data?{method:'POST',headers:{'Content-Type':'application/json',...(key?{Authorization:'Party '+key}:{})},body:JSON.stringify(data),signal:controller.signal}:{signal:controller.signal})
 const result=await response.json()
 if(!response.ok){if(response.status===403&&key)leave();throw Error(result.message||'Sem ligação à sala.')}
 return result
 }catch(e){
 if(e.name==='AbortError'||e instanceof TypeError)throw Error('Sem resposta do Acer. Confirma o Wi-Fi e aguarda antes de repetir.')
 throw e
 }finally{clearTimeout(timer)}
}
function leave(){
 ++epoch;key=current=null;version='';clearTimeout(retry);ticket(null);socket?.close();join()
}
$('leave').onclick=leave
function join(){
 $('leave').hidden=true;stage.replaceChildren();info.textContent='Na mesma rede da televisão, entra com o PIN.'
 const pin=el('input','',el('label','PIN da sala'));pin.inputMode='numeric';pin.id='pin';pin.maxLength=6;pin.placeholder='000000'
 if(/^#\d{6}$/.test(location.hash))pin.value=location.hash.slice(1)
 const name=el('input','',el('label','Como te chamamos?'));name.placeholder='Alcunha';name.maxLength=18
 el('label','Escolhe uma mascote');let avatar=0
 const grid=el('div','',stage,'avatars')
 catalog.avatars.forEach((v,i)=>button(v,()=>{avatar=i;[...grid.children].forEach((b,j)=>b.classList.toggle('selected',j===i))},i?'':'selected',grid))
 let profile=false
 button('Guardar alcunha na época · Não',e=>{profile=!profile;e.target.textContent='Guardar alcunha na época · '+(profile?'Sim':'Não')})
 const b=button('Entrar na sala',async()=>{
 if(!/^\d{6}$/.test(pin.value)){info.textContent='O PIN tem seis algarismos. Vê o código na televisão.';pin.focus();return}
 if(!name.value.trim()){info.textContent='Escolhe uma alcunha para entrar.';name.focus();return}
 b.disabled=true
 try{const r=await request('join',{pin:pin.value,name:name.value,avatar,profile});key=r.token;ticket(key);show(r.state);connect()}
 catch(e){info.textContent=e.message;b.disabled=false}
 },'main')
}
function show(s){
 if(!key||current&&(s.room!==current.room||s.step<current.step||s.step===current.step&&current.submitted&&!s.submitted))return
 failures=0
 const id=[s.room,s.step,s.submitted,JSON.stringify(s.players)].join('.')
 info.textContent=s.players[s.me].name+'   ·   '+s.title+(s.round?'   ·   '+s.round+'/'+s.rounds:'')
 if(version===id)return
 document.onvisibilitychange=null;version=id;current=s;stage.replaceChildren();$('leave').hidden=false
 if(s.phase==='paused'){el('h2','Partida em pausa');el('p','Voltamos já. Mantém este separador aberto.');return}
 if(s.phase==='lobby'){
 el('h2','Já estás à mesa.')
 el('p','O anfitrião vai começar a partida. Mantém este separador aberto.')
 const guide=catalog.guides?.[s.game]
 if(guide){el('h3','Como jogar');el('p',guide.rule);el('p',guide.score)}
 el('h3',s.players.length+' à mesa')
 for(const p of s.players)el('div',p.avatar+'  '+p.name+(s.teams?' · '+p.team:''),stage,'row')
 return
 }
 if(s.ranking){
 el('h2',s.result?.title||'Pódio da noite')
 if(s.result?.note)el('p',s.result.note)
 for(const [k,v] of s.result?.bars||[])el('div',k+' · '+v,stage,'row')
 s.ranking.forEach((p,i)=>el('div',(1+s.ranking.findIndex(x=>x.score===p.score))+'   '+p.avatar+'  '+p.name+'   ·   '+p.score+' pts',stage,'row'))
 return
 }
 const progress=el('progress');progress.max=s.duration
 const clock=el('small');const finish=performance.now()+(s.end-s.now)*1000
 function frame(){if(!progress.isConnected)return
 const t=Math.max(0,(finish-performance.now())/1000);progress.value=t;clock.textContent=Math.ceil(t)+' S';if(t)setTimeout(frame,120)}
 frame()
 if(s.actor)el('p',s.actor)
 el('h2',s.prompt)
 for(const role of s.roles||[])el('p',role)
 if(s.secret){
 const secret=el('div','',stage,'secret');secret.hidden=true
 const hide=()=>{secret.hidden=true;secret.textContent=''}
 button('Ver em privado',()=>{secret.textContent=s.secret;secret.hidden=false;setTimeout(hide,3500)})
 document.onvisibilitychange=hide
 }
 if(s.submitted){el('p','Recebido. Olha para a televisão.');return}
 if(!s.canAnswer){el('p','Segue as indicações na televisão.');return}
 let busy=false
 async function send(value){
 if(busy)return;busy=true
 try{const next=await request('answer',{room:s.room,step:s.step,value});show(next);navigator.vibrate?.(35)}
 catch(e){info.textContent=e.message;busy=false}
 }
 if(s.phase==='write'||s.kind==='estimate'){
 const input=el('input');input.maxLength=90;input.placeholder=s.phase==='write'?'Sem assinar…':'O teu palpite'
 if(s.phase!=='write')input.inputMode='numeric'
 button('Enviar',()=>{if(input.value.trim())send(s.phase==='write'?input.value:Number(input.value))},'main')
 }else if(s.kind==='order'){
 const order=[];el('p','Toca pela ordem certa.')
 s.options.forEach((v,i)=>button(v,e=>{order.push(i);e.target.disabled=true;e.target.textContent=order.length+' · '+v}))
 button('Recomeçar',()=>{version='';show(s)})
 button('Confirmar ordem',()=>{if(order.length===s.options.length)send(order)},'main')
 }else s.options.forEach((v,i)=>{if(!s.excluded.includes(i))button(v,()=>send(i))})
 button('Prefiro passar',()=>send('Passo'))
}
function connect(){
 if(!key)return
 const session=++epoch
 if(document.hidden)return
 const ws=socket=new WebSocket('wss://'+location.host+'/api/party/live')
 const timeout=setTimeout(()=>{if(session===epoch){ws.close();resume()}},7500)
 ws.onopen=()=>{if(session===epoch)ws.send(key)}
 ws.onmessage=e=>{clearTimeout(timeout);if(session===epoch)show(JSON.parse(e.data))}
 ws.onclose=()=>{clearTimeout(timeout);if(session===epoch)recover()}
}
async function recover(){
 if(!key)return
 clearTimeout(retry)
 const active=epoch
 if(!current&&!stage.childElementCount){el('p','A recuperar a ligação…');$('leave').hidden=false}
 try{const s=await request('state',{});if(active===epoch){show(s);retry=setTimeout(connect,1800)}}
 catch(e){if(key&&active===epoch){info.textContent='A recuperar a ligação…';retry=setTimeout(recover,Math.min(12000,1500*2**Math.min(3,failures++)))}}
}
function resume(){
 if(!key||!catalog)return
 ++epoch;socket?.close();clearTimeout(retry);if(!document.hidden)recover()
}
window.addEventListener('offline',()=>{if(key)info.textContent='Sem rede · volta ao Wi-Fi da ADEGA.'})
window.addEventListener('online',resume)
document.addEventListener('visibilitychange',resume)
window.addEventListener('pageshow',e=>{if(e.persisted)resume()})
request('catalog').then(c=>{if(c.protocol && c.protocol!==8){info.textContent='A versão do jogo mudou.';button('Atualizar a página',()=>location.reload());return}catalog=c;key?recover():join()}).catch(()=>{info.textContent='A sala está indisponível. Confirma a rede.';button('Voltar a tentar',()=>location.reload())})
