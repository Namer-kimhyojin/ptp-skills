"""Local-only account boundaries and import interruption checks."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from cloud import API,HttpError,check_access,check_free,policy_for,plan,access
from prepare import settings,config
from onboard import Pending,prerequisites,suggestions
from transfer import Local,MAIN,migrate,synthetic,audit,backup,source,empty


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.site=settings("예산지원팀","https://rct.example.org/","A@example.org b@EXAMPLE.org, a@example.org")

    def test_team(self):
        self.assertEqual(self.site['emails'],['a@example.org','b@example.org'])
        other=settings('다른 팀','other.example.org','a@example.org')
        self.assertNotEqual(self.site['database'],other['database'])
        self.assertNotEqual(self.site['worker'],other['worker'])
        self.assertEqual(settings("다른 팀","rct.example.org","c@example.org")['worker'],self.site['worker'])
        for v in ['*','@company.org','*@example.org','a@example.org,b@','b@example.org *']:
            with self.assertRaises(ValueError):
                settings('팀','a.example.org',v)
        for h in ['a.workers.dev','a.pages.dev','a.test.org/path','*.*.org','a.test.org:443','foo?bar.test.org']:
            with self.assertRaises(ValueError):settings('팀',h,'a@example.org')
        cfg=config(self.site,'https://example.cloudflareaccess.com','a'*64,'x')
        self.assertEqual(set(cfg)-{'name','main','compatibility_date','workers_dev','preview_urls','no_bundle','routes','assets',
                                   'd1_databases','vars','observability'},set())
        self.assertEqual(cfg['vars']['ALLOWED_EMAILS'],'a@example.org,b@example.org')
        self.assertFalse(cfg['workers_dev'] or cfg['preview_urls'])
        self.assertTrue(cfg['assets']['run_worker_first'])
        self.assertEqual(len(cfg['d1_databases']),1)

    def test_guard(self):
        def sub(k,price=0,state='Provisioned'):
            return {'state':state,'price':price,'rate_plan':{'id':k}}
        ok=[sub("workers_free"),sub("teams_free_base")]
        check_free(ok)
        for bad in [None,[],ok[:1],ok+[sub("workers_paid")],ok+[sub("workers_bundled",5)],ok+[sub('teams_free',1)],
                    ok+[sub("teams_paid","0","Trial")],ok+[sub('Workers for Platforms')]]:
            with self.assertRaises(ValueError):check_free(bad)
        policy=policy_for(self.site)
        app=dict(domain=self.site['host'],type='self_hosted',aud='a'*64,policies=[policy])
        check_access(self.site,app,[policy])
        for rules in [[],[policy,policy],[dict(policy,decision='bypass')],[dict(policy,include=[{'everyone':{}}])],
                      [dict(policy,include=policy['include'][:1])]]:
            with self.assertRaises(ValueError):check_access(self.site,app,rules)
        with self.assertRaises(ValueError):check_access(self.site,{**app,"domain":"other.example.org"},[policy])

    def test_provisioning_contract(self):
        from unittest.mock import Mock
        import inspect
        api=Mock()
        api.zone.return_value={'id':'a'*32,'plan':{'name':'Free Website'}}
        api.account='b'*32
        free=[{'state':'Provisioned','rate_plan':{'id':k},'price':0} for k in ['workers_free','teams_free_base']]
        rows={'/subscriptions':free,'/access/identity_providers':[{'type':'onetimepin','id':'otp'},{'type':'passkeys','id':'device'}]}
        api.many.side_effect=lambda path,**kwargs:rows.get(path,[])
        api.read.return_value={'auth_domain':'teamtest.cloudflareaccess.com'}
        state={}
        self.assertEqual(plan(api,self.site,state),('https://teamtest.cloudflareaccess.com',0))
        api.create.assert_not_called()
        for url,data in [('/workers/domains',[{'hostname':self.site['host']}]),
                         ('/workers/scripts',[{'id':self.site['worker']}]),
                         ('/access/apps',[{'domain':'*.example.org','id':'other'}]),
                         ('/d1/database',[{'name':self.site['database']}]),
                         ('/subscriptions',[])]:
            rows[url]=data
            with self.assertRaises(ValueError):plan(api,self.site,state)
            rows[url]=free if url=='/subscriptions' else []
        api.create.assert_not_called()
        api.create.return_value={'id':'example'}
        def app(path):
            self.assertEqual(path,'/access/apps/example')
            return {**api.create.call_args[0][1],'id':'example','aud':'a'*64}
        api.read.side_effect=app
        rows['/access/apps/example/policies']=[policy_for(self.site)]
        self.assertEqual(access(api,self.site,state,lambda:None),'a'*64)
        self.assertEqual(access(api,self.site,state,lambda:None),'a'*64)
        api.create.assert_called_once()
        self.assertEqual(api.create.call_args[0][0],'/access/apps')
        self.assertEqual(state['app'],'example')
        self.assertEqual(api.create.call_args[0][1]['allowed_idps'],['device'])
        api.read.side_effect=lambda path:{**app(path),'allowed_idps':['device','otp']}
        with self.assertRaises(ValueError):access(api,self.site,state,lambda:None)
        api.create.assert_called_once()
        api.read.side_effect=None
        for missing in ([],[{'type':'onetimepin','id':'otp'}],[{'type':'passkeys','id':'changed'}],
                        [{'type':'passkeys','id':'device'},{'type':'passkeys','id':'other'}]):
            rows['/access/identity_providers']=missing
            with self.assertRaises(ValueError):plan(api,self.site,state)

    def test_free_address(self):
        from types import SimpleNamespace
        site=settings('테스트팀','workers.dev','a@example.org')
        self.assertEqual((site['worker'],site['database']),('rct','rct-d1'))
        self.assertEqual(settings(site['team'],site['host'],'a@example.org',site['worker']),site)
        for bad in ['-a','a_b','A b','a'*21,'a.b']:
            with self.assertRaises(ValueError):settings('팀','workers.dev','a@example.org',bad)
        with self.assertRaises(ValueError):settings('팀','rct.example.org','a@example.org','rct')
        args=lambda **kw:SimpleNamespace(**{**dict(account=None,subdomain=None,confirm_free=False,allow_shared_passkeys=False,apply=False),**kw})
        denied=HttpError(403,'/subscriptions')
        class Fake(API):
            def __init__(self):
                self.calls=[]
                self.rows={'/accounts':[{'id':'b'*32,'name':'우리 팀'}],'/subscriptions':denied,'/workers/scripts':[],'/d1/database':[]}
                self.name=None
            def many(self,path,root=False):
                if isinstance(self.rows[path],Exception):raise self.rows[path]
                return self.rows[path]
            def read(self,path):
                if path!='/workers/subdomain':raise AssertionError(path)
                if isinstance(self.name,Exception):raise self.name
                if not self.name:raise HttpError(404,path)
                return {'subdomain':self.name}
            def create(self,path,body,method=None):
                self.calls.append((method,path,body))
                return body
        api=Fake()
        with self.assertRaises(Pending) as got:prerequisites(api,site,args(apply=True),{})
        self.assertEqual([q['option'] for q in got.exception.questions],['--confirm-free','--subdomain'])
        self.assertEqual(got.exception.questions[1]['choices'][0]['label'],'https://rct.example.workers.dev')
        live,planned=prerequisites(api,site,args(subdomain='PTP.workers.dev',confirm_free=True),{})
        self.assertEqual((live['host'],len(planned),api.calls),('rct.ptp.workers.dev',1,[]))
        state={}
        prerequisites(api,site,args(subdomain='ptp',confirm_free=True,apply=True),state)
        self.assertEqual(api.calls,[('PUT','/workers/subdomain',{'subdomain':'ptp'})])
        self.assertEqual((state['worker'],state['free_plan']),('rct','b'*32))
        api.name='ptp'
        api.rows['/workers/scripts']=[{'id':'rct'},{'id':'rct2'}]
        live,_=prerequisites(api,site,args(),{'free_plan':'b'*32})
        self.assertEqual((live['host'],live['database']),('rct3.ptp.workers.dev','rct3-d1'))
        # The free address never touches Zero Trust, DNS or billing changes.
        self.assertEqual(plan(api,live,{}),(None,0))
        cfg=config(live,None,None,'x')
        self.assertTrue(cfg['workers_dev'])
        self.assertFalse(cfg['preview_urls'] or 'routes' in cfg)
        self.assertEqual(cfg['vars'],{'LEDGER_HOST':live['host'],'ALLOWED_EMAILS':'a@example.org','LOGIN':'passkey'})
        api.rows['/subscriptions']=[{'state':'Paid','price':5,'rate_plan':{'id':'workers_paid'}}]
        with self.assertRaises(ValueError):prerequisites(api,site,args(confirm_free=True),{})
        api.rows['/subscriptions']=[{'state':'Provisioned','price':0,'rate_plan':{'id':'workers_free'}}]
        prerequisites(api,site,args(),{})
        api.name=HttpError(403,'/workers/subdomain')
        with self.assertRaises(HttpError):prerequisites(api,site,args(),{})
        api.rows['/accounts'].append({'id':'c'*32,'name':'다른 계정'})
        with self.assertRaises(Pending) as got:prerequisites(api,site,args(),{})
        self.assertEqual(len(got.exception.questions[0]['choices']),2)
        self.assertEqual(suggestions(settings('Test 팀','workers.dev','a@'+'gmail.com'))[0],'test')
        self.assertTrue(suggestions(settings('기획팀','workers.dev','a@'+'naver.com'))[0].startswith('team'))

    def test_invite(self):
        import deploy
        from unittest.mock import patch
        site=dict(settings('팀','workers.dev','a@example.org'),host='rct.ptp.workers.dev')
        calls=[]
        with tempfile.TemporaryDirectory() as td, patch.object(deploy,'ROOT',Path(td)):
            deploy.invite(lambda sql,params=():calls.append(params),site,['a@example.org'])
            text=(Path(td)/'invites.txt').read_text(encoding='utf8')
            with self.assertRaises(ValueError):deploy.invite(None,site,['b@example.org'])
        link=text.split('/auth/#')[1].strip()
        self.assertNotIn(link,str(calls))
        import hashlib
        self.assertEqual(calls[1][0],hashlib.sha256(link.encode()).hexdigest())

    def test_update_members(self):
        import deploy
        import json
        from types import SimpleNamespace
        from unittest.mock import patch
        base=settings('팀','workers.dev','a@example.org,b@example.org')
        site=dict(base,host='rct.ptp.workers.dev')
        state={'install':deploy.stamp(base),'db':'x'}
        order,sent=[],[]
        with tempfile.TemporaryDirectory() as td, patch.object(deploy,'ROOT',Path(td)), patch.object(deploy,'STATE',Path(td)/'.install-state.json'), \
             patch.object(deploy,'verify_binding'), patch.object(deploy,'verify_anonymous'), \
             patch.object(deploy,'publish',lambda api,site,*a:order.append(site['emails'])), \
             patch.object(deploy,'invite',lambda q,site,emails:sent.extend(emails)):
            (Path(td)/'install.json').write_text(json.dumps(base),encoding='utf8')
            gone=[]
            query=lambda sql,params=():gone.append(params[0])
            deploy.update(None,SimpleNamespace(members='b@example.org c@example.org'),site,state,query)
            saved=json.loads((Path(td)/'install.json').read_text(encoding='utf8'))
            self.assertEqual((order,sent,set(gone)),([['b@example.org','c@example.org']],['c@example.org'],{'a@example.org'}))
            self.assertEqual(deploy.stamp(settings('팀','workers.dev',','.join(saved['emails']),saved['worker'])),state['install'])
            deploy.load_state(saved)
            with self.assertRaises(ValueError):deploy.update(None,SimpleNamespace(members='x'),site,state,query)
            with self.assertRaises(ValueError):deploy.update(None,SimpleNamespace(members=None),dict(site,host='rct.example.org'),state,query)

    def test_own_domain(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        api=Mock()
        args=SimpleNamespace(apply=True,allow_shared_passkeys=False)
        api.read.side_effect=HttpError(404,'/access/organizations')
        with self.assertRaises(Pending) as got:prerequisites(api,self.site,args,{})
        self.assertEqual(len(got.exception.manual),1)
        api.read.side_effect=None
        api.read.return_value={'auth_domain':'teamtest.cloudflareaccess.com'}
        rows={'/subscriptions':[{'state':'Provisioned','rate_plan':{'id':k},'price':0} for k in ['workers_free','teams_free_base']],
              '/access/apps':[{'name':'기존 앱','type':'self_hosted','allowed_idps':[]}]}
        api.many.side_effect=lambda path,**kw:rows.get(path,[])
        with self.assertRaises(Pending):prerequisites(api,self.site,args,{})
        api.create.assert_not_called()
        args.allow_shared_passkeys=True
        prerequisites(api,self.site,args,{})
        self.assertFalse(api.create.call_args[0][1]['config']['login_page_auto_prompt'])

    def test_transfer(self):
        files=synthetic()
        image=next(k for k in files if k!=MAIN)
        for broken in [{MAIN:files[MAIN]},{**files,image:b'bad'},{**files,MAIN:b'{"records":[],"records":[]}'}]:
            with self.assertRaises(ValueError):audit(broken)
        with tempfile.TemporaryDirectory() as td:
            target=Local(Path(td)/'test.sqlite')
            try:
                def interrupted(sql,params=()):
                    if 'INSERT INTO pieces' in sql and target("SELECT name FROM objects WHERE name='pending'"):
                        raise sqlite3.OperationalError("SQLITE_FULL")
                    return target(sql,params)
                with self.assertRaises(sqlite3.OperationalError):migrate(interrupted,files)
                self.assertFalse(target("SELECT name FROM objects WHERE name=?",[MAIN]))
                result=migrate(target,files)
                self.assertEqual(result,audit(files))
                with self.assertRaises(ValueError):migrate(target,empty())
                copy=Path(td)/'copy'
                self.assertEqual(backup(target,copy),result)
                self.assertEqual(source(copy),files)
                self.assertEqual(migrate(target,files,True),result)
                target("UPDATE pieces SET data=X'ff' WHERE etag IN (SELECT etag FROM objects WHERE name=?)",[image])
                with self.assertRaises(ValueError):migrate(target,files,True)
                print('영수증 1건 · 저장 한도 중단 및 재개, 대장·파일 재조회 일치, 누락·변조·덮어쓰기 차단')
            finally:
                target.conn.close()


if __name__=='__main__':
    unittest.main()
