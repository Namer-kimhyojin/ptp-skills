#!/usr/bin/env python
"""한 계약의 서류 묶음 점검: python check_package.py 파일1.hwpx 파일2.hwpx ... [--경로 수의|견적|자체|장기] [--목적물 용역|물품|공사] [--단계 계약|완료|선금]
HWPX에서 계약명·금액·상대방·날짜를 뽑아 서로 다른지, 있어야 할 서류가 빠졌는지 본다. 서명·날인의 진위는 판단하지 않는다.
PDF·스캔은 Claude가 직접 읽어 비교한다."""
import argparse, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ptp_common import json, to_int, han, dt
from fill_form import text_of

DOC = [('선급금 청구서', r'선\s*급\s*금\s*청\s*구\s*서'), ('선금급 사용계획서', r'선\s*금\s*급\s*사\s*용\s*계\s*획'), ('대금청구서', r'대\s*금\s*청\s*구\s*서'),
       ('완료검사계', r'완\s*료\s*검\s*사\s*계'), ('납품완료계', r'납\s*품\s*완\s*료\s*계'), ('납품확인서', r'납\s*품\s*확\s*인\s*서'), ('준공검사원', r'준\s*공\s*검\s*사\s*원'),
       ('준공계', r'준\s*공\s*계'), ('완료계', r'완\s*료\s*계'), ('감독조서', r'감\s*독\s*조\s*서'), ('하자보수보증금 지급각서', r'하자보수보증금\s*지급각서'),
       ('수의계약 체결 제한 여부 확인서', r'수의계약 체결 제한 여부 확인서'), ('승낙사항', r'승\s*낙\s*사\s*항'), ('청렴계약 이행 서약서', r'청렴계약 이행 서약서'),
       ('보안각서', r'보\s*안\s*각\s*서'), ('안전보건관리 준수 서약서', r'안전보건관리 준수 서약서'), ('도급계약서', r'도급계약서'),
       ('원가계산서·산출조사서', r'원가계산서|산출기초조사서'), ('각서', r'각\s+서')]
NEED = {
    ('수의', '계약'): ['수의계약 체결 제한 여부 확인서', '각서'], ('견적', '계약'): ['수의계약 체결 제한 여부 확인서', '각서'],
    ('자체', '계약'): ['승낙사항', '청렴계약 이행 서약서', '보안각서', '안전보건관리 준수 서약서', '수의계약 체결 제한 여부 확인서', '각서'],
    ('장기', '계약'): ['도급계약서', '청렴계약 이행 서약서', '보안각서', '안전보건관리 준수 서약서', '수의계약 체결 제한 여부 확인서', '각서'],
}
DONE = {'용역': ['감독조서', '완료검사계', '완료계', '대금청구서'], '공사': ['감독조서', '준공검사원', '준공계', '대금청구서'],
        '물품': ['감독조서', '납품확인서', '납품완료계', '대금청구서']}


def kind(t):
    head = t[:160]
    for n, r in DOC:
        if re.search(r, head):
            return n
    return '알 수 없음'


def extract(t):
    d = {}
    m = re.search(r'(?:용\s*역\s*명|공\s*사\s*명|구매계약명|계\s*약\s*명)\s*:?\s*[:：]\s*(\S[^\n]*)', t)
    if m:
        d['계약명'] = m[1].strip()
    amts = [(int(a.replace(',', '')), h) for a, h in re.findall(r'금\s*([\d,]{4,})원\s*\(금\s*([가-힣]+?)원', t)]
    d['금액'] = [a for a, _ in amts if a]
    d['금액오류'] = [f'{a:,}원인데 한글은 "{h}"(맞는 표기 {han(a)})' for a, h in amts if a and '○' not in h and h != han(a)]
    m = re.search(r'상\s*호\s*(?:명)?\s*[:：]\s*(\S[^\n]*)', t)
    if m:
        d['상호'] = re.sub(r'\(인\)', '', m[1]).strip()
    for k, r in (('검사완료일', r'(?:검사완료일자?|검\s*수\s*일\s*자)\s*:'), ('완료일', r'(?:완\s*료\s*일\s*자|완료년월일|준공년월일|납\s*품\s*일\s*자)\s*:'), ('계약일', r'계약년월일\s*:')):
        m = re.search(r + r'\s*(\d{4})\D+?(\d{1,2})\D+?(\d{1,2})', t)
        if m and m[2] != '00':
            d[k] = dt.date(int(m[1]), int(m[2]), int(m[3]))
    ds = re.findall(r'(?m)^\s*(\d{4})\s*[년.]\s*(\d{1,2})\s*[월.]\s*(\d{1,2})\s*[일.]\s*$', t)
    ds = [x for x in ds if x[1] != '00' and x[2] != '00']
    if ds:
        d['제출일'] = dt.date(*map(int, ds[-1]))
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--경로')
    ap.add_argument('--목적물')
    ap.add_argument('--단계')
    a = ap.parse_args()
    docs, issue = [], []
    for p in a.files:
        if not p.lower().endswith('.hwpx'):
            issue.append(f'{os.path.basename(p)}: HWPX가 아니어서 자동으로 읽지 않음(.hwp는 HWPX로 저장, PDF·스캔은 눈으로 확인)')
            continue
        t = text_of(p)
        docs.append((os.path.basename(p), kind(t), extract(t), t))
    for k in ('계약명', '상호'):
        s = {}
        for f, n, d, _ in docs:
            if d.get(k) and '○' not in d[k]:
                s.setdefault(re.sub(r'\s+', '', d[k]), []).append(f'{n}="{d[k]}"')
        if len(s) > 1:
            issue.append(f'{k} 불일치: ' + ' / '.join(x[0] for x in s.values()))
    am = {}
    for f, n, d, _ in docs:
        if d['금액'] and n != '선급금 청구서':
            am.setdefault(d['금액'][0], []).append(n)
        issue += [f'{n}: 금액 표기 오류 {x}' for x in d['금액오류']]
    if len(am) > 1:
        issue.append('계약금액 불일치: ' + ' / '.join(f'{k:,}원({", ".join(v)})' for k, v in am.items()))
    for k in ('계약일', '완료일', '검사완료일'):
        s = {}
        for f, n, d, _ in docs:
            if d.get(k):
                s.setdefault(d[k], []).append(n)
        if len(s) > 1:
            issue.append(f'{k} 불일치: ' + ' / '.join(f'{x}({", ".join(v)})' for x, v in s.items()))
    insp = [d['검사완료일'] for _, _, d, _ in docs if d.get('검사완료일')]
    for f, n, d, t in docs:
        if n in ('완료계', '준공계', '납품완료계', '대금청구서') and insp and d.get('제출일') and d['제출일'] < max(insp):
            issue.append(f'{n}: 제출일 {d["제출일"]}이 검사완료일 {max(insp)}보다 빠름')
        if '작성 시 해당문구 삭제' in t:
            issue.append(f'{n}: "작성 시 해당문구 삭제" 안내문이 남아 있음')
        if re.search(r'(재단|테크노파크)\s*계약(규정|규칙)', t):
            when = d.get('계약일') or d.get('제출일') or next((x[2]['계약일'] for x in docs if x[2].get('계약일')), None)     # 확인서는 계약일 칸이 없어 서류 날짜로 본다
            if when and when < dt.date(2026, 10, 23):
                issue.append(f'{n}: 재단 계약규정·계약규칙 인용. 날짜 {when}은 계약규칙 폐지(2026-10-23) 전이라 당시 근거일 수 있음. 새로 쓰는 서류면 시행령 조문으로 적고 재무회계팀 확인')
            else:
                issue.append(f'{n}: 삭제·폐지된 재단 계약규정·계약규칙을 근거로 적음(지방계약법 시행령 조문으로 바꿈)')
        ph = sorted(set(re.findall(r'0{2,4}\s*년\s*00|20\d\d년\s*00월|금0+,[0,]+원|○○○|제○호|\(예금주\)|\b0{3}-0{2,4}-0{4,}', t)))
        if ph:
            issue.append(f'{n}: 채우지 않은 자리 {", ".join(ph[:4])}')
    have = [n for _, n, _, _ in docs]
    need = DONE.get(a.목적물, []) if a.단계 == '완료' else ['선급금 청구서', '선금급 사용계획서', '각서'] if a.단계 == '선금' else NEED.get((a.경로, a.단계), [])
    miss = [n for n in need if n not in have]
    extra = {'완료': '전자세금계산서, 하자보수보증(각서 또는 증권), 결과물', '선금': '선금 이행보증증권', '계약': '견적서 3부, 유사실적 3개사(붙임1 수의) 등'}.get(a.단계, '')
    print(json.dumps({'서류': [{'파일': f, '종류': n, **{k: (str(v) if isinstance(v, dt.date) else v) for k, v in d.items() if k != '금액오류'}} for f, n, d, _ in docs],
                      '문제': issue, '빠진 서류': miss, '파일 밖에서 확인할 것': extra}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
