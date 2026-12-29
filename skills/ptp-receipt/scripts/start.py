"""Resolve required fields in order; only prepare a local, isolated source tree."""
import argparse
import json
import shutil
import sys
from pathlib import Path
from prepare import FREE_HOST, prepare, settings, team_name

if hasattr(sys.stdout,'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

QUESTIONS = {
    'platform': '어디에 설치할까요?  1. ChatGPT Sites  2. Cloudflare(패스키)',
    'team': '대장에 표시할 팀명은 무엇인가요?',
    'emails': '대장에 접속을 허용할 이메일은 무엇인가요? 여러 명은 쉼표로 구분하세요.',
}


def platform_name(value):
    value=''.join(value.casefold().split())
    if value in ('1','chatgpt','chatgptsites','chatgpt사이트','sites','챗지피티','챗gpt'):
        return 'sites'
    if value in ('2','cloudflare','클라우드플레어','cf'):
        return 'cloudflare'
    raise ValueError('설치 위치를 ChatGPT Sites 또는 Cloudflare 중 하나로 선택하세요.')


def renew(old,target):
    """New program files for an installed ledger. Only the installation record is carried over."""
    if target is None:
        raise ValueError('새 폴더를 --out으로 지정하세요.')
    site=json.loads((old/'install.json').read_text(encoding='utf-8'))
    record=old/'.install-state.json'
    if not record.is_file() or not json.loads(record.read_text(encoding='utf-8')).get('published'):
        raise ValueError('설치가 끝난 폴더를 지정하세요. install.json과 .install-state.json이 필요합니다.')
    target=prepare(site,target.resolve(),platform='cloudflare')
    shutil.copyfile(record,target/'.install-state.json')
    return target


def prompt(args):
    if args.renew:
        print(renew(args.renew,args.out))
        return
    def missing(names):
        fields=[name for name in names if not getattr(args,name)]
        if fields and (args.questions or not sys.stdin.isatty()):
            print(json.dumps({'questions':[QUESTIONS[name] for name in fields]},ensure_ascii=False))
            raise SystemExit(2)
        for name in fields:
            setattr(args,name,input(QUESTIONS[name]+' ').strip())
    missing(['platform','team'])
    platform=platform_name(args.platform)
    team=team_name(args.team)
    if args.out and args.out.exists():
        raise ValueError('이미 사용 중인 폴더입니다. 해당 사이트의 설치 상태를 확인하세요.')
    if platform=='sites':
        if args.host or args.emails or args.name:
            raise ValueError('ChatGPT Sites의 팀 공유는 설치 후 Sites에서 설정하세요.')
        site={'team':team}
        folder='ledger-sites'
    else:
        missing(['emails'])
        site=settings(team,args.host or FREE_HOST,args.emails,args.name)
        folder='ledger-'+site['worker'].removeprefix('ledger-')
    target=(args.out or Path(folder)).resolve()
    print(prepare(site,target,platform=platform))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='팀 업추비 대장 설치 시작')
    parser.add_argument('--questions',action='store_true',help='누락된 항목만 출력하고 입력을 기다리지 않습니다.')
    for name in QUESTIONS:
        parser.add_argument('--'+name,type=str.strip)
    parser.add_argument('--host',type=str.strip,help='팀 도메인의 하위 주소. 비우면 무료 기본 주소(workers.dev)를 씁니다.')
    parser.add_argument('--name',type=str.strip,help='무료 기본 주소의 짧은 앞부분. 비우면 rct를 씁니다.')
    parser.add_argument('--renew',type=Path,metavar='설치폴더',help='설치된 대장을 이 스킬의 새 버전으로 갱신할 폴더를 만듭니다.')
    parser.add_argument('--out',type=Path)
    try:
        prompt(parser.parse_args())
    except (OSError,ValueError,EOFError) as error:
        raise SystemExit(str(error))
