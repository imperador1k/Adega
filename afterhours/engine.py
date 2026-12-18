"""One TV, one active room. All mutations run under the engine lock."""
import copy
import hashlib
import json
import random
import secrets
import sqlite3
import threading
import time
from collections import Counter
from datetime import datetime
from .catalog import TITLES, AVATARS, check, text, load, fingerprint, validate

RNG = random.SystemRandom()
# Only the host can end a round early. A deadline has exactly the same transition.
FLOW = {
    'quiz': [('answer',25)], 'music':[('answer',25)],
    'spy':[('clues',60),('discuss',40),('vote',25)],
    'likely':[('vote',25)], 'never':[('vote',25)],
    'anonymous':[('write',60),('vote',35)],
    'court':[('defence',60),('vote',25)],
    'five':[('perform',5),('judge',20)],
    'laugh':[('perform',30),('vote',20)],
    'wheel':[('spin',4),('perform',45)],
    'forbidden':[('perform',45),('judge',20)]
}
MINIMUM = {'spy':3,'court':4,'anonymous':3,'forbidden':4,'likely':2,'never':3,'laugh':2}
SKIP = 'Passo'


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def number(value, low, high):
    check(type(value) is int and low <= value <= high)
    return value


class Engine:
    def __init__(self, path, clock=time.time, cards=None):
        self.seen_at={}
        self.lock = threading.RLock()
        self.now = clock
        self.cards = cards or load()
        self.db = sqlite3.connect(path,check_same_thread=False)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS seen(g TEXT,card TEXT,t INTEGER,PRIMARY KEY(g,card));
        CREATE TABLE IF NOT EXISTS nights(id TEXT PRIMARY KEY,g TEXT,year INTEGER,stamp INTEGER,game TEXT,ranking TEXT);
        CREATE TABLE IF NOT EXISTS custom(id TEXT PRIMARY KEY,card TEXT);
        CREATE TABLE IF NOT EXISTS checkpoint(id INTEGER PRIMARY KEY,data TEXT);
        """)
        self.cards=validate(self.cards+[json.loads(c) for c, in self.db.execute('SELECT card FROM custom')])
        self.r = None
        row = self.db.execute('SELECT data FROM checkpoint WHERE id=1').fetchone()
        if row:
            self.r = json.loads(row[0])
            self.r['phase']='lobby'
            self.r['step']+=1
            self.r['end']=0
            self.tick()

    def save(self):
        # No answers, roles, words, raw tokens or live prompts on disk.
        if self.r and self.r['phase']!='podium':
            data={k:self.r[k] for k in ('id','pin','host','expires','players','config','round','step')}
            data['match']=self.r.get('match',self.r['id'])
            self.db.execute('INSERT OR REPLACE INTO checkpoint VALUES(1,?)',(json.dumps(data),))
        else:
            self.db.execute('DELETE FROM checkpoint')
        self.db.commit()

    def question(self,data):
        check(not self.r,'Fecha a sala antes de editar o catálogo.')
        c=dict(game='quiz',id='local-'+secrets.token_hex(8),prompt=text(data.get('prompt'),180),
               level=0,category='Da casa',difficulty='Médio',kind='choice',answer=0,
               choices=data.get('choices'),note=text(data.get('note'),200))
        validate(self.cards+[c])
        self.db.execute('INSERT INTO custom VALUES(?,?)',(c['id'],json.dumps(c)))
        self.db.commit()
        self.cards.append(c)

    def tick(self):
        r=self.r
        if r and self.now()>=r['expires']:
            self.r=None
            self.save()
        elif r and r['end'] and self.now()>=r['end']:
            self.advance()

    def create(self,host,data):
        check(not self.r,'Já há uma sala aberta.')
        game=data.get('game','quiz')
        check(game in TITLES)
        config=dict(game=game, group=text(data.get('group','Amigos'),36),
                    rounds=number(data.get('rounds',5),1,30), level=number(data.get('level',0),0,2),
                    teams=data.get('teams') is True or game=='forbidden',
                    speed=data.get('speed') is True, spies=number(data.get('spies',1),1,4),
                    category=text(data.get('category','Todas'),40),
                    difficulty=text(data.get('difficulty','Todas'),16),
                    seconds=number(data.get('seconds',0),0,90))
        check(config['seconds'] in (0,10,15,20,25,30,45,60,90),'Tempo inválido.')
        eligible=[c for c in self.cards if self.accept(c,config)]
        check(eligible,'Sem conteúdos com estes filtros.')
        self.seen_at.clear()
        self.r=dict(id=secrets.token_hex(12),pin=f'{secrets.randbelow(1000000):06d}',host=host,
                    expires=self.now()+14400,players=[],config=config,round=0,step=0,phase='lobby',end=0)
        self.save()

    @staticmethod
    def accept(c,cfg):
        return (cfg['game'] in ('final',c['game']) and c['level']<=cfg['level']
                and cfg['category'] in ('Todas',c['category'])
                and (cfg['difficulty']=='Todas' or c.get('difficulty')==cfg['difficulty']))

    def join(self,data):
        r=self.r
        check(r and r['phase']=='lobby' and data.get('pin')==r['pin'],'PIN inválido ou entradas fechadas.')
        name=text(data.get('name'),18)
        check(fingerprint(name) and all(fingerprint(p['name'])!=fingerprint(name) for p in r['players']),'Escolhe outra alcunha.')
        check(len(r['players'])<24,'A sala está cheia.')
        avatar=number(data.get('avatar',0),0,len(AVATARS)-1)
        key=secrets.token_urlsafe(32)
        r['players'].append(dict(name=name,avatar=AVATARS[avatar],key=digest(key),score=0,
                                 profile=data.get('profile') is True,team=('Ouro','Cobre')[len(r['players'])%2]))
        self.seen_at[digest(key)]=self.now()
        self.save()
        return key

    def manage(self,command,data):
        r=self.r
        phase=r['phase']
        if command=='remove':
            check(phase=='lobby','Só podes retirar jogadores antes da partida.')
            index=number(data.get('index'),0,len(r['players'])-1)
            check(data.get('name')==r['players'][index]['name'],'A lista mudou.')
            self.seen_at.pop(r['players'].pop(index)['key'],None)
            for i,player in enumerate(r['players']):
                player['team']=('Ouro','Cobre')[i%2]
        elif command=='pause':
            check(r['end'] and phase!='paused','Não há temporizador ativo.')
            r.update(remaining=max(.01,r['end']-self.now()),previous=phase,phase='paused',end=0)
        elif command=='resume':
            check(phase=='paused','A partida não está em pausa.')
            r.update(phase=r.pop('previous'),end=self.now()+r.pop('remaining'))
        elif command=='replay':
            check(phase=='podium','Termina a partida primeiro.')
            # Keep the room and tickets. Each match has a distinct history key.
            for player in r['players']:
                player['score']=0
            keep={k:r[k] for k in ('id','host','players','config','step','expires')}
            r.clear()
            r.update(keep,match=secrets.token_hex(12),pin=f'{secrets.randbelow(1000000):06d}',
                     phase='lobby',round=0,end=0)
        else:
            raise ValueError('Operação inválida.')
        r['step']+=1
        self.save()

    def player(self,key):
        h=digest(key)
        if self.r:
            for i,p in enumerate(self.r['players']):
                if secrets.compare_digest(p['key'],h):
                    return i
        raise PermissionError

    def pick(self):
        r=self.r
        cfg=r['config']
        n=len(r['players'])
        check(n,'Falta juntar jogadores.')
        pool=[c for c in self.cards if self.accept(c,cfg) and n>=MINIMUM.get(c['game'],1)
              and (c['game']!='spy' or cfg['spies']*2<n)]
        check(pool,'Faltam jogadores para esta configuração.')
        if cfg['game']=='final':
            games={c['game'] for c in pool}
            game=RNG.choice(sorted(games-{r.get('game')} or games))
            pool=[c for c in pool if c['game']==game]
        seen=dict(self.db.execute('SELECT card,t FROM seen WHERE g=?',(cfg['group'],)))
        oldest=min(seen.get(c['id'],0) for c in pool)
        c=RNG.choice([c for c in pool if seen.get(c['id'],0)==oldest])
        self.db.execute('INSERT OR REPLACE INTO seen VALUES(?,?,?)',(cfg['group'],c['id'],max(seen.values(),default=0)+1))
        c=copy.deepcopy(c)
        if c.get('kind') in ('choice','order'):
            permutation=RNG.sample(range(len(c['choices'])),len(c['choices']))
            c['choices']=[c['choices'][i] for i in permutation]
            c['answer']=([permutation.index(i) for i in c['answer']] if c['kind']=='order'
                         else permutation.index(c['answer']))
        order=RNG.sample(range(n),n)
        r.update(card=c,game=c['game'],turn=order[0],order=order,round=r['round']+1,
                 spies=order[:cfg['spies']],entries=[],result={},phaseIndex=-1)
        self.stage()
        self.save()

    def stage(self):
        r=self.r
        r['phaseIndex']+=1
        phase,duration=FLOW[r['game']][r['phaseIndex']]
        if phase in ('answer','vote','write') and r['config'].get('seconds'):
            duration=r['config']['seconds']
        r.update(phase=phase,step=r['step']+1,end=self.now()+duration,duration=duration,answers={})

    def options(self):
        r=self.r
        if r['phase']=='answer':
            return r['card']['choices']
        if r['phase']!='vote':
            return []
        return {'likely':[p['name'] for p in r['players']], 'spy':[p['name'] for p in r['players']],
                'never':['Já fiz','Nunca fiz'], 'court':['Culpado','Inocente'],
                'laugh':['Ri-me','Resisti'], 'anonymous':[v for _,v in r['entries']]}[r['game']]

    def allowed(self,i):
        r=self.r
        if i is None or r['phase'] not in ('answer','write','vote'):
            return False
        return not (r['phase']=='vote' and ((r['game']=='court' and i in r['order'][:3]) or
                    (r['game']=='laugh' and i==r['turn'])))

    def submit(self,i,data):
        r=self.r
        check(data.get('room')==r['id'] and data.get('step')==r['step'] and self.allowed(i),'Esta fase terminou.')
        check(i not in r['answers'],'Já respondeste.')
        v=data.get('value')
        if v!=SKIP:
            if r['phase']=='write':
                v=text(v,90)
            elif r['card'].get('kind')=='estimate':
                number(v,-10**8,10**8)
            elif r['card'].get('kind')=='order':
                check(isinstance(v,list) and all(type(x) is int for x in v) and sorted(v)==list(range(len(self.options()))))
            else:
                number(v,0,len(self.options())-1)
                check(v not in self.excluded(i),'Escolhe outra opção.')
        r['answers'][i]=(v,max(0,min(1,(r['end']-self.now())/r['duration'])))

    def excluded(self,i):
        r=self.r
        if r['game']=='spy':
            return [i]
        return [k for k,(owner,_) in enumerate(r['entries']) if owner==i]

    def advance(self,success=False,skip=False):
        r=self.r
        if r['phase'] in ('lobby','result'):
            if r['round']>=r['config']['rounds']:
                return self.finish()
            return self.pick()
        check(r['phase'] not in ('podium','paused'))
        if not skip and r['phaseIndex']+1<len(FLOW[r['game']]):
            if r['phase']=='write':
                r['entries']=[(i,v) for i,(v,_) in r['answers'].items() if v!=SKIP]
                RNG.shuffle(r['entries'])
            self.stage()
            return
        self.score(success,skip)
        r.update(phase='result',step=r['step']+1,end=0,answers={},entries=[])
        self.save()

    def score(self,success,skip):
        r=self.r
        c,g,p=r['card'],r['game'],r['players']
        votes={i:v for i,(v,_) in r['answers'].items() if v!=SKIP}
        res=r['result']
        res['title']='Desafio saltado' if skip else 'Ronda terminada'
        if skip:
            return
        if g in ('quiz','music'):
            ans=c['answer']
            opts=c['choices']
            if c['kind']=='estimate':
                label=str(ans)
                nearest=min((abs(x-ans) for x in votes.values()),default=None)
                winners=[i for i,v in votes.items() if abs(v-ans)==nearest]
            else:
                label=' → '.join(opts[a] for a in ans) if isinstance(ans,list) else opts[ans]
                winners=[i for i,v in votes.items() if v==ans]
            res.update(title=label,note=c['note'],correct=len(winners))
            for i in winners:
                p[i]['score']+=100+(int(50*r['answers'][i][1]) if r['config']['speed'] else 0)
        elif g in ('five','forbidden'):
            if success:
                p[r['turn']]['score']+=100
            res['title']='Conseguiram!' if success else 'Sem pontos nesta ronda'
            if g=='forbidden':
                res['note']=c['word']
        elif g=='wheel':
            res['title']='A sorte está lançada'
        else:
            counts=Counter(votes.values())
            labels=self.options()
            if g=='never' and len(votes)<3:
                res['title']='São precisos três votos para revelar o total.'
                return
            res['bars']=[[label,counts[i]] for i,label in enumerate(labels)]
            top=[i for i,v in counts.items() if v==max(counts.values())]
            res['title']=labels[top[0]] if len(top)==1 else 'Empate' if top else 'Sem votos'
            if g=='spy':
                res.update(title=c['word'],note='Impostores · '+', '.join(p[i]['name'] for i in r['spies']))
                if votes:
                    caught=len(top)==1 and top[0] in r['spies']
                    for i,person in enumerate(p):
                        if (i not in r['spies'])==caught:
                            person['score']+=100
            elif g=='anonymous':
                for i,n in counts.items():
                    p[r['entries'][i][0]]['score']+=n*50
            elif g=='laugh' and counts[0]>counts[1]:
                p[r['turn']]['score']+=100

    def board(self):
        r=self.r
        rows=[{k:p[k] for k in ('name','avatar','score','team')} for p in r['players']]
        if r['config']['teams'] or r.get('game')=='forbidden':
            rows=[dict(name=t,avatar='◆',score=sum(p['score'] for p in rows if p['team']==t)) for t in ('Ouro','Cobre')]
        return sorted(rows,key=lambda p:-p['score'])

    def finish(self):
        r=self.r
        ranking=[{'name':p['name'] if p['profile'] else None,'score':p['score'],'team':p['team'] if r['config']['teams'] else None} for p in r['players']]
        self.db.execute('INSERT OR IGNORE INTO nights VALUES(?,?,?,?,?,?)',
            (r.get('match',r['id']),r['config']['group'],datetime.fromtimestamp(self.now()).year,int(self.now()),r['config']['game'],json.dumps(ranking)))
        r.update(phase='podium',step=r['step']+1,end=0,answers={},entries=[])
        self.save()

    def season(self,group):
        rows=self.history(group)
        points=Counter()
        titles=Counter()
        teams=Counter()
        for row in rows:
            scores=row['scores']
            best=max((p['score'] for p in scores),default=0)
            for p in scores:
                if p['name']:
                    k=(row['year'],p['name'])
                    points[k]+=p['score']
                    if p['score']==best and best:
                        titles[k]+=1
                if p.get('team'):
                    teams[(row['year'],p['team'])]+=p['score']
        hall=[dict(year=k[0],name=k[1],score=v,wins=titles[k],
                   title='Lenda do sofá' if titles[k]>=3 else 'Dono do serão' if titles[k] else 'Residente da casa')
              for k,v in points.most_common()]
        return dict(history=rows,hall=hall,teams=[dict(year=k[0],name=k[1],score=v) for k,v in teams.most_common()])

    def history(self,group):
        rows=self.db.execute('SELECT year,stamp,game,ranking FROM nights WHERE g=? ORDER BY stamp DESC LIMIT 100',(text(group,36),))
        return [dict(year=y,stamp=t,game=g,scores=json.loads(s)) for y,t,g,s in rows]

    def view(self,i=None,screen=False):
        r=self.r
        if not r:
            return {'phase':'idle'}
        phase=r['phase']
        game=r.get('game',r['config']['game'])
        players=[{k:v for k,v in p.items() if k not in ('profile','key')} for p in r['players']]
        out=dict(room=r['id'],step=r['step'],phase=phase,end=r['end'],now=self.now(),duration=r.get('duration',0),
                 round=r['round'],rounds=r['config']['rounds'],game=game,title=TITLES[game],
                 players=players,teams=r['config']['teams'] or game=='forbidden')
        if screen:
            from .guide import guide
            out['guide']=guide(game)
            out['received']=len(r.get('answers',{}))
            for player,private in zip(players,r['players']):
                player['online']=self.now()-self.seen_at.get(private['key'],float('-inf'))<35
        if screen and phase=='lobby':
            out.update(pin=r['pin'],group=r['config']['group'])
        if i is not None:
            out['me']=i
        if phase in ('lobby','paused'):
            return out
        if phase in ('result','podium'):
            out['ranking']=self.board()
            if phase=='result':
                out['result']=r['result']
            return out
        c=r['card']
        out.update(options=self.options(),kind=c.get('kind','choice'),category=c['category'])
        name=players[r['turn']]['name']
        if game=='spy':
            out['prompt']={'clues':'Uma pista por pessoa, sem dizer a palavra.','discuss':'Discutam as pistas. Quem está a improvisar?','vote':'Quem é o impostor?'}[phase]
            if i is not None:
                out['secret']='És o impostor' if i in r['spies'] else c['word']
        elif game=='forbidden':
            out['prompt']=name+' · Dá pistas à equipa '+players[r['turn']]['team']
            if i==r['turn']:
                out['secret']=c['word']+' · Não digas '+', '.join(c['banned'])
        else:
            out['prompt']=c['prompt']
            if game=='court':
                out['roles']=[role+' · '+players[j]['name'] for role,j in zip(('Defesa','Acusado','Juiz'),r['order'])]
            if game in ('wheel','five','laugh') and (phase!='spin' or screen):
                out['actor']=('Equipa '+players[r['turn']]['team'] if c['category']=='Equipas' else name)
            if c.get('kind')=='tone' and screen:
                out['notes']=[[392,494,587,698],[698,587,494,392],[392,494,587,494,392]][c['answer']]
        if i is not None:
            out.update(submitted=i in r['answers'],canAnswer=self.allowed(i),excluded=self.excluded(i))
        return out
