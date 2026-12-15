"""Private, curated packs. Never expose this directory via the asset handler."""
import json
import re
import unicodedata
from pathlib import Path

TITLES = dict(quiz='Quiz da Adega', wheel='Roleta da Adega', spy='O Impostor',
              likely='Quem é Mais Provável?', never='Eu Nunca', music='Desafio Musical',
              five='5 Segundos', anonymous='Respostas Anónimas', forbidden='Palavra Proibida',
              laugh='Não Te Rias', court='O Tribunal da Adega', final='A Grande Final')
LEVELS = ('Descontraído','Engraçado','Atrevido')
AVATARS = ('🦊','🐻','🐸','🦉','🐝','🐙','🐧','🦁','🐯','🐢','🐬','🦄')
ROOT = Path(__file__).parent


def check(ok, msg='Pedido inválido.'):
    if not ok:
        raise ValueError(msg)


def text(value, limit=120):
    check(type(value) is str and 0 < len(value.strip()) <= limit and value.isprintable())
    return value.strip()


def fingerprint(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalnum())


def validate(items):
    check(isinstance(items,list) and items)
    ids, phrases = set(),set()
    for c in items:
        check(isinstance(c,dict) and {'id','game','prompt','category','level'} <= c.keys())
        check(not c.keys() - {'id','game','prompt','category','level','kind','choices','answer','note','word','banned','difficulty'})
        key = text(c['id'],64)
        phrase = fingerprint(text(c['prompt'],220))
        check(re.fullmatch('[a-z0-9_-]+',key) and key not in ids and phrase and phrase not in phrases,'Conteúdo repetido ou identificador inválido.')
        ids.add(key)
        phrases.add(phrase)
        text(c['category'],40)
        check(c['game'] in TITLES and c['game']!='final' and type(c['level']) is int and 0<=c['level']<=2)
        if c['game'] in ('quiz','music'):
            check({'answer','note','difficulty','kind','choices'} <= c.keys())
            text(c['note'],250)
            check(c['difficulty'] in ('Fácil','Médio','Difícil'))
            opts,ans = c['choices'],c['answer']
            check(type(opts) is list and len(opts)<=5 and len({text(o,72).casefold() for o in opts})==len(opts))
            if c['kind']=='estimate':
                check(not opts and type(ans) is int and abs(ans)<=10**8)
            elif c['kind']=='order':
                check(2<=len(opts) and isinstance(ans,list) and all(type(i) is int for i in ans) and sorted(ans)==list(range(len(opts))))
            else:
                check(c['kind'] in ('choice','boolean','tone') and len(opts)>=2 and type(ans) is int and 0<=ans<len(opts))
                if c['kind']=='tone':
                    check(set(opts)=={'Ascendente','Descendente','Em arco'})
        else:
            check(not c.keys() & {'choices','answer','note','kind','difficulty'})
        if c['game'] in ('spy','forbidden'):
            text(c.get('word'),50)
            if c['game']=='forbidden':
                check(isinstance(c.get('banned'),list) and 2<=len(c['banned'])<=6)
                for w in c['banned']:
                    text(w,40)
    return items


def load(directory=ROOT/'packs'):
    cards=[]
    for path in sorted(directory.glob('*.json')):
        pack=json.loads(path.read_text())
        check(pack['schema']==1 and type(pack['cards']) is list)
        cards.extend(pack['cards'])
    return validate(cards)
