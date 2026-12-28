"""Read the v93 object layout and publish only after byte-for-byte verification."""
import hashlib
import json
import os
import subprocess
import shutil
import re
import sqlite3
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parent
MAIN='ledger/v1.json'
PHOTOS='ledger/images/'
# The D1 query API limits SQL text to 100 KB. Each binary byte needs two hex digits.
STEP=44000
KEY=re.compile(r'ledger/(?:v1\.json|images/[0-9a-f]{64}|reading/[0-9a-f-]{36})')
LIMIT=420_000_000


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def empty():
    return {MAIN:b'{"revision":0,"records":[],"directory":[],"directorySchema":2,"receiptTimeSchema":1}'}


def audit(files):
    require(MAIN in files,"대장 원본 ledger/v1.json 필요")
    require(len(files[MAIN])<=24*1024**2,"대장 파일 24 MiB 초과")
    require(sum(map(len,files.values()))<LIMIT,"보관 여유 공간 부족")
    def reject(v):
        raise ValueError("대장 JSON 숫자 오류")
    def unique(items):
        if len(dict(items))!=len(items):raise ValueError("대장에 중복 필드가 있습니다.")
        return dict(items)
    doc=json.loads(files[MAIN],parse_constant=reject,object_pairs_hook=unique)
    require(isinstance(doc,dict) and isinstance(doc.get('records'),list),"영수증 대장 전체 백업만 지원합니다.")
    rows=doc['records']
    require(type(doc.get('revision')) is int and doc['revision']>=0,"대장 버전(revision) 누락")
    require(len(rows)<=5000 and all(isinstance(x,dict) and
        isinstance(x.get('id'),str) and re.fullmatch('[0-9a-f-]{36}',x['id']) and
        type(x.get('amount')) is int and isinstance(x.get('history',[]),list) for x in rows),"거래 형식 또는 건수 오류")
    require(len(set(x['id'] for x in rows))==len(rows),"거래 ID 중복")
    for k,data in files.items():
        require(KEY.fullmatch(k) and len(data)>0,"저장 키 또는 파일 크기 오류")
        if k.startswith(PHOTOS):
            require(len(data)<=6_000_000 and sha(data)==k[len(PHOTOS):],"영수증 해시 또는 크기 오류")
    def photo(row):
        if row.get('imageHash'):
            require(PHOTOS+row['imageHash'] in files,'거래 또는 이력의 영수증 연결 누락')
    for row in rows+doc.get('retiredEntries',[]):
        photo(row)
        for event in row.get('history',[]):
            if event.get('before'):photo(event['before'])
    for job in (doc.get('intakeDuplicates') or {}).values():
        if job.get('digest'):require(PHOTOS+job['digest'] in files,"접수 대기 영수증 누락")
    for job in doc.get('gptQueue',[]):
        if job.get('status')=='pending' and job.get('hasReading'):
            require('ledger/reading/'+job['id'] in files,'판독 대기 원본 누락')
    live=[r for r in rows if not r.get('deleted') and r.get('kind')!='refund' and r['amount']>=0]
    month={}
    for r in live:
        group=(r.get('date') or '')[:7]+'|'+(r.get('category') or '')+'|'+(r.get('status') or '')
        tally=month.setdefault(group,[0,0])
        tally[0]+=1
        tally[1]+=r['amount']
    return dict(total=len(rows),active=len(live),trash=sum(bool(x.get('deleted')) for x in rows),
                amount=sum(x['amount'] for x in live),linked=sum(bool(x.get('imageHash')) for x in live),
                images=sum(k.startswith(PHOTOS) for k in files),history=sum(len(x.get('history',[])) for x in rows),
                objects=len(files),bytes=sum(map(len,files.values())),monthly=month,
                fingerprint=sha(json.dumps({k:sha(v) for k,v in files.items()},sort_keys=True).encode()))


def source(folder):
    folder=Path(folder).resolve(strict=True)
    base=folder/'ledger'
    require(base.is_dir() and not base.is_symlink() and base.resolve().is_relative_to(folder),"백업 폴더 바로 아래 ledger/가 필요합니다.")
    files={}
    size=0
    for p in base.rglob('*'):
        require(not p.is_symlink() and p.resolve().is_relative_to(base),"백업에 링크가 있습니다.")
        if p.is_dir():continue
        key=p.relative_to(folder).as_posix()
        size+=p.stat().st_size
        require(KEY.fullmatch(key) and size<LIMIT,"지원하지 않는 파일 또는 무료 크기 초과")
        files[key]=p.read_bytes()
    audit(files)
    return files


def synthetic():
    # Only one generated sample. Never inspect another team's deployment for tests.
    image=(ROOT/'assets/gpt-qa-receipt.png').read_bytes()
    key=sha(image)
    # Values below were transcribed from this exact receipt. Review both if the asset changes.
    require(key=='e4c4f6d09bca887d6559392e7be3a03f57998d0b58b9355f83a7f9a41f94d7b4','시험 영수증 이미지가 변경되었습니다. 사진과 대장 값을 다시 대조하세요.')
    row=dict(id='a940a372-37ab-41fa-bd4d-000000000001',date='2026-12-02',time='14:20:15',amount=9000,
             merchant='검증용 카페 (가상)',purpose='이관 점검',status='draft',version=1,imageHash=key,
             history=[{'at':'2026-12-02T05:20:15Z','action':'created'}])
    base=json.loads(empty()[MAIN])
    base.update(records=[row],revision=1)
    return {MAIN:json.dumps(base,ensure_ascii=False).encode(),PHOTOS+key:image}


class Local:
    def __init__(self, path):
        self.conn=sqlite3.connect(path)
        self.conn.row_factory=sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript((ROOT/'free-schema.sql').read_text(encoding="utf8"))

    def __call__(self, sql, params=()):
        with self.conn:
            return [dict(r) for r in self.conn.execute(sql,params)]


def fetch(query,item):
    rows=query('SELECT part,hex(data) h FROM pieces WHERE etag=? ORDER BY part',[item['etag']])
    require([r['part'] for r in rows]==list(range(item['parts'])),"분할 파일 누락")
    raw=b''.join(bytes.fromhex(r['h']) for r in rows)
    require(len(raw)==item['size'],"파일 크기 오류")
    return raw


def catalog(query):
    rows=query("SELECT name,etag,size,parts FROM objects WHERE name LIKE 'ledger/%' ORDER BY name")
    require(all(KEY.fullmatch(x['name']) for x in rows),"지원하지 않는 키")
    require(sum(r['size'] for r in rows)<LIMIT,"무료 보관 범위 초과")
    return rows


def backup(query,output):
    before=catalog(query)
    target=Path(output).resolve()
    require(not target.exists() and target.parent.is_dir(),"새 백업 폴더를 지정하세요.")
    with tempfile.TemporaryDirectory(dir=target.parent) as t:
        tmp=Path(t)/'data'
        for row in before:
            p=tmp/row['name']
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(fetch(query,row))
        info=audit(source(tmp))
        require(catalog(query)==before,"백업 도중 수정됨. 편집 중단 후 다시 시도하세요.")
        tmp.rename(target)
        return info


def migrate(query,files,verify_only=False):
    stats=audit(files)
    current={x['name']:x for x in query("SELECT name,etag,size,parts FROM objects ORDER BY name")}
    names=set(files)
    if MAIN in current or verify_only:
        require(names==set(current),"대상에 다른 자료가 있거나 이관이 미완료입니다.")
        for key,item in current.items():
            require(fetch(query,item)==files[key],"이미 사용 중인 다른 대장이거나 검증 불일치")
        return stats
    require(set(current)<=names|{'pending'},"전용 빈 DB 또는 동일한 백업의 미완료 이관만 허용합니다.")
    # The primary document is invisible to the application until the entire copy verifies.
    for key in sorted(names-{MAIN})+[MAIN]:
        raw=files[key]
        etag=sha(key.encode()+b'\x00'+raw)
        name=key if key!=MAIN else 'pending'
        count=(len(raw)+STEP-1)//STEP
        expect=dict(name=name,etag=etag,size=len(raw),parts=count)
        if name in current:
            require(current[name]==expect,"기존 데이터 충돌")
        else:
            query("INSERT INTO objects(name,etag,size,parts) VALUES(?,?,?,?)",[name,etag,len(raw),count])
        present={p['part']:bytes.fromhex(p['h']) for p in
                 query("SELECT part,hex(data) h FROM pieces WHERE etag=?",[etag])}
        for idx in range(count):
            buf=raw[idx*STEP:(idx+1)*STEP]
            if idx in present:
                require(present[idx]==buf,"기존 조각 충돌")
            else:
                query("INSERT INTO pieces(etag,part,data) VALUES(?,?,X'"+buf.hex()+"')",[etag,idx])
        require(fetch(query,expect)==raw,"DB 재조회 불일치")
    query("UPDATE objects SET name=? WHERE name='pending' AND etag=? AND (SELECT count(*) FROM objects)=?",
          [MAIN,sha(MAIN.encode()+bytes(1)+files[MAIN]),len(files)])
    require({r['name']:r['etag'] for r in catalog(query)}=={k:sha(k.encode()+bytes(1)+v) for k,v in files.items()},"게시 전 대조 실패")
    return stats


def summary(report):
    return {k:v for k,v in report.items() if k not in ('monthly','fingerprint')}


def verify_reports(monthly,annual):
    import zipfile
    import xml.etree.ElementTree as ET

    def rows(book,index):
        ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
        sheet=ET.fromstring(book.read(f'xl/worksheets/sheet{index}.xml'))
        return [[cell.findtext(ns+'v') or ''.join(cell.itertext()) for cell in row.findall(ns+'c')]
                for row in sheet.iter(ns+'row')]

    for path,is_month in [(monthly,True),(annual,False)]:
        with zipfile.ZipFile(path) as book:
            require(book.testzip() is None,'엑셀 압축 검사 실패')
            totals,detail=rows(book,1),rows(book,2)
        require(len(detail)==4,'엑셀에 시험 거래가 정확히 한 건이어야 합니다.')
        row=detail[-1]
        if is_month:
            require(row[:2]==['2026-12-02 14:20:15','검증용 카페 (가상)'] and row[4]=='9000','월간 거래 불일치')
            require(totals[-1][2:4]==['1','9000'],'월간 합계 오류')
        else:
            require(row[:4]==['12','2026-12-02','14:20:15','검증용 카페 (가상)'] and row[6]=='9000','연간 거래 불일치')
            require(totals[-1][8:10]==['9000','1']  ,'연간 합계 오류')
            months=[r for r in totals if r[0].isdigit()]
            require(len(months)==12 and all(r[8:10]==(['9000','1'] if r[0]=='12' else ['0','0']) for r in months),'엑셀 월별 배분 오류')
        require('첨부' in row,'엑셀에 영수증 첨부 표시 누락')


def trial():
    with tempfile.TemporaryDirectory() as td:
        db=Local(Path(td)/'trial.sqlite')
        try:
            sample=synthetic()
            info=migrate(db,sample)
            require(info['total']==info['images']==info['linked']==1,"테스트 건수 오류")
            require(backup(db,Path(td)/'copy')==info,"내보내기 대조 오류")
            require(source(Path(td)/'copy')==sample,"영수증 원본 불일치")
            require(migrate(db,sample,True)==info,"재조회 오류")
            db.conn.close()
            node=shutil.which('node')
            require(node and (ROOT/'dist/worker.mjs').exists(),"먼저 python check.py를 실행하세요.")
            subprocess.run([node,'tools/d1-test.mjs',str(Path(td)/'trial.sqlite')],cwd=ROOT,check=True,
                           env={k:v for k,v in os.environ.items() if not k.startswith(('CF_','CLOUDFLARE_'))})
            verify_reports(Path(td)/'trial.sqlite.monthly.xlsx',Path(td)/'trial.sqlite.annual.xlsx')
            print('모의 이관 및 월간·연간 엑셀 금액, 거래, 합계 확인',summary(info))
        finally:
            db.conn.close()
