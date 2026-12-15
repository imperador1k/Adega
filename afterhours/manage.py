"""Owner CLI for a stopped party service. Backups exclude room tickets and active rounds."""
import argparse
import json
import os
from pathlib import Path
import time

from .catalog import load, validate, check, text, TITLES
from .engine import Engine, number

DB=Path.home()/'.local/state/adega-after-hours/party.sqlite3'


def backup(e,path):
    data={'schema':1,'cards':[json.loads(c) for c, in e.db.execute('SELECT card FROM custom')],
          'seen':list(e.db.execute('SELECT g,card,t FROM seen')),
          'nights':list(e.db.execute('SELECT id,g,year,stamp,game,ranking FROM nights'))}
    with path.open('x') as out:
        json.dump(data,out,ensure_ascii=False,indent=2)


def restore(e,data):
    check(data['schema']==1 and type(data['cards']) is list)
    validate(load()+data['cards'])
    with e.db:
        for table in ('checkpoint','custom','seen','nights'):
            e.db.execute('DELETE FROM '+table)
        for card in data['cards']:
            e.db.execute('INSERT INTO custom VALUES (?,?)',(card['id'],json.dumps(card)))
        for g,card,t in data['seen']:
            e.db.execute('INSERT INTO seen VALUES (?,?,?)',(text(g,36),text(card,64),number(t,0,10**9)))
        for id_,g,y,t,game,rank in data['nights']:
            check(game in TITLES)
            rows=json.loads(rank)
            check(isinstance(rows,list) and len(rows)<=24)
            for p in rows:
                check(set(p)=={'name','score','team'} and p['team'] in (None,'Ouro','Cobre'))
                if p['name'] is not None:
                    text(p['name'],18)
                number(p['score'],0,10**6)
            e.db.execute('INSERT INTO nights VALUES(?,?,?,?,?,?)',
                         (text(id_,24),text(g,36),number(y,1970,3000),number(t,0,10**11),game,rank))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['validate','add','export','restore','erase'])
    parser.add_argument('path',nargs='?',type=Path)
    parser.add_argument('--confirm',action='store_true')
    args=parser.parse_args()
    if args.action=='validate':
        print(len(load()),'conteúdos válidos')
        return
    os.umask(0o077)
    DB.parent.mkdir(parents=True,exist_ok=True)
    e=Engine(DB)
    try:
        if args.action=='export':
            backup(e,args.path)
        elif args.action=='erase':
            check(args.confirm)
            e.db.execute('PRAGMA secure_delete=ON')
            restore(e,dict(schema=1,cards=[],seen=[],nights=[]))
            e.db.execute('VACUUM')
        else:
            check(args.path.stat().st_size<=8000000)
            data=json.loads(args.path.read_text())
            if args.action=='restore':
                check(args.confirm)
                backup(e,DB.with_name('before-restore-'+str(time.time_ns())+'.json'))
                restore(e,data)
            else:
                check(data['schema']==1 and type(data['cards']) is list)
                validate(e.cards+data['cards'])
                with e.db:
                    for card in data['cards']:
                        e.db.execute('INSERT INTO custom VALUES(?,?)',(card['id'],json.dumps(card)))
    finally:
        e.db.close()


if __name__=='__main__':
    main()
