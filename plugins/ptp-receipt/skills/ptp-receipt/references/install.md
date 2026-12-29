# 무료 전용 신규 설치

## 두 가지 주소 방식

| | 무료 기본 주소 (기본값) | 팀 도메인 (`--host`) |
|---|---|---|
| 주소 | `rct.<계정 이름>.workers.dev` | `receipts.example.org` |
| 쓰는 서비스 | Workers Free, D1 | Workers Free, D1, Zero Trust Free, 무료 DNS 영역 |
| 로그인 | 대장에 들어 있는 패스키 | Cloudflare Access 패스키 |
| 인증 | 브라우저 로그인 승인 | 권한이 채워진 API 토큰 |
| 결제 수단 | 입력하지 않음 | Zero Trust 등록 화면에서 요구됨 |

사용자가 도메인을 지정하지 않으면 무료 기본 주소를 쓴다. Cloudflare는 업무상 중요한 서비스에 자체 도메인을 권장하므로, 기본 주소는 소규모 팀용이라는 점을 한 번 알린다. Python 3.10+와 Node.js·npm이 필요하다. Node.js가 24보다 낮으면 도구가 설치 폴더 안에만 24를 내려받아 쓴다.

## 무료 기본 주소 설치

1. 생성된 폴더에서 `python deploy.py --login`을 실행하면 승인 주소가 나온다. 요청 권한은 계정·사용자 조회, Workers 스크립트, D1뿐이며 결제 권한은 요청하지 않는다. 승인은 사용자가 브라우저에서 직접 한다.
2. `python deploy.py`는 원격을 바꾸지 않고 계정, 요금제, 주소 이름, 이름 중복, D1 개수와 사용량을 확인한다. 정할 것이 있으면 종료 코드 2와 JSON을 돌려준다.
   - `--account`: 계정이 여러 개일 때 선택
   - `--subdomain`: 계정의 workers.dev 이름이 없을 때 등록할 이름. 계정 전체가 함께 쓰므로 반드시 사용자가 고른다. 이미 있으면 묻지 않고 그대로 쓴다.
   - `--confirm-free`: 요금제를 도구로 조회할 수 없을 때 사용자가 Free임을 확인
   - 주소 앞부분은 `rct`를 쓰고, 이미 있으면 `rct2`처럼 비어 있는 짧은 이름을 고른다. 다른 이름을 원하면 준비 단계의 `--name`으로 정한다.
3. `python deploy.py --apply`는 로컬 검증 → 계정 이름 등록 → 전용 D1과 빈 대장 → 대조 → Worker → 초대 링크 → 비로그인 차단 확인 순서로 진행한다.
4. `invites.txt`의 링크는 사람마다 하나이며 7일 안에 한 번만 쓸 수 있다. DB에는 링크의 해시만 저장한다. 링크를 가진 사람이 패스키를 등록할 수 있으므로 본인에게만 전달한다. 새로 만들면 쓰지 않은 이전 링크는 무효가 된다. 본인 인증 메일은 보내지 않는다.
5. 로그인은 12시간 유지된다. 기기의 지문·얼굴·PIN 확인을 항상 요구하고, 허용 이메일은 요청마다 다시 확인한다. Access와 달리 로그인 화면 요청도 Workers 무료 요청 수에 포함된다.
6. 무료 플랜은 요청 한 번에 CPU를 10ms까지 쓴다. 그래서 대장 조회와 엑셀·한글 전표 만들기는 사용자의 브라우저가 계산하고, 서버는 저장과 파일 전달만 맡는다. 연간 관리대장 가져오기처럼 드문 무거운 작업에서 오류 1102가 나오면 파일을 나누어 다시 시도한다.
7. 주소가 늦게 열리면 `python deploy.py --check`로 다시 확인한다. `install.json`, `.install-state.json`, `wrangler.json`은 팀 전용 공간에 보관한다. 전달이 끝난 `invites.txt`는 지운다.

## 팀 도메인 설치

주소는 Cloudflare에 등록된 무료 DNS 영역의 전용 하위 도메인이다. Zero Trust 등록과 결제 수단 입력은 사용자가 직접 하며, 원하지 않으면 무료 기본 주소로 바꾼다. 계정 전체의 기존 IdP, 정책, 구독, 결제 수단은 바꾸지 않는다.

1. 인증은 `CLOUDFLARE_API_TOKEN` 또는 실행 환경의 비밀값 보관함을 쓴다. 토큰이 없으면 도구가 필요한 권한이 채워진 생성 링크를 돌려준다. 명령행 인수, 소스, 대화에 비밀값을 기록하지 않는다. 403이 뜨면 부족한 권한을 알려 준다.
2. `python deploy.py`가 영역, 구독, 도메인·라우트·Worker 충돌, 광범위한 Access 규칙, D1을 확인한다. 패스키 제공자가 없으면 `--apply`에서 자동으로 추가한다. 모든 로그인 방식을 받는 기존 앱이 있으면 먼저 묻는다(`--allow-shared-passkeys`).
3. `--apply`는 Access 앱 → 전용 D1 및 빈 대장 → 대조 → Worker 순서다. 도메인 전체를 보호하며 허용 이메일 정책과 패스키 로그인만 연결한다. Worker는 HTTPS와 Host, JWT 서명·발급자·AUD·만료·이메일과 사용자 식별자를 다시 확인한다.
4. 배포 후 workers.dev와 미리보기 비활성화, 비로그인 요청의 Access 로그인 전환을 확인한다.

두 방식 모두 이관 설치는 같은 명령에 승인된 `--source`를 처음부터 붙인다. 배포 뒤 사용자가 직접 로그인해 대장과 급량비, 영수증 사진, 상세 검수, 증빙 출력을 확인한다. 한도·권한·충돌 오류 시 자동으로 구독을 바꾸거나 기존 사이트·DB를 지우지 않는다.

## 과금과 장애 처리

기본 설치 구성은 Workers Free, D1, 정적 자산이다. 팀 도메인 설치만 Access Free를 더한다. R2·유료 AI·Images·외부 OCR API 연결과 결제 활성화 코드는 없다. 무료 상태는 계정 구독으로 확인하고, 조회 권한이 없는 기본 주소 설치에서는 사용자가 요금제 화면으로 확인한다. 무료 한도는 계정 전체가 공유한다. 한도 오류 시 결제·용량 구매·대체 저장소 전환 없이 해당 요청이 실패한다. 쓰기가 실패하면 새로 조회한 뒤 저장 여부를 확인하고 재개한다. 예산 알림은 차단 수단으로 사용하지 않는다.

- 무료 기준은 Workers 동적 요청 하루 10만, D1 읽기 하루 500만 행·쓰기 10만 행, DB당 500MB 및 계정 합계 5GB, DB 최대 10개다. 일일 한도는 UTC 0시에 초기화된다. 저장 용량은 데이터를 정리하거나 백업한 뒤 다시 확인한다.
- 무료 플랜의 중단 동작은 Cloudflare가 집행한다. 운영자가 나중에 계정을 Paid로 전환하면 과금 조건도 변하므로 계속 무료임을 전제하지 않는다. 계정 내 다른 서비스의 요금 및 외부 도메인 등록비를 별도 확인한다.
- 팀 도메인 설치에서 요금제 조회에 실패하거나, 어느 방식이든 유료 상태가 보이면 배포를 중지한다. 새 유료 구독, 유료 시험, 외부 판독 키를 연결하지 않는다. 다른 팀의 도메인·저장소·플랜 변경은 별도 작업이다.
- 중단되면 `.install-state.json`과 리소스 ID를 대조한다. 같은 설치 폴더·동일한 백업·새 서비스용 미공개 DB로만 재개한다. Worker가 이미 생겼으면 배포를 반복하지 말고 먼저 경로와 인증을 점검한다. 실패 시 앱 연결을 넓히지 않는다. 이전 버전 복구와 자료 복구를 각각 확인한다.

[Workers 무료 한도](https://developers.cloudflare.com/workers/platform/limits/) · [D1 초과 동작](https://developers.cloudflare.com/d1/platform/pricing/) · [D1 저장 한도](https://developers.cloudflare.com/d1/platform/limits/) · [구독 조회](https://developers.cloudflare.com/api/accounts/subscriptions/methods/get/) · [Access 앱](https://developers.cloudflare.com/api/zero-trust/access/applications/methods/create/) · [D1 쿼리](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/)

## Access 패스키 설정 및 검증 (팀 도메인)

- [Cloudflare Access 패스키](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/passkeys/)를 사용한다. 소유자가 Zero Trust → Integrations → Identity providers → Add an identity provider에서 Passkeys를 한 번 설정한다. 계정 공용 설정인 자동 프롬프트는 이미 등록된 다른 앱에 미칠 영향을 확인한 경우에만 켠다. 제공자가 없거나 중복되거나 조회가 거절되면 유료 전환이나 PIN 단독 배포 없이 중단한다.
- 첫 접속에서 패스키 등록을 선택한다. 최초 소유 확인은 사용자가 직접 이메일 인증을 마치고 기기에서 지문·얼굴·Windows Hello 등으로 등록한다. 이후 새 브라우저 세션에서 패스키로 로그인하고 허용 이메일, 대장 조회를 확인한다. 등록·기기 승인과 실제 재로그인 성공을 구분한다.
- 기존 사이트 전환은 요청한 호스트에만 적용한다. 기존 앱과 계정·호스트·AUD·허용 정책을 대조하고 설정을 백업한다. 먼저 해당 앱에서 기존 방법과 Passkeys를 함께 허용한 후 소유자가 패스키로 로그인해 대장 접근을 확인한다. 그 후 해당 앱의 로그인 방식을 Passkeys로 한정하고 정책과 접근을 재검증한다. 중간에 실패하면 기존 로그인 경로를 유지한다. 다른 앱이나 공용 제공자를 삭제하지 않는다. 대장·Worker 재배포 없이 Access 설정에서 진행한다.
