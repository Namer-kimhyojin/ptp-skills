"""Account preflight -> Cloudflare Access -> D1 -> Worker. Never edits a subscription."""
import argparse
import getpass
import hashlib
import json
import os
import re
import secrets
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
import urllib.parse
from pathlib import Path

import check
import transfer
from prepare import FREE_HOST,settings,config,is_free_host
from cloud import API,NoRedirect,access,check_free,has_token,plan
from onboard import Pending,answer,login,login_step,logout,prerequisites
from transfer import require,ROOT

STATE=ROOT/'.install-state.json'


def info():
    saved=json.loads((ROOT/'install.json').read_text(encoding='utf8'))
    verified=settings(saved["team"],saved["host"],','.join(saved["emails"]),saved['worker'] if saved['host']==FREE_HOST else None)
    require(verified==saved,"대상 정보가 변경되었습니다. 새 폴더에서 준비하세요.")
    return verified


def stamp(site):
    return hashlib.sha256(json.dumps(site,sort_keys=True).encode()).hexdigest()


def save_state(state):
    temp=STATE.with_suffix('.tmp')
    temp.write_text(json.dumps(state,indent=2),encoding='utf8')
    temp.replace(STATE)


def load_state(site):
    state=json.loads(STATE.read_text(encoding='utf8')) if STATE.exists() else {}
    require(state.setdefault('install',stamp(site))==stamp(site),"설치 폴더의 소유 팀 또는 호스트가 다릅니다.")
    return state,lambda:save_state(state)


def fetch_anonymous(url):
    # Cloudflare rejects Python's default client name before the Worker sees the request.
    url=urllib.request.Request(url,headers={'User-Agent':'receipt-ledger-check/1.0'})
    http=urllib.request.build_opener(NoRedirect)
    try:
        with http.open(url,timeout=20) as resp:
            return resp.status,resp.headers
    except urllib.error.HTTPError as err:
        return err.code,err.headers


def verify_anonymous(site,issuer,aud):
    base='https://'+site['host']
    paths=['/','/api/ledger','/api/install-status','/api/ledger/image?id=denied','/ocr/worker.js','/ledger-ui.js']
    if is_free_host(site['host']):
        # A first workers.dev address can take a while to answer.
        for wait in (0,5,10,20,30,45,60):
            time.sleep(wait)
            try:
                if fetch_anonymous(base+'/auth/')[0]==200:break
            except OSError:
                pass
        else:
            raise ValueError("배포했지만 새 주소가 아직 응답하지 않습니다. 잠시 뒤 python deploy.py --check로 확인하세요.")
        code,h=fetch_anonymous(base+paths[0])
        require(code==302 and h.get('Location')==base+'/auth/' and all(fetch_anonymous(base+p)[0]==401 for p in paths[1:]),
                "비로그인 차단 확인 실패. 주소를 공유하지 마세요.")
        print("비로그인 6개 경로 차단 확인")
        return
    for path in paths:
        code,h=fetch_anonymous(base+path)
        dest=urllib.parse.urlsplit(h.get('Location',''))
        require(code in (301,302,303,307,308) and 'https://'+dest.netloc==issuer
                and dest.path.startswith('/cdn-cgi/access/login/')
                and urllib.parse.parse_qs(dest.query).get('kid')==[aud],"Access 로그인 이동 또는 앱 AUD 검증 실패. 운영 전환 중지.")
    print("비로그인 6개 경로에서 동일한 Access 앱으로 이동 확인")


def run_schema(query,name):
    for stmt in (ROOT/name).read_text(encoding='utf8').split(';'):
        if stmt.strip():query(stmt)


def invite(query,site,emails):
    """Each link adds one passkey for one person within 7 days. Only its hash reaches the database."""
    lines=[]
    for email in emails:
        require(email in site['emails'],"허용 목록에 없는 이메일입니다.")
        link=secrets.token_urlsafe(32)
        query('DELETE FROM auth_invites WHERE email=? AND used IS NULL',[email])
        query('INSERT INTO auth_invites(hash,email,expires) VALUES(?,?,?)',
              [hashlib.sha256(link.encode()).hexdigest(),email,int(time.time())+7*86400])
        lines.append(email+'  https://'+site['host']+'/auth/#'+link)
    target=ROOT/'invites.txt'
    target.touch(mode=0o600)
    target.write_text('본인에게만 전달하세요. 7일 안에 한 번만 쓸 수 있습니다.\n'+'\n'.join(lines)+'\n',encoding='utf8')
    print('초대 링크',len(lines),'개 저장:',target)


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


def installed(api,site,state):
    """Address and account recorded by the installation, for everything after the first deployment."""
    require(state.get('host') and state.get('account'),"설치 이력이 있는 폴더에서 실행하세요.")
    if site['host']==FREE_HOST:
        api.use(state['account'])
        return dict(site,host=state['host'],worker=state['worker'],database=state['worker']+'-d1')
    api.zone(site['host'])
    return site


def remote(api,args,site):
    state,persist=load_state(site)
    free=site['host']==FREE_HOST
    existing=args.export or args.verify or args.invite or args.check or args.update or args.members
    if existing:
        site=installed(api,site,state)
    else:
        require(not state.get('published'),"기존 사이트입니다. 새 설치를 중단합니다.")
        site,planned=prerequisites(api,site,args,state)
        for item in planned:print('완료' if args.apply else '자동 처리 예정',item)
        if not free and planned and not args.apply:
            print('나머지 사전 확인은 --apply에서 위 항목을 처리한 뒤 이어집니다.')
            return
        require(state.get('host',site['host'])==site['host'],"설치 주소가 바뀌었습니다.")
    def saved_db():
        require(state.get('db') and state.get('account')==api.account,"대상 계정과 설치 이력 필요")
        require(not free or state.get('free_plan')==api.account,"무료 요금제 확인 필요")
        if not free:check_free(api.many('/subscriptions'))
        require(any(r['name']==site['database'] and r['uuid']==state['db'] for r in api.many('/d1/database')),
                "대상 DB 불일치")
        return api.sql(state['db'])
    if args.update or args.members:
        update(api,args,site,state,saved_db())
        return
    if existing:
        if args.check:
            verify_binding(api,site,state)
            verify_anonymous(site,state.get('issuer'),state.get('audience'))
            return
        q=saved_db()
        if args.invite:
            require(free,"자체 도메인 설치는 첫 접속 때 직접 패스키를 등록합니다.")
            invite(q,site,[args.invite.strip().lower()])
            return
        if args.export:
            stats=transfer.backup(q,args.export)
        else:
            stats=transfer.migrate(q,transfer.source(args.verify),True)
        print(transfer.summary(stats))
        return
    files=source_data(args)
    stats=transfer.audit(files)
    require(state.get('snapshot',stats['fingerprint'])==stats['fingerprint'],
            "중단 전 백업과 다른 자료입니다. 원본 자료를 바꾸지 마세요.")
    issuer,storage=plan(api,site,state)
    require(storage+stats['bytes']*1.13<4_900_000_000,'계정 무료 공간 부족')
    print('사전 확인 통과 https://'+site['host'],site['database'],'대상',transfer.summary(stats))
    if not args.apply:
        return
    state.update(account=api.account,host=site['host'],snapshot=stats['fingerprint'])
    persist()
    audience=None if free else access(api,site,state,persist)
    state.update(issuer=issuer,audience=audience)
    if not state.get('db'):
        state['db']=api.create('/d1/database',{'name':site['database']})['uuid']
        persist()
    query=saved_db()
    created=api.read('/d1/database/'+state['db'])
    require(created['name']==site['database'] and created['file_size']<490_000_000,'D1 크기 또는 소유권 오류')
    run_schema(query,'free-schema.sql')
    if free:
        run_schema(query,'auth-schema.sql')
        query("INSERT INTO auth_config(name,value) VALUES('challenge',?) ON CONFLICT(name) DO NOTHING",[secrets.token_urlsafe(32)])
    report=transfer.migrate(query,files)
    require(report==stats,"대조 결과 불일치")
    print("D1 대조 완료",transfer.summary(report))
    require(not args.source or transfer.audit(transfer.source(args.source))==stats,"백업이 변경되었습니다.")
    def recheck():
        issuer2,_=plan(api,site,state)
        require(issuer2==issuer and (free or audience==access(api,site,state,persist)),"Access 구성이 변경되었습니다.")
    publish(api,site,state,issuer,audience,recheck)
    state['published']=True
    persist()
    if free:invite(query,site,site['emails'])
    verify_binding(api,site,state)
    verify_anonymous(site,issuer,audience)
    print('설치 주소 https://'+site['host']+' · 허용 이메일',len(site['emails']),'개 · 실제 본인 로그인 검수 필요')


def publish(api,site,state,issuer,audience,before=lambda:None):
    """Dry-run, then deploy exactly the configuration that was checked."""
    opts=config(site,issuer,audience,state['db'])
    require(opts["name"]==site["worker"] and opts['workers_dev'] is is_free_host(site['host']) and not opts['preview_urls']
          and not any(k in opts for k in ['r2_buckets','ai','images','services','triggers','queues','durable_objects']),
          "무료 전용 구성 위반")
    body=json.dumps(opts,indent=2,ensure_ascii=False)+'\n'
    (ROOT/'wrangler.json').write_text(body,encoding='utf8')
    env=check.environment()
    # Never deploy a developer's .env, extra routes, provisioned storage or paid services.
    require(not list(ROOT.glob('.env*')) and not list(ROOT.glob('.dev.vars*')),'설치 경로의 별도 환경 파일을 정리하세요.')
    env.update(CLOUDFLARE_ACCOUNT_ID=api.account,CLOUDFLARE_API_TOKEN=api.token)
    argv=[check.tool('node'),str(check.CLI),'deploy','--config','wrangler.json']
    subprocess.run(argv+['--dry-run','--outdir','dist/checked'],check=True,cwd=ROOT,env=env,stdout=subprocess.DEVNULL)
    before()
    require((ROOT/'wrangler.json').read_text(encoding='utf8')==body,'최종 구성 변경 감지')
    subprocess.run(argv,check=True,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL)


def update(api,args,site,state,query):
    """Redeploy the installed Worker with new program files or a new member list. Ledger data stays in place."""
    require(is_free_host(site['host']),"자체 도메인 설치의 허용자는 Cloudflare Access 정책과 함께 바꿔야 해 이 명령을 지원하지 않습니다.")
    verify_binding(api,site,state)
    old=site['emails']
    if args.members:
        site=dict(site,emails=settings(site['team'],FREE_HOST,args.members)['emails'])
    added=[e for e in site['emails'] if e not in old]
    removed=[e for e in old if e not in site['emails']]
    publish(api,site,state,None,None)
    # Removed people lose access with the new list; clearing their sign-ins keeps a later re-invite clean.
    for email in removed:
        query('DELETE FROM auth_sessions WHERE passkey IN (SELECT id FROM auth_passkeys WHERE email=?)',[email])
        query('DELETE FROM auth_passkeys WHERE email=?',[email])
        query('DELETE FROM auth_invites WHERE email=?',[email])
    if args.members:
        saved=json.loads((ROOT/'install.json').read_text(encoding='utf8'))
        saved['emails']=site['emails']
        (ROOT/'install.json').write_text(json.dumps(saved,ensure_ascii=False,indent=2),encoding='utf8')
        state['install']=stamp(saved)
        save_state(state)
    if added:invite(query,site,added)
    verify_binding(api,site,state)
    verify_anonymous(site,None,None)
    print('갱신 완료 https://'+site['host'],'· 추가',len(added),'명 · 제외',len(removed),'명 · 전체',len(site['emails']),'명')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--test-one',action='store_true',help='오프라인 모의 영수증 1건')
    modes.add_argument('--apply',action='store_true',help='신규 배포')
    modes.add_argument('--export',type=Path,help='이 설치에서 새 로컬 폴더로 읽기 전용 백업')
    modes.add_argument('--verify',type=Path,help='백업과 운영 D1 읽기 전용 대조')
    modes.add_argument('--login',action='store_true',help='브라우저에서 Cloudflare 로그인 승인')
    modes.add_argument('--check',action='store_true',help='배포된 사이트의 연결과 비로그인 차단 재확인')
    modes.add_argument('--update',action='store_true',help='설치된 대장을 이 폴더의 프로그램으로 갱신')
    modes.add_argument('--members',metavar='이메일목록',help='허용할 사람 전체 목록으로 바꾸고 새 사람의 초대 링크 만들기')
    modes.add_argument('--logout',action='store_true',help='이 컴퓨터에 저장된 Cloudflare 로그인 지우기')
    modes.add_argument('--invite',metavar='이메일',help='패스키를 새로 등록할 초대 링크 다시 만들기')
    p.add_argument('--account',help='여러 계정 중 설치할 계정 ID')
    p.add_argument('--subdomain',help='아직 없을 때 등록할 계정의 workers.dev 이름')
    p.add_argument('--confirm-free',action='store_true',help='사용자가 Workers Free 요금제임을 확인함')
    p.add_argument('--allow-shared-passkeys',action='store_true',help='기존 공용 로그인 앱에도 패스키가 보이는 것을 허용')
    p.add_argument('--source',type=Path,help='이미 승인된 기존 대장의 백업')
    args=p.parse_args()
    require(not args.source or not any([args.export,args.verify,args.test_one,args.login,args.logout,args.check,args.invite,args.update,args.members]),'시험/대조/백업에 --source를 함께 사용할 수 없습니다.')
    if args.test_one:
        transfer.trial()
        return
    site=info()
    check.ensure_node()
    # Signing in and reading an existing sign-in both need the bundled CLI.
    if not check.CLI.exists():check.install_tools()
    if args.logout:
        logout()
        return
    if args.login:
        require(site['host']==FREE_HOST,"자체 도메인 설치는 안내된 권한의 토큰을 사용합니다.")
        login()
        return
    if not has_token():
        sign_in(site)
    if args.apply or args.update or args.members:check.build()
    api=API()
    while True:
        try:
            return remote(api,args,site)
        except Pending as pending:
            if not answer(pending,args):raise


def sign_in(site):
    step=login_step(site['host'])
    if not sys.stdin.isatty():
        raise Pending(manual=[step])
    if site['host']==FREE_HOST:
        login()
        return
    print('아래 링크에서 토큰을 만든 뒤 붙여 넣으세요. 화면과 파일에 남기지 않습니다.',step['url'],sep='\n')
    os.environ['CLOUDFLARE_API_TOKEN']=getpass.getpass('토큰: ').strip()


if __name__=='__main__':
    try:
        main()
    except Pending as pending:
        print(pending.report())
        raise SystemExit(2)
    except (ValueError,OSError,KeyError,TypeError,sqlite3.Error,subprocess.CalledProcessError) as exc:
        print("중단:",str(exc) if isinstance(exc,ValueError) and not isinstance(exc,json.JSONDecodeError)
              else type(exc).__name__,"· 기존 서비스와 원본을 유지하세요.")
        raise SystemExit(1)
