"""Finish account prerequisites. Create what the API can; ask only what a person must decide."""
import json
import os
import re
import secrets
import subprocess
import sys
import urllib.parse
import webbrowser

import check
from cloud import HttpError,check_free
from prepare import FREE_HOST
from transfer import require

LABEL='[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?'
# Browser sign-in for the free address. Billing access is never requested.
SCOPES=['account:read','user:read','workers_scripts:write','d1:write']
TOKEN_KEYS=[('account_settings','read'),('billing','read'),('workers_scripts','edit'),('d1','edit'),
            ('access_acct','edit'),('access','edit'),('zone','read'),('dns','read'),('workers_routes','edit')]
ZERO_TRUST='https://one.dash.cloudflare.com/'
PLANS='https://dash.cloudflare.com/?to=/:account/workers/plans'
PUBLIC_MAIL={'gmail','naver','daum','hanmail','kakao','nate','outlook','hotmail','icloud','yahoo','proton','me','live'}


class Pending(Exception):
    """Answers (questions) or browser steps (manual) needed before the installer can go on."""
    def __init__(self,questions=(),manual=()):
        super().__init__('입력 필요')
        self.questions=list(questions)
        self.manual=list(manual)

    def report(self):
        return json.dumps({'questions':self.questions,'manual':self.manual},ensure_ascii=False,indent=2)


def token_url():
    query={'permissionGroupKeys':json.dumps([{'key':k,'type':t} for k,t in TOKEN_KEYS],separators=(',',':')),
           'accountId':'*','zoneId':'all','name':'receipt-ledger'}
    return 'https://dash.cloudflare.com/profile/api-tokens?'+urllib.parse.urlencode(query,quote_via=urllib.parse.quote)


def login_step(host):
    if host==FREE_HOST:
        return {'step':'Cloudflare 로그인 승인이 필요합니다. 이 명령을 실행하면 나오는 주소를 브라우저로 열어 승인합니다. 계정이 없으면 그 화면에서 무료로 가입합니다.',
                'command':'python deploy.py --login'}
    return {'step':'링크를 열어 권한이 채워진 화면에서 계정을 고르고 토큰을 만듭니다. 토큰은 대화에 적지 말고 '
                   '환경 변수 CLOUDFLARE_API_TOKEN 또는 실행 환경의 비밀값 보관함에 저장합니다.','url':token_url()}


def login():
    """The device flow prints an address, so it also works where no local browser can call back."""
    subprocess.run([check.tool('node'),str(check.CLI),'login','--device','--scopes',*SCOPES],
                   check=True,cwd=check.ROOT,env=check.environment())


def logout():
    """Forget the browser sign-in saved on this computer; the deployed site keeps working."""
    subprocess.run([check.tool('node'),str(check.CLI),'logout'],check=True,cwd=check.ROOT,env=check.environment())


def optional(api,path):
    """None only when Cloudflare says the resource is not set up; permission errors still stop."""
    try:
        return api.read(path)
    except HttpError as ex:
        if ex.status==404 or 'not_enabled' in ex.detail:
            return None
        raise


def choose_account(api,wanted):
    accounts=api.many('/accounts',root=True)
    require(accounts,"계정을 조회할 수 없습니다. 로그인한 계정의 권한을 확인하세요.")
    found=[a for a in accounts if wanted in (None,'',a['id'])]
    require(found,"지정한 계정에 권한이 없습니다.")
    if len(found)>1:
        raise Pending([{'option':'--account','ask':'어느 Cloudflare 계정에 설치할까요?',
                        'choices':[{'value':a['id'],'label':a.get('name','')} for a in found]}])
    api.use(found[0]['id'])


def suggestions(site):
    """Short account names: organization mail domain or Latin team name, then a two-digit fallback."""
    names=[]
    for email in site['emails']:
        label=email.split('@')[1].split('.')[0]
        if label not in PUBLIC_MAIL:names.append(label)
    names.append(re.sub('[^a-z0-9]','',site['team'].lower()))
    base=next((n for n in names if re.fullmatch('[a-z][a-z0-9]{1,9}',n)),'team')
    return [base,base+str(secrets.randbelow(90)+10)] if base!='team' else ['team'+str(secrets.randbelow(900)+100)]


def confirm_free(api,args,state):
    """The free address asks no billing permission, so a person confirms the plan when it cannot be read."""
    if state.get('free_plan')==api.account:
        return None
    try:
        rows=api.many('/subscriptions')
    except HttpError as ex:
        if ex.status not in (401,403):raise
        if not args.confirm_free:
            return {'option':'--confirm-free','ask':'이 Cloudflare 계정의 Workers 요금제가 Free가 맞나요? 새로 만든 계정은 Free입니다. 유료면 설치하지 않습니다.','url':PLANS}
    else:
        check_free(rows,need=('workers',))
    state['free_plan']=api.account
    return None


def free_prerequisites(api,site,args,state):
    questions,planned=[],[]
    choose_account(api,args.account or os.getenv('CLOUDFLARE_ACCOUNT_ID') or state.get('account'))
    ask=confirm_free(api,args,state)
    if ask:questions.append(ask)
    name=(optional(api,'/workers/subdomain') or {}).get('subdomain')
    wanted=(args.subdomain or '').strip().lower().removesuffix('.workers.dev')
    if not state.get('worker'):
        used={s['id'] for s in api.many('/workers/scripts')}
        worker=next(n for n in [site['worker'],*(site['worker']+str(i) for i in range(2,1000))] if n not in used)
    else:
        worker=state['worker']
    if not name:
        if re.fullmatch(LABEL,wanted):
            planned.append('계정 주소 이름 등록: '+wanted+'.workers.dev')
        else:
            ideas=suggestions(site)
            questions.append({'option':'--subdomain','ask':'계정 주소 이름을 정해 주세요. 짧을수록 좋고, 이 계정의 다른 무료 사이트도 같은 이름을 씁니다.',
                              'recommended':ideas[0],'choices':[{'value':n,'label':'https://'+worker+'.'+n+'.workers.dev'} for n in ideas]})
    if questions:
        raise Pending(questions)
    if args.apply:
        if not name:
            try:
                name=api.create('/workers/subdomain',{'subdomain':wanted},method='PUT')['subdomain']
            except HttpError as ex:
                if ex.status not in (400,409):raise
                raise Pending([{'option':'--subdomain','ask':wanted+' 이름을 등록하지 못했습니다. 이미 쓰는 이름일 수 있으니 다른 짧은 이름을 정해 주세요.',
                                'choices':[{'value':wanted+str(n),'label':'https://'+worker+'.'+wanted+str(n)+'.workers.dev'} for n in (secrets.randbelow(90)+10,)]}]) from None
        require(re.fullmatch(LABEL,name),'계정 주소 이름 확인 실패')
        state['worker']=worker
    return dict(site,host=worker+'.'+(name or wanted)+'.workers.dev',worker=worker,database=worker+'-d1'),planned


def access_prerequisites(api,site,args):
    questions,planned=[],[]
    api.zone(site['host'])
    org=optional(api,'/access/organizations')
    if not (org or {}).get('auth_domain'):
        raise Pending(manual=[{'step':'자체 도메인 설치는 Zero Trust Free 등록이 필요합니다. 결제 수단 입력 단계가 있으며 청구 금액이 0원인지 직접 확인합니다. '
                                      '등록을 원하지 않으면 무료 기본 주소로 설치합니다.','url':ZERO_TRUST}])
    check_free(api.many('/subscriptions'))
    if not any(p.get('type')=='passkeys' for p in api.many('/access/identity_providers')):
        planned.append('패스키 로그인 추가')
        shared=[a.get('name','') for a in api.many('/access/apps') if a.get('type')=='self_hosted' and not a.get('allowed_idps')]
        if shared and not args.allow_shared_passkeys:
            questions.append({'option':'--allow-shared-passkeys','ask':'패스키를 추가하면 모든 로그인 방식을 받는 기존 앱에도 패스키 로그인이 보입니다. '
                              '허용자 정책은 그대로입니다. 추가할까요?','affected':shared})
    if questions:
        raise Pending(questions)
    if planned and args.apply:
        api.create('/access/identity_providers',{'name':'Passkeys','type':'passkeys','config':{'login_page_auto_prompt':False}})
    return site,planned


def prerequisites(api,site,args,state):
    """Returns (site with its final address, planned changes). Changes the account only with --apply."""
    return free_prerequisites(api,site,args,state) if site['host']==FREE_HOST else access_prerequisites(api,site,args)


def answer(pending,args):
    """Terminal use: ask in place. Otherwise the caller prints the report for the assistant to relay."""
    if not sys.stdin.isatty():
        return False
    for item in pending.manual:
        print(item['step'],item['url'],sep='\n')
        webbrowser.open(item['url'])
        input('마친 뒤 Enter를 누르세요. ')
    for item in pending.questions:
        name=item['option'].removeprefix('--').replace('-','_')
        if item.get('url'):
            print(item['url'])
            webbrowser.open(item['url'])
        for choice in item.get('choices',[]):
            print(choice['value'],choice['label'])
        value=input(item['ask']+(' (Enter: '+item['recommended']+')' if item.get('recommended') else '')+' ').strip() or item.get('recommended','')
        if name in ('allow_shared_passkeys','confirm_free'):
            require(value.lower() in ('y','yes','예','네'),'확인되지 않아 설치를 중단합니다.')
            value=True
        setattr(args,name,value)
    return True
