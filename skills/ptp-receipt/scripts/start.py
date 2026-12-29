"""Resolve required fields in order; only prepare a local, isolated source tree."""
import argparse
import json
import sys
from pathlib import Path
from prepare import prepare, settings, team_name

QUESTIONS = {
    'platform': '어디에 설치할까요?  1. ChatGPT Sites  2. Cloudflare(패스키)',
    'team': '대장에 표시할 팀명은 무엇인가요?',
    'host': 'Cloudflare에 연결할 팀 전용 주소는 무엇인가요? 도메인이 없으면 workers.dev를 입력하세요(무료 기본 주소).',
    'emails': '대장에 접속을 허용할 이메일은 무엇인가요? 여러 명은 쉼표로 구분하세요.',
}


def platform_name(value):
    value=''.join(value.casefold().split())
    if value in ('1','chatgpt','chatgptsites','chatgpt사이트','sites','챗지피티','챗gpt'):
        return 'sites'
    if value in ('2','cloudflare','클라우드플레어','cf'):
        return 'cloudflare'
    raise ValueError('설치 위치를 ChatGPT Sites 또는 Cloudflare 중 하나로 선택하세요.')


def prompt(args):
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
        if args.host or args.emails:
            raise ValueError('ChatGPT Sites의 팀 공유는 설치 후 Sites에서 설정하세요.')
        site={'team':team}
        folder='ledger-sites'
    else:
        missing(['host','emails'])
        site=settings(team,args.host,args.emails)
        folder=site['worker']
    target=(args.out or Path(folder)).resolve()
    print(prepare(site,target,platform=platform))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='팀 영수증 대장 설치 시작')
    parser.add_argument('--questions',action='store_true',help='누락된 항목만 출력하고 입력을 기다리지 않습니다.')
    for name in QUESTIONS:
        parser.add_argument('--'+name,type=str.strip)
    parser.add_argument('--out',type=Path)
    try:
        prompt(parser.parse_args())
    except (OSError,ValueError,EOFError) as error:
        raise SystemExit(str(error))
