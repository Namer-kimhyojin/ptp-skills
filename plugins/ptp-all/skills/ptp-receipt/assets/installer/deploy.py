"""Account preflight -> Cloudflare Access -> D1 -> Worker. Never edits a subscription."""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import urllib.error
import urllib.request
import urllib.parse
from pathlib import Path

import check
import transfer
from prepare import FREE_HOST,settings,config,is_free_host
from cloud import API,NoRedirect,check_free,plan,access
from transfer import require,ROOT

STATE=ROOT/'.install-state.json'


def info():
    saved=json.loads((ROOT/'install.json').read_text(encoding='utf8'))
    verified=settings(saved["team"],saved["host"],','.join(saved["emails"]))
    require(verified==saved,"대상 정보가 변경되었습니다. 새 폴더에서 준비하세요.")
    return verified


def load_state(site):
    state=json.loads(STATE.read_text(encoding='utf8')) if STATE.exists() else {}
    stamp=hashlib.sha256(json.dumps(site,sort_keys=True).encode()).hexdigest()
    require(state.setdefault('install',stamp)==stamp,"설치 폴더의 소유 팀 또는 호스트가 다릅니다.")
    def persist():
        temp=STATE.with_suffix('.tmp')
        temp.write_text(json.dumps(state,indent=2),encoding='utf8')
        temp.replace(STATE)
    return state,persist


def verify_anonymous(site,issuer,aud):
    http=urllib.request.build_opener(NoRedirect)
    for path in ['/','/api/ledger','/api/install-status','/api/ledger/image?id=denied','/ocr/worker.js','/ledger-ui.js']:
        try:
            with http.open('https://'+site['host']+path,timeout=20) as resp:
                code,h=resp.status,resp.headers
        except urllib.error.HTTPError as err:
            code,h=err.code,err.headers
        dest=urllib.parse.urlsplit(h.get('Location',''))
        require(code in (301,302,303,307,308) and 'https://'+dest.netloc==issuer
                and dest.path.startswith('/cdn-cgi/access/login/')
                and urllib.parse.parse_qs(dest.query).get('kid')==[aud],"Access 로그인 이동 또는 앱 AUD 검증 실패. 운영 전환 중지.")
    print("비로그인 6개 경로에서 동일한 Access 앱으로 이동 확인")


def verify_binding(api,site,state):
    base='/workers/scripts/'+site['worker']
    sub=api.read(base+'/subdomain')
    free=is_free_host(site['host'])
    require(sub.get('enabled') is free and sub.get('previews_enabled') is False,"개발/미리보기 주소를 확인하세요.")
    binds=api.read(base+'/settings')['bindings']
    require(all(x['type'] in ('plain_text','assets','d1') for x in binds)
      and [(x['name'],x.get('id')) for x in binds if x['type']=='d1']==[('LEDGER_DB',state['db'])],
      "D1 연결 또는 과금 가능 바인딩 오류")
    hosts=[x.get('hostname') for x in api.many('/workers/domains') if x.get('service')==site['worker']]
    require(hosts==([] if free else [site['host']]),
            "전용 호스트 연결 확인 필요")


def source_data(args):
    if args.source:
        files=transfer.source(args.source)
        require(transfer.audit(files)['total']>0,"빈 이관 원본입니다.")
        return files
    return transfer.empty()


def remote(api,args,site):
    state,persist=load_state(site)
    if site['host']==FREE_HOST:
        site=dict(site,host=api.free_host(site['worker']))
        require(state.setdefault('host',site['host'])==site['host'],"계정의 workers.dev 이름이 바뀌었습니다.")
        locate=lambda:None
    else:
        locate=lambda:api.zone(site['host'])
    def saved_db():
        require(state.get('db') and state.get('account')==api.account,"대상 계정과 설치 이력 필요")
        check_free(api.many('/subscriptions'))
        require(any(r['name']==site['database'] and r['uuid']==state['db'] for r in api.many('/d1/database')),
                "대상 DB 불일치")
        return api.sql(state['db'])
    if args.export or args.verify:
        locate()
        q=saved_db()
        if args.export:
            stats=transfer.backup(q,args.export)
        else:
            stats=transfer.migrate(q,transfer.source(args.verify),True)
        print(transfer.summary(stats))
        return
    require(not state.get('published'),"기존 사이트입니다. 새 설치를 중단합니다.")
    files=source_data(args)
    stats=transfer.audit(files)
    require(state.get('snapshot',stats['fingerprint'])==stats['fingerprint'],
            "중단 전 백업과 다른 자료입니다. 원본 자료를 바꾸지 마세요.")
    issuer,storage=plan(api,site,state)
    require(storage+stats['bytes']*1.13<4_900_000_000,'계정 무료 공간 부족')
    print('Free 사전 확인 통과',site['host'],site['worker'],site['database'],'대상',transfer.summary(stats))
    if not args.apply:
        return
    state.update(account=api.account,snapshot=stats['fingerprint'])
    persist()
    audience=access(api,site,state,persist)
    if not state.get('db'):
        state['db']=api.create('/d1/database',{'name':site['database']})['uuid']
        persist()
    query=saved_db()
    created=api.read('/d1/database/'+state['db'])
    require(created['name']==site['database'] and created['file_size']<490_000_000,'D1 크기 또는 소유권 오류')
    for stmt in (ROOT/'free-schema.sql').read_text(encoding='utf8').split(';'):
        if stmt.strip():query(stmt)
    report=transfer.migrate(query,files)
    require(report==stats,"대조 결과 불일치")
    print("D1 대조 완료",transfer.summary(report))
    require(not args.source or transfer.audit(transfer.source(args.source))==stats,"백업이 변경되었습니다.")
    opts=config(site,issuer,audience,state['db'])
    require(opts["name"]==site["worker"] and opts['workers_dev'] is is_free_host(site['host']) and not opts['preview_urls']
          and not any(k in opts for k in ['r2_buckets','ai','images','services','triggers','queues','durable_objects']),
          "무료 전용 구성 위반")
    body=json.dumps(opts,indent=2,ensure_ascii=False)+'\n'
    (ROOT/'wrangler.json').write_text(body,encoding='utf8')
    env=check.environment()
    # Never deploy a developer's .env, extra routes, provisioned storage or paid services.
    require(not list(ROOT.glob('.env*')) and not list(ROOT.glob('.dev.vars*')),'설치 경로의 별도 환경 파일을 정리하세요.')
    env.update(WRANGLER_SEND_METRICS='false')
    env.update(CLOUDFLARE_ACCOUNT_ID=api.account,CLOUDFLARE_API_TOKEN=api.token)
    argv=[check.tool('node'),str(check.CLI),'deploy','--config','wrangler.json']
    subprocess.run(argv+['--dry-run','--outdir','dist/checked'],check=True,cwd=ROOT,env=env,stdout=subprocess.DEVNULL)
    issuer2,_=plan(api,site,state)
    require(issuer2==issuer and audience==access(api,site,state,persist),"Access 구성이 변경되었습니다.")
    require((ROOT/'wrangler.json').read_text(encoding='utf8')==body,'최종 구성 변경 감지')
    subprocess.run(argv,check=True,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL)
    state['published']=True
    persist()
    verify_binding(api,site,state)
    verify_anonymous(site,issuer,audience)
    print('설치 주소 https://'+site['host']+' · 허용 이메일',len(site['emails']),'개 · 실제 본인 로그인 검수 필요')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--test-one',action='store_true',help='오프라인 모의 영수증 1건')
    modes.add_argument('--apply',action='store_true',help='신규 배포')
    modes.add_argument('--export',type=Path,help='이 설치에서 새 로컬 폴더로 읽기 전용 백업')
    modes.add_argument('--verify',type=Path,help='백업과 운영 D1 읽기 전용 대조')
    p.add_argument('--source',type=Path,help='이미 승인된 기존 대장의 백업')
    args=p.parse_args()
    require(not args.source or not any([args.export,args.verify,args.test_one]),'시험/대조/백업에 --source를 함께 사용할 수 없습니다.')
    if args.test_one:
        transfer.trial()
        return
    site=info()
    if args.apply:check.build()
    remote(API(),args,site)


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,KeyError,TypeError,sqlite3.Error,subprocess.CalledProcessError) as exc:
        print("중단:",str(exc) if isinstance(exc,ValueError) and not isinstance(exc,json.JSONDecodeError)
              else type(exc).__name__,"· 기존 서비스와 원본을 유지하세요.")
        raise SystemExit(1)
