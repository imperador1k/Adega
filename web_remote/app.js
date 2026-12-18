'use strict';
const $=id=>document.getElementById(id);
let token=null, role=null, name='', control=null, visit=null, replacement=null, ready=false, busy=false, actionBusy=false, epoch=0, syncBusy=false, activeTab='home', social=null;
const apps=[['spotify','Spotify','Música e playlists'],['youtube','YouTube','Vídeos'],['kodi','Kodi','Cinema e séries'],['rtp','RTP Play','Televisão'],['radio','Rádio','Estações'],['steam','Steam','Big Picture'],['lutris','Lutris','Jogos PC'],['retroarch','RetroArch','Clássicos']];
const permissions=[['REMOTE_CONTROL','Touchpad e teclado'],['VOLUME','Volume'],['PLAYBACK','Reprodução'],['LAUNCH_SAFE_APP','Aplicações seguras'],['SUGGEST_MUSIC','Sugerir músicas'],['VOTE_MUSIC','Votar']];
const errors={INVALID_CREDENTIALS:'Credenciais incorretas.',UNAUTHENTICATED:'Sessão terminada. Volta a entrar.',FORBIDDEN:'Não tens autorização para esta operação.',CONTROL_BUSY:'O comando está com outra pessoa.',STALE_CONTROL:'O comando deixou de estar disponível.',CORE_UNAVAILABLE:'Não foi possível contactar a ADEGA.',RATE_LIMITED:'Aguarda antes de tentar novamente.',APP_ALREADY_OPEN:'Esta aplicação já está aberta.',APP_OTHER_OPEN:'Regressa primeiro à ADEGA.',NO_GATHERING:'Não existe convívio ativo.'};
function notice(text){$('message').textContent=text||'';}
function errorText(e){return errors[e.code]||('Operação não concluída: '+(e.code||'ligação indisponível'));}
async function api(path,body,auth=true){
  if(location.protocol!=='https:')throw {code:'HTTPS_REQUIRED'};
  const headers={'Accept':'application/json'};
  if(auth&&token)headers.Authorization='Bearer '+token;
  if(body!==undefined)headers['Content-Type']='application/json';
  const abort=new AbortController(), timer=setTimeout(()=>abort.abort(),6000);
  try{
    const r=await fetch('/api/v2/'+path,{method:body===undefined?'GET':'POST',headers,body:body===undefined?undefined:JSON.stringify(body),credentials:'omit',cache:'no-store',redirect:'error',signal:abort.signal});
    const data=r.status===204?{}:await r.json();
    if(!r.ok)throw {code:data.error?.code||'HTTP_'+r.status,detail:data.error,status:r.status};
    return data;
  }finally{clearTimeout(timer);}
}
function canSend(){return ready&&token&&control?.in_control&&Number.isSafeInteger(control.controller?.generation)&&!document.hidden;}
function resetInput(){gesture=null;dx=0;dy=0;}
function render(){
  $('welcome').hidden=!!token;$('signed').hidden=!token;
  $('connection').textContent=ready?'Ligação local':'Sem ligação';$('connection').classList.toggle('ok',ready);
  $('guest-show').disabled=!ready||busy;$('host-show').disabled=!ready||busy;$('login').disabled=!ready||busy;$('redeem').disabled=!ready||busy;
  if(!token)return;
  $('greeting').textContent='Olá, '+name+'.';$('profile-name').textContent=name;$('role').textContent=({OWNER:'Proprietário',ADMIN:'Administrador',GUEST:'Convidado'})[role]||role;
  $('control-state').textContent=control?.in_control?'Tens o comando':control?.controller?'Comando ocupado':'Sem comando';
  $('take').hidden=!!control?.in_control;$('take').disabled=busy||!ready||(role==='GUEST'&&!social?.permissions?.includes('REMOTE_CONTROL'));
  $('release').hidden=!control?.in_control;$('release').disabled=busy;
  $('pad').setAttribute('aria-disabled',String(!canSend()));
  document.querySelectorAll('[data-app],[data-click],[data-key],[data-scroll],#home-tv,#keyboard button,#keyboard input,[data-volume],[data-media],#mute').forEach(el=>{el.disabled=!canSend()||(role==='GUEST'&&(el.hasAttribute('data-app')||el.hasAttribute('data-volume')||el.hasAttribute('data-media')||el.id==='mute'));});
  $('audio').hidden=role==='GUEST';$('apps').hidden=role==='GUEST';
}
function tab(id){activeTab=id;document.querySelectorAll('.tab').forEach(el=>el.hidden=el.id!==id);document.querySelectorAll('[data-tab]').forEach(el=>{if(el.dataset.tab===id)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');});if(id==='social')refreshSocial();}
function clear(){epoch++;token=null;role=null;name='';control=null;social=null;visit=null;replacement=null;resetInput();$('password').value='';$('host-form').hidden=true;$('guest-form').hidden=true;$('redeem').hidden=true;$('cancel-visit').hidden=true;$('login').textContent='Iniciar sessão';render();}
function fail(e){if(e.status===401&&token){clear();}else if(e.status===403||e.status===409||!e.status){control=null;resetInput();}notice(errorText(e));render();}
async function guarded(fn){if(busy)return;busy=true;render();try{await fn();}catch(e){fail(e);}finally{busy=false;render();}}
async function health(){
  ready=false;render();
  try{const h=await api('health',undefined,false),k=await api('kiosk/health',undefined,false);ready=h.status==='ok'&&h.mode==='linux-pilot'&&h.version==='0.6-dev'&&k.status==='ok'&&k.target==='adega-kiosk'&&k.bridge===true;notice(ready?'':'Servidor incompatível ou ponte indisponível.');}
  catch(e){notice(errorText(e));}
  render();
}
async function enter(data,guest=false){if(typeof data.access_token!=='string')throw {code:'INVALID_RESPONSE'};epoch++;token=data.access_token;role=guest?'GUEST':data.role;name=data.display_name||'Convidado';control=null;replacement=null;visit=null;tab(guest?'social':'home');render();await sync();}
$('host-show').onclick=()=>{$('host-form').hidden=false;$('guest-form').hidden=true;};
$('guest-show').onclick=()=>{$('guest-form').hidden=false;$('host-form').hidden=true;replacement=null;$('login').textContent='Iniciar sessão';};
$('account').onchange=()=>{replacement=null;$('login').textContent='Iniciar sessão';$('password').value='';};
$('host-form').onsubmit=e=>{e.preventDefault();guarded(async()=>{if(!ready)return;const body={account:$('account').value,password:$('password').value,device_label:'ADEGA Remote Web'};$('password').value='';if(replacement){if(replacement.account!==body.account)return;body.replace_session_id=replacement.id;}
try{const data=await api('auth/login',body,false);await enter(data);}
catch(e){replacement=null;$('login').textContent='Iniciar sessão';if(e.code==='SESSION_ACTIVE'&&e.detail?.active_session_id){if(confirm('Esta conta já está ligada noutro dispositivo. Queres terminar essa sessão?')){replacement={account:body.account,id:e.detail.active_session_id};$('login').textContent='Substituir sessão anterior';notice('Introduz novamente a palavra-passe para confirmar.');}return;}throw e;}
finally{body.password='';}});};
$('guest-form').onsubmit=e=>{e.preventDefault();guarded(async()=>{if(!ready||visit)return;visit=await api('social/request',{display_name:$('guest-name').value.trim()},false);$('guest-form').hidden=true;$('redeem').hidden=false;$('cancel-visit').hidden=false;notice('Pedido enviado. Aguarda a autorização do anfitrião.');});};
$('redeem').onclick=()=>guarded(async()=>{if(!visit)return;const r=await api('social/redeem',{request_id:visit.request_id,handle:visit.handle},false);if(r.state==='REDEEMED'&&r.access_token)await enter(r,true);else notice('Estado do pedido: '+r.state);});
$('cancel-visit').onclick=()=>{visit=null;$('redeem').hidden=true;$('cancel-visit').hidden=true;notice('Pedido abandonado neste dispositivo.');};
$('retry').onclick=health;
async function sync(){
 if(!token||syncBusy||busy||document.hidden)return;syncBusy=true;const e=epoch;
 try{const s=await api(role==='GUEST'?'social':'status');if(e!==epoch)return;
 if(role==='GUEST'){social=s;if(!s.permissions?.includes('REMOTE_CONTROL'))control=null;else {const c=await api('status');if(e===epoch)control=c;}}
 else control=s;
 ready=true;render();
 }catch(err){if(e===epoch)fail(err);}finally{syncBusy=false;}
}
$('take').onclick=()=>guarded(async()=>{if(!ready)return;const e=epoch;const c=await api('control/acquire',{});if(e===epoch)control=c;notice('');});
$('release').onclick=()=>guarded(async()=>{const g=control?.controller?.generation;control=null;resetInput();render();if(g)await api('control/release',{generation:g});});
$('logout').onclick=()=>guarded(async()=>{if(!confirm('Terminar sessão?'))return;await api(role==='GUEST'?'social/guest/logout':'auth/logout',{});clear();notice('Sessão terminada.');});
setInterval(async()=>{if(!token||document.hidden||busy||syncBusy)return;if(control?.in_control){syncBusy=true;const e=epoch;try{const c=await api('control/heartbeat',{generation:control.controller.generation});if(e===epoch)control=c;}catch(err){if(e===epoch)fail(err);}finally{syncBusy=false;render();}}else await sync();},10000);
document.addEventListener('visibilitychange',()=>{resetInput();if(document.hidden){const g=control?.controller?.generation;const held=control?.in_control;control=null;render();if(token&&held&&g)api('control/release',{generation:g}).catch(()=>{});}else sync();});
window.addEventListener('pagehide',resetInput);
async function action(name,args){
 if(!canSend()||actionBusy||busy)return false;
 const e=epoch,g=control.controller.generation;actionBusy=true;
 try{const r=await api('actions',{generation:g,action:name,args});if(e===epoch&&(r.mode!=='linux-pilot'||r.generation!==g||r.action!==name||r.status!=='accepted'))throw {code:'INVALID_RESPONSE'};return true;}
 catch(err){if(e===epoch)fail(err);return false;}finally{actionBusy=false;}
}
for(const [id,title,subtitle] of apps){const b=document.createElement('button');b.dataset.app=id;b.textContent=title;const sub=document.createElement('small');sub.textContent=subtitle;b.append(sub);b.onclick=()=>action('app.launch',{id});$('apps').append(b);}
document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>tab(b.dataset.tab));$('open-remote').onclick=()=>tab('remote');
document.querySelectorAll('[data-key]').forEach(b=>b.onclick=()=>action('keyboard.key',{key:b.dataset.key}));
document.querySelectorAll('[data-click]').forEach(b=>b.onclick=()=>action('pointer.click',{button:b.dataset.click,count:1}));
document.querySelectorAll('[data-scroll]').forEach(b=>b.onclick=()=>action('pointer.scroll',{steps:Number(b.dataset.scroll)}));
document.querySelectorAll('[data-volume]').forEach(b=>b.onclick=()=>action('audio.volume',{delta:Number(b.dataset.volume)}));
document.querySelectorAll('[data-media]').forEach(b=>b.onclick=()=>action('media.transport',{operation:b.dataset.media}));
$('mute').onclick=()=>action('audio.mute',{});$('home-tv').onclick=()=>action('app.home',{});
$('keyboard').onsubmit=async e=>{e.preventDefault();const text=$('text').value;if(text.trim()&&await action('keyboard.text',{text}))$('text').value='';};
$('sensitivity').oninput=()=>{$('sens-label').textContent=$('sensitivity').value+'%';};
let gesture=null,dx=0,dy=0;
const pad=$('pad'),clip=n=>Math.max(-200,Math.min(200,Math.round(n)));
pad.onpointerdown=e=>{if(!canSend()||gesture||!e.isPrimary)return;gesture={id:e.pointerId,x:e.clientX,y:e.clientY,start:Date.now(),distance:0};pad.setPointerCapture(e.pointerId);};
pad.onpointermove=e=>{if(!gesture||gesture.id!==e.pointerId||!canSend())return;const x=e.clientX-gesture.x,y=e.clientY-gesture.y,s=Number($('sensitivity').value)/100;dx=clip(dx+x*s);dy=clip(dy+y*s);gesture.distance+=Math.hypot(x,y);gesture.x=e.clientX;gesture.y=e.clientY;};
pad.onpointerup=e=>{if(!gesture||gesture.id!==e.pointerId)return;const tap=gesture.distance<8&&Date.now()-gesture.start<350;gesture=null;if(tap){dx=dy=0;action('pointer.click',{button:'left',count:1});}};
pad.onpointercancel=resetInput;pad.onlostpointercapture=()=>{gesture=null;};
setInterval(()=>{if(!canSend()){resetInput();return;}if(!actionBusy&&(dx||dy)){const x=dx,y=dy;dx=dy=0;action('pointer.move',{dx:x,dy:y});}},90);
function el(tag,text,parent){const n=document.createElement(tag);n.textContent=text;parent?.append(n);return n;}
function btn(text,parent,fn){const b=el('button',text,parent);b.onclick=()=>guarded(fn);return b;}
function input(parent,placeholder,max){const field=document.createElement('input');field.placeholder=placeholder;field.maxLength=max;field.setAttribute('aria-label',placeholder);parent.append(field);return field;}
async function refreshSocial(){if(!token||busy||document.hidden)return;const e=epoch;try{const data=await api('social');if(e===epoch){social=data;showSocial();render();}}catch(err){if(e===epoch)fail(err);}}
$('refresh-social').onclick=refreshSocial;
function showSocial(){
 const area=$('social-content');area.replaceChildren();if(!social)return;
 const g=social.gathering,host=role!=='GUEST';
 const call=async(path,data)=>{social=await api(path,data);showSocial();render();};
 if(!g){el('p',host?'Cria um convívio para receber os teus amigos.':'Não há convívio ativo.',area);if(host){const title=input(area,'Nome do convívio',80);btn('Iniciar convívio',area,()=>call('social/start',{title:title.value.trim()}));}return;}
 el('h2',g.title,area);el('p',g.party_mode?'Modo festa ativo':'Modo festa desativado',area);
 const change=(action,extra={})=>call('social/host',{gathering_id:g.id,action,...extra});
 if(host){btn(g.party_mode?'Desativar modo festa':'Ativar modo festa',area,()=>change('party',{enabled:!g.party_mode}));btn('Terminar convívio',area,async()=>{if(confirm('Terminar convívio e acessos dos convidados?'))await change('end');});
 el('h2','Pedidos de acesso',area);for(const r of social.requests||[]){const c=el('div','',area);c.className='card';el('h3',r.display_name,c);el('p',r.state,c);if(r.state==='PENDING'){btn('Aprovar',c,()=>change('approve',{target_id:r.id}));btn('Rejeitar',c,()=>change('reject',{target_id:r.id}));}}
 el('h2','Convidados',area);for(const guest of social.guests||[]){const c=el('div','',area);c.className='card';el('h3',guest.display_name,c);for(const [p,label] of permissions){const has=guest.permissions?.includes(p);btn((has?'Retirar ':'Dar ')+label,c,async()=>{if(p==='REMOTE_CONTROL'&&!has&&!confirm('Conceder touchpad e teclado a uma pessoa de confiança?'))return;await change('permission',{target_id:guest.id,permission:p,enabled:!has});});}btn('Revogar acesso',c,async()=>{if(confirm('Revogar este convidado?'))await change('revoke',{target_id:guest.id});});}}
 el('h2','Música',area);
 if(g.party_mode&&(host||social.permissions?.includes('SUGGEST_MUSIC'))){const title=input(area,'Título',100),artist=input(area,'Artista',100);btn('Sugerir música',area,()=>call('social/music',{gathering_id:g.id,action:'suggest',title:title.value,artist:artist.value}));}
 for(const song of social.music||[]){const c=el('div','',area);c.className='card';el('h3',song.title,c);el('p',song.artist||'',c);if(g.party_mode&&(host||social.permissions?.includes('VOTE_MUSIC')))btn('Votar',c,()=>call('social/music',{gathering_id:g.id,action:'vote',target_id:song.id}));if(host)btn('Remover',c,()=>change('remove_music',{target_id:song.id}));}
}
render();health();

// Optional party controls. The Core bearer remains in this page's memory.
(async function afterHours(){
  let catalog
  try{
    const reply=await fetch('/api/party/catalog')
    if(!reply.ok)return
    catalog=await reply.json()
  }catch{return}
  const link=document.createElement('a')
  link.href='/after/';link.className='party-link';link.textContent='After Hours   ·   Entrar com PIN'
  $('welcome').prepend(link)
  const host=document.createElement('details'), summary=document.createElement('summary')
  summary.textContent='ADEGA Originals   /   After Hours'
  host.append(summary);$('signed').prepend(host)
  const panel=document.createElement('div'), status=document.createElement('p')
  host.append(status,panel)
  let state,previous,working=false
  function add(tag,value=''){const item=document.createElement(tag);item.textContent=value;panel.append(item);return item}
  function select(label,values){
    const l=add('label',label),s=document.createElement('select')
    l.append(s);for(const [v,t] of Object.entries(values))s.add(new Option(t,v))
    return s
  }
  function btn(label,fn){const b=add('button',label);b.onclick=fn}
  function draw(){
    const s=state
    panel.replaceChildren()
    if(s.proposal){
      const d=s.proposalData
      add('h2','Pedido da televisão')
      add('p',d.command==='create'?[catalog.games[d.game],d.rounds+' rondas',d.category,d.difficulty,d.teams?'Equipas':'Individual'].join(' · '):
        ({pause:'Pausa',resume:'Retomar',replay:'Revanche',next:'Avançar fase',skip:'Saltar desafio',accept:'Atribuir pontos',close:'Fechar sala'})[d.command])
      for(const [op,title] of [['approve','Confirmar na TV'],['reject','Recusar']])
        btn(title,()=>command(op,{proposal:s.proposal}))
      return
    }
    if(s.phase==='idle'){
      const game=select('Jogo',catalog.games),group=add('input');group.value='Amigos';group.placeholder='Grupo';group.maxLength=36
      const rounds=select('Rondas',{1:1,3:3,5:5,8:8,12:12,20:20});rounds.value='5'
      const level=select('Intensidade máxima',catalog.levels)
      const cat=select('Categoria',Object.fromEntries(['Todas',...catalog.categories].map(c=>[c,c])))
      const diff=select('Dificuldade',{'Todas':'Todas','Fácil':'Fácil','Médio':'Médio','Difícil':'Difícil'})
      const teams=select('Classificação',{no:'Individual',yes:'Equipas · Ouro e Cobre'})
      const seconds=select('Tempo de resposta',{0:'Original',15:'15 s',30:'30 s',45:'45 s',60:'60 s'})
      const speed=select('Quiz',{no:'Só acertos',yes:'Bónus de rapidez'})
      const spies=select('Impostores',{1:1,2:2,3:3,4:4})
      const help=add('p')
      help.setAttribute('aria-live','polite')
      function explain(){
        const g=catalog.guides?.[game.value]
        if(!g)return
        help.textContent=g.minimum+' ou mais participantes · '+g.rule+' '+g.score
        for(const [field,choices] of [[cat,g.categories],[diff,g.difficulties]]){
          field.value='Todas'
          for(const opt of field.options)opt.disabled=opt.value!=='Todas'&&!choices.includes(opt.value)&&!(opt.value==='Da casa'&&['quiz','final'].includes(game.value))
        }
        speed.disabled=!['quiz','music','final'].includes(game.value)
        if(speed.disabled)speed.value='no'
        seconds.disabled=!g.timed
        if(!g.timed)seconds.value='0'
        spies.disabled=game.value!=='spy'
      }
      game.onchange=explain
      explain()
      btn('Abrir sala',()=>command('create',{game:game.value,group:group.value.trim()||'Amigos',seconds:+seconds.value,rounds:+rounds.value,level:+level.value,
        category:cat.value,difficulty:diff.value,teams:teams.value==='yes',speed:speed.value==='yes',spies:+spies.value}))
      btn('Épocas e conquistas',()=>command('history',{group:group.value}))
      btn('Criar pergunta da casa',()=>{
        panel.replaceChildren()
        add('h2','Pergunta da casa')
        const input=(label)=>{const i=add('input');i.placeholder=label;return i}
        const q=input('Pergunta'),opts=['Resposta certa','Alternativa 1','Alternativa 2','Alternativa 3'].map(input),note=input('Explicação')
        btn('Guardar pergunta',()=>command('question',{prompt:q.value,choices:opts.map(i=>i.value),note:note.value}))
        btn('Cancelar',draw)
      })
      return
    }
    add('h2',s.pin?'PIN · '+s.pin:s.title)
    add('p',s.players.length+' em jogo · Ronda '+s.round+'/'+s.rounds)
    if(s.phase==='lobby'){
      add('p',s.group+' · '+s.title)
      add('p',s.display?'Televisão ligada':'Abre After Hours na televisão.')
      s.players.forEach(({name,avatar,online},index)=>btn(avatar+' '+name+(online===false?' · sem sinal':'')+' · Retirar',()=>{
        if(confirm('Retirar '+name+' da sala?'))command('remove',{index,name})
      }))
    }
    if(s.phase==='paused')btn('Retomar',()=>command('resume'))
    if(s.end)btn('Pausa',()=>command('pause'))
    if(s.phase==='podium')btn('Revanche',()=>command('replay'))
    for(const p of s.ranking||[])add('p',p.name+' · '+p.score+' pts')
    if(s.prompt)add('p',s.prompt)
    if(s.result)add('p',s.result.title)
    if(s.phase==='judge')btn('Conseguiram · +100',()=>command('accept'))
    if(!['paused','podium'].includes(s.phase))btn(({lobby:'Começar',judge:'Sem pontos',result:s.round===s.rounds?'Mostrar pódio':'Próxima ronda'})[s.phase]||'Terminar fase',()=>command('next'))
    if(!['result','podium','lobby','paused'].includes(s.phase))btn('Saltar desafio',()=>command('skip'))
    btn('Fechar sala',()=>{if(confirm('Fechar a sala para todos?'))command('close')})
  }
  async function command(command,fields={}){
    if(working||!token||role!=='OWNER')return
    const session=epoch
    const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),8000)
    working=true
    try{
      const response=await fetch('/api/party/host',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},
        body:JSON.stringify({command,room:state?.room,step:state?.step,...fields}),signal:controller.signal})
      const data=await response.json()
      if(session!==epoch)return
      if(!response.ok){status.textContent=data.message||'Operação indisponível.';return}
      if(data.saved){
        if(!catalog.categories.includes('Da casa'))catalog.categories.push('Da casa')
        draw();status.textContent='Pergunta guardada. Escolhe a categoria Da casa.';return
      }
      if(data.history){
        panel.replaceChildren()
        add('h2','Galeria da fama')
        add('p',data.history.length+' partidas · Últimos 100 encontros')
        data.hall.forEach(p=>add('p',p.year+' · '+p.name+' · '+p.score+' pts · '+p.title+' · '+p.wins+' vitórias'))
        data.teams.forEach(t=>add('p',t.year+' · Equipa '+t.name+' · '+t.score+' pts'))
        data.history.slice(0,12).forEach(n=>add('p',new Date(n.stamp*1000).toLocaleDateString('pt-PT')+' · '+catalog.games[n.game]+' · '+n.scores.length+' participantes'))
        btn('Voltar',draw);return
      }
      state=data
      const id=[state.room,state.step,state.proposal,state.room&&state.display,JSON.stringify(state.players)].join('-')
      if(previous!==id){previous=id;status.textContent='';draw()}
    }catch{status.textContent='Sem resposta. Confirma o estado da sala.'}
    finally{clearTimeout(timeout);working=false}
  }
  host.ontoggle=()=>{if(host.open)command('state')}
  function refreshHost(){
    host.hidden=role!=='OWNER'
    if(host.hidden){host.open=false;state=previous=null;panel.replaceChildren();status.textContent=''}
    else if(host.open&&!document.hidden)command('state')
  }
  refreshHost();setInterval(refreshHost,2200)
})()
