"""Generate an isolated project. Never use the operating ledger as an installer."""
import argparse
import hashlib
import io
import json
import re
import shutil
import tempfile
import unicodedata
from pathlib import Path
from zipfile import ZipFile

ASSETS = Path(__file__).resolve().parents[1] / "assets"
# Marker for the account's free workers.dev address; the real host is resolved at deploy time.
FREE_HOST = "workers.dev"
SHORT_NAME = "rct"


def team_name(team):
    team = unicodedata.normalize("NFC", team.strip())
    if not re.fullmatch(r"[가-힣A-Za-z0-9][가-힣A-Za-z0-9 ._()·-]{0,31}", team) or "__" in team:
        raise ValueError("팀명은 한글·영문·숫자로 시작하는 32자 이내로 입력하세요.")
    return team


def settings(team, host, emails, name=None):
    team=team_name(team)
    host = host.strip().lower().removesuffix("/")
    host = host.removeprefix("https://")
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    if host!=FREE_HOST and (len(host)>253 or not re.fullmatch(r"(?:"+label+r"\.){2,}[a-z]{2,63}",host)
            or host.endswith((".workers.dev",".pages.dev",".cloudflareaccess.com"))):
        raise ValueError("경로가 없는 전용 하위 도메인을 쓰거나, 도메인이 없으면 workers.dev를 입력하세요.")
    addresses = sorted(set(x.lower() for x in re.split(r"[,;\s]+", emails.strip()) if x))
    if not 1 <= len(addresses) <= 50:
        raise ValueError("한 팀의 허용 주소를 1~50개 입력하세요. Free 좌석은 계정 전체에서 공유합니다.")
    for email in addresses:
        local, _, domain = email.partition('@')
        if (not re.fullmatch(r"[a-z0-9_+-][a-z0-9_.+-]{0,63}",local) or '..' in local
                or local.endswith('.') or len(email)>254 or not re.fullmatch(r"(?:"+label+r"\.)+[a-z]{2,63}",domain)):
            raise ValueError("허용 목록에는 개인 이메일 주소만 입력하세요.")
    if host==FREE_HOST:
        # The Worker name is the first part of the address, so keep it short and readable.
        name=(name or SHORT_NAME).strip().lower()
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,18}[a-z0-9])?",name):
            raise ValueError("주소 이름은 영문 소문자·숫자·하이픈 20자 이내로 정하세요.")
        return dict(team=team,host=host,emails=addresses,worker=name,database=name+'-d1')
    if name:
        raise ValueError("주소 이름은 무료 기본 주소에서만 정합니다.")
    key = hashlib.sha256(host.encode()).hexdigest()[:12]
    return dict(team=team,host=host,emails=addresses,worker='ledger-'+key,database='ledger-'+key+'-d1')


def is_free_host(host):
    return host.endswith("."+FREE_HOST)


def config(site, issuer, aud, uuid):
    free=is_free_host(site["host"])
    result={
        "name":site["worker"],"main":"dist/worker.mjs","compatibility_date":"2026-01-15",
        "no_bundle":True,"workers_dev":free,"preview_urls":False,"observability":{"enabled":False},
        "assets":{"directory":"./public","binding":"ASSETS","run_worker_first":True},
        "d1_databases":[{"binding":"LEDGER_DB","database_name":site["database"],"database_id":uuid}],
        "vars":{"LEDGER_HOST":site["host"],"ALLOWED_EMAILS":",".join(site["emails"])}
    }
    if free:
        result["vars"]["LOGIN"]="passkey"
    else:
        result["vars"].update(ACCESS_ISSUER=issuer,ACCESS_AUD=aud)
        result["routes"]=[{"pattern":site["host"],"custom_domain":True}]
    return result


def setup_sites(folder):
    assets=ASSETS/'sites'
    shutil.copyfile(ASSETS/'installer/free-store.mjs',folder/'free-store.mjs')
    for name in ['sites.mjs','smoke.mjs','drizzle.config.ts','db/schema.ts','.gitignore']:
        dest=folder/name
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(assets/name,dest)
    build=folder/'scripts/build.mjs'
    base=build.read_text(encoding='utf-8')
    if base.count('// Keep OCR')!=1:
        raise ValueError("Sites 빌드 입력 형식 확인 필요")
    build.write_text(base.split('// Keep OCR')[0]+(assets/'bundle.mjs').read_text(encoding='utf-8'),encoding='utf-8')
    pkg=folder/'package.json'
    info=json.loads(pkg.read_bytes())
    info['name']='team-receipt-ledger'
    info['scripts']={'build':'node scripts/build.mjs','db:generate':'drizzle-kit generate'}
    info['dependencies']['drizzle-orm']='0.45.2'
    info['devDependencies']['drizzle-kit']='0.31.10'
    pkg.write_text(json.dumps(info,indent=2),encoding='utf8')
    (folder/'.openai').mkdir()
    (folder/'.openai/hosting.json').write_text(json.dumps(dict(d1='DB',r2=None),indent=2),encoding='utf-8')


def prepare(site,target,platform="cloudflare"):
    if platform not in ("sites","cloudflare"):
        raise ValueError("설치 위치 확인 필요")
    if target.exists():
        raise ValueError("폴더가 이미 있습니다. 재개할 때는 기존 설치 폴더에서 이어서 진행하세요.")
    source=ASSETS/"site.zip"
    if hashlib.sha256(source.read_bytes()).hexdigest()!=(ASSETS/"site.sha256").read_text().strip():
        raise ValueError("초기 소스 SHA-256 검증 실패")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as td:
        folder=Path(td)/"project"
        folder.mkdir()
        if platform=="cloudflare":
            shutil.copytree(ASSETS/"installer",folder,dirs_exist_ok=True,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
        def customize(raw):
            for key,val in [('__TEAM_NAME__',site['team']),('__CARD_PAYER__','')]:
                for codec in ('utf-8','utf-16le','utf-16be'):
                    raw=raw.replace(key.encode(codec),val.encode(codec))
            return raw

        with ZipFile(source) as bundle:
            for rel in bundle.namelist():
                file=(folder/rel).resolve()
                if not file.is_relative_to(folder) or file.exists():
                    raise ValueError("패키지 경로 오류")
                file.parent.mkdir(parents=True,exist_ok=True)
                contents=bundle.read(rel)
                if rel.endswith(('.xlsx','.hwpx')):
                    with ZipFile(io.BytesIO(contents)) as tpl, ZipFile(file,'x') as out:
                        for item in tpl.infolist():
                            arr=tpl.read(item)
                            out.writestr(item,customize(arr) if item.filename.endswith(('.xml','.txt','.hpf')) else arr)
                else:
                    if platform=='cloudflare' and rel=='scripts/build.mjs':
                        contents=contents.replace(b"entryPoints:['edge.mjs']",b"entryPoints:['edge.mjs'],nodePaths:['./tools/node_modules']")
                    file.write_bytes(customize(contents) if rel.endswith('.js') else contents)
        if platform=="sites":
            setup_sites(folder)
        else:
            # Operational account settings are obtained later. Dry-run files must never be deployed.
            sample=dict(site,host='receipts.example.workers.dev' if site['host']==FREE_HOST else 'receipts.example.invalid',emails=['test@example.invalid'])
            dry=config(sample,'https://test-team.cloudflareaccess.com','a'*64,'00000000-0000-0000-0000-000000000001')
            (folder/'install.json').write_text(json.dumps(site,ensure_ascii=False,indent=2),encoding='utf8')
            (folder/'wrangler-check.json').write_text(json.dumps(dry,indent=2),encoding='utf8')
            (folder/'.gitignore').write_text('node_modules/\n.runtime/\n.wrangler/\ndist/\npublic/\nworker/generated-assets.js\n*.log\n.env*\n.dev.vars*\nwrangler*.json\ninstall.json\n.install*.json\n*.sqlite*\nbackup*/\ninvites.txt\n__pycache__/\n',encoding="utf8")
            shutil.copyfile(Path(__file__),folder/'prepare.py')
        folder.rename(target)
    return target


if __name__=='__main__':
    if not ASSETS.is_dir():
        raise SystemExit('새 팀 준비는 원본 스킬의 scripts/prepare.py에서 실행하세요.')
    p=argparse.ArgumentParser(description="팀별 Cloudflare D1 설치 준비")
    p.add_argument('--team',required=True)
    p.add_argument('--host',required=True)
    p.add_argument('--emails',nargs='+',required=True)
    p.add_argument('--name')
    p.add_argument('--out',type=Path)
    opts=p.parse_args()
    try:
        setup=settings(opts.team,opts.host,' '.join(opts.emails),opts.name)
        print(prepare(setup,(opts.out or Path(setup['worker'])).resolve()))
    except (ValueError,OSError) as exc:
        raise SystemExit(str(exc))
