"""Small Cloudflare client. GETs are never treated as successful on missing scopes."""
import json
import os
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from check import ROOT, CLI, tool
from prepare import is_free_host
from transfer import require


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


def token():
    key=os.getenv("CLOUDFLARE_API_TOKEN","").strip()
    if not key and CLI.exists():
        result=subprocess.run([tool("node"),str(CLI),"auth","token","--json"],cwd=ROOT,
            text=True,capture_output=True,env={**os.environ,'WRANGLER_SEND_METRICS':'false'})
        if result.returncode==0:
            data=json.loads(result.stdout)
            key=data.get("token") or data.get("oauth_token") or data.get("api_token")
    require(key and key.isascii() and not re.search(r"\s",key),"Cloudflare 로컬 인증이 필요합니다.")
    return key


class API:
    def __init__(self):
        self.token=token()
        self.http=urllib.request.build_opener(NoRedirect)
        self.base=''

    def request(self,path,body=None):
        url='https://api.cloudflare.com/client/v4'+path
        request=urllib.request.Request(url,data=json.dumps(body).encode() if body is not None else None,
                  headers={"Authorization":"Bearer "+self.token,"Content-Type":"application/json"})
        try:
            with self.http.open(request,timeout=55) as response:
                data=json.load(response)
        except urllib.error.HTTPError as ex:
            raise ValueError('Cloudflare HTTP '+str(ex.code)+' · '+path.split('?')[0].split('/')[-1]+
                             ' · 권한, 한도, 기존 리소스를 확인하세요.') from None
        except OSError:
            raise ValueError("연결 중단. 원격 상태를 조회한 뒤 재개하세요.") from None
        require(data.get('success') is True and data.get('result') is not None,"Cloudflare 응답 확인 실패")
        return data

    def many(self,path,root=False):
        rows=[]
        for page in range(1,101):
            res=self.request(('' if root else self.base)+path+('&' if '?' in path else '?')+'page='+str(page)+'&per_page=50')
            page_rows=res['result']
            require(isinstance(page_rows,list),'목록 조회 실패')
            rows.extend(page_rows)
            meta=res.get('result_info') or {}
            require(not (meta.get('cursors') or {}).get('after'),'커서 페이지가 더 있습니다. 설치를 중단합니다.')
            if 'total_pages' in meta:
                if page>=meta['total_pages']:return rows
            elif 'total_count' in meta:
                if len(rows)>=meta['total_count']:return rows
            elif len(page_rows)<int(meta.get('per_page') or 50):
                return rows
        raise ValueError("항목 전체를 확인할 수 없습니다.")

    def zone(self,host):
        zones=self.many('/zones?status=active',root=True)
        found=[z for z in zones if host.endswith('.'+z['name'])]
        require(bool(found),"활성 Cloudflare DNS 영역과 Zone Read 권한이 필요합니다.")
        z=max(found,key=lambda item:len(item['name']))
        require(len([e for e in found if e['name']==z['name']])==1,"영역이 중복되었습니다.")
        account=z['account']['id']
        require(re.fullmatch('[a-f0-9]{32}',account) and os.getenv('CLOUDFLARE_ACCOUNT_ID',account)==account,
                "선택한 계정과 호스트의 소유 계정이 다릅니다.")
        self.base='/accounts/'+account
        self.account=account
        return z

    def free_host(self,worker):
        wanted=os.getenv('CLOUDFLARE_ACCOUNT_ID')
        found=[a['id'] for a in self.many('/accounts',root=True) if wanted in (None,'',a['id'])]
        require(len(found)==1 and re.fullmatch('[a-f0-9]{32}',found[0]),
                "계정을 하나로 정할 수 없습니다. CLOUDFLARE_ACCOUNT_ID와 Account Settings Read 권한을 확인하세요.")
        self.account=found[0]
        self.base='/accounts/'+self.account
        name=self.read('/workers/subdomain').get('subdomain') or ''
        require(re.fullmatch('[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',name),
                "Cloudflare 대시보드의 Workers & Pages에서 계정의 workers.dev 이름을 먼저 정하세요.")
        return worker+'.'+name+'.workers.dev'

    def read(self,path):
        return self.request(self.base+path)['result']

    def create(self,path,body):
        return self.request(self.base+path,body)['result']

    def sql(self,database_id):
        require(re.fullmatch('[a-f0-9-]{36}',database_id),"잘못된 D1 ID")
        def execute(sql,params=()):
            rows=self.create('/d1/database/'+database_id+'/query',{'sql':sql,'params':params})
            require(len(rows)==1 and rows[0].get('success') is True,'D1 처리 중단. 한도와 DB 상태를 확인하세요.')
            return rows[0]['results']
        return execute


def check_free(subscriptions):
    require(isinstance(subscriptions,list),"요금제 확인 실패")
    confirmed=set()
    for sub in subscriptions:
        state=str(sub.get('state','')).lower()
        if state=='expired':continue
        plan=sub.get('rate_plan') or {}
        require(isinstance(plan,dict) and plan.get('id'),"식별할 수 없는 요금제입니다.")
        desc=re.sub('[^a-z0-9]','',' '.join(str(x or '') for x in
            [plan.get('id'),plan.get('public_name'),sub.get('name')]).lower())
        related={k for k,keys in {
            'workers':['workers','serverless','workerbundle'],
            'access':['teams','access','zerotrust','cloudflareone']
        }.items() if any(p in desc for p in keys)}
        if not related:continue
        require('free' in desc and state in ('provisioned','active','paid','free') and
                not any(word in desc for word in ['paid','trial','enterprise','premium','standard','paygo','payasyougo','bundled','unbound','business','proplan']) and
                float(sub.get('price') or 0)==0 and not any(float(i.get('price') or 0)>0 for i in sub.get('component_values') or []),
                "Workers 또는 Zero Trust가 유료·체험·유료 부가서비스 상태입니다. 설치를 중단합니다.")
        confirmed.update(related)
    require(confirmed=={'workers','access'},"Workers Free와 Zero Trust Free를 모두 확인할 수 없습니다. Billing Read 및 구독 상태를 확인하세요.")


def team_url(org):
    domain=org.get('auth_domain','').lower()
    require(re.fullmatch('[a-z0-9-]+[.]cloudflareaccess[.]com',domain),"Zero Trust 팀 등록을 완료하세요.")
    return 'https://'+domain


def policy_for(site):
    return dict(name=site['worker']+'-owners',decision='allow',
                include=[{'email':{'email':x}} for x in site['emails']],exclude=[],require=[])


def check_access(site,app,policies):
    host=site['host']
    require(app.get('type')=='self_hosted' and app.get('domain')==host and
            app.get('self_hosted_domains',[]) in (None,[],[host]) and
            all(d.get('type')=='public' and d.get('uri')==host for d in app.get('destinations') or []) and
            not app.get('options_preflight_bypass') and not app.get('service_auth_401_redirect'),
            "전체 호스트의 전용 Access 앱을 확인하세요.")
    require(re.fullmatch('[0-9a-f]{64}',app.get('aud','')),"Access AUD 확인 실패")
    require(len(policies)==1 and len(app.get('policies') or [])==1,'단독 허용 정책이 필요합니다.')
    p=policies[0]
    require(p.get('decision')=='allow' and not p.get('exclude') and not p.get('require') and
        all(set(rule)=={'email'} for rule in p['include']) and
        sorted(rule['email']['email'].lower() for rule in p['include'])==site['emails'],
        'Access 정책의 허용자와 사용자 입력이 다릅니다.')


def addresses(app):
    entries=[app.get('domain'),*(app.get('self_hosted_domains') or [])]
    entries.extend(d.get('uri') for d in app.get('destinations') or [] if d.get('type')=='public')
    return [str(v).lower().split('://')[-1].split('/')[0].split(':')[0] for v in entries if v]


def covers(host,pattern):
    return bool(re.fullmatch(re.escape(pattern).replace(r'\*','.*'),host,re.I))


def plan(api,site,state):
    free=is_free_host(site['host'])
    if not free:
        zone=api.zone(site['host'])
        require(zone.get('plan',{}).get('name','').lower().startswith('free'),"무료 DNS 영역만 지원합니다.")
    require(state.get('account',api.account)==api.account,"계정 불일치")
    check_free(api.many('/subscriptions'))
    host=site['host']
    org=api.read('/access/organizations')
    # Scope this app to an existing Passkeys provider; shared provider settings stay account-owned.
    providers=api.many('/access/identity_providers')
    keys=[item.get('id') for item in providers if item.get('type')=='passkeys']
    require(len(keys)==1 and isinstance(keys[0],str) and keys[0].strip(),
            'Zero Trust → Integrations → Identity providers에서 Passkeys를 먼저 설정하세요.')
    require(state.get('passkeys',keys[0])==keys[0],'패스키 제공자가 변경됐습니다.')
    state['passkeys']=keys[0]
    issuer=team_url(org)
    if not free:
        zid=zone['id']
        dns=api.many('/zones/'+zid+'/dns_records?name='+host,root=True)
        domains=api.many('/workers/domains')
        routes=api.many('/zones/'+zid+'/workers/routes',root=True)
        require(not dns and not any(d['hostname']==host for d in domains) and
                not any(covers(host,x['pattern'].split('://')[-1].split('/')[0]) for x in routes),
                "도메인·경로 충돌. 기존 연결을 덮어쓰지 않습니다.")
    require(all(s['id']!=site['worker'] for s in api.many('/workers/scripts')),"Worker 이름 중복. 기존 서비스는 갱신하지 않습니다.")
    apps=api.many('/access/apps')
    for a in apps:
        if a.get('id')!=state.get('app'):
            require(not any(covers(host,h) for h in addresses(a)),"중복 또는 광범위한 Access 앱이 있습니다.")
    databases=api.many('/d1/database')
    existing=[b for b in databases if b['name']==site['database']]
    if state.get('db'):
        require(len(existing)==1 and existing[0]['uuid']==state['db'],"대상 D1이 바뀌었습니다.")
    else:
        require(not existing and len(databases)<10,"중복된 D1 또는 무료 DB 개수 한도")
    total=0
    for db in databases:
        detail=api.read('/d1/database/'+db['uuid'])
        require(isinstance(detail.get('file_size'),int),'D1 사용량 조회 실패')
        total+=detail['file_size']
    require(total<4_900_000_000,'계정 D1 무료 보관 공간 부족')
    return issuer,total


def access(api,site,state,save):
    require(isinstance(state.get('passkeys'),str) and state['passkeys'].strip(),'패스키 공급자 확인 필요')
    if not state.get('app'):
        host=site['host']
        request=dict(name=site['worker'],type='self_hosted',domain=host,
                     destinations=[dict(type='public',uri=host)],session_duration='12h',
                     app_launcher_visible=False,allowed_idps=[state['passkeys']],policies=[policy_for(site)])
        made=api.create('/access/apps',request)
        state['app']=made['id']
        save()
    path='/access/apps/'+state['app']
    app=api.read(path)
    require(app.get('allowed_idps')==[state['passkeys']],"전용 앱의 패스키 로그인 설정을 확인하세요.")
    rules=api.many(path+'/policies')
    check_access(site,app,rules)
    return app['aud']
