# 무료 전용 신규 설치

## 입력과 최초 계정 준비

팀 정보는 세 가지다. 팀명은 화면과 출력 서식에 들어간다. 주소는 Cloudflare에 등록된 무료 DNS 영역의 전용 하위 도메인이다. 도메인이 없으면 `workers.dev`를 입력한다. 이때 배포 도구가 계정의 workers.dev 이름을 조회해 전체 주소를 정하고, 같은 호스트에 Access 앱을 먼저 만든 뒤 Worker를 올린다. 대시보드 Workers & Pages에서 계정의 workers.dev 이름이 정해져 있어야 한다. 메일 주소는 Access와 Worker에 똑같이 적용하며, 인증된 팀원은 전 건을 공유한다. 같은 주소에 다른 팀명을 붙이면 기존 호스트와 충돌하므로 중단한다.

한 번만 준비할 항목은 인증과 계정 권한이다. Python 3.10+, Node.js 24 LTS 이상, npm, 활성 Free DNS 영역, Zero Trust Free 조직에 설정된 Cloudflare Access 패스키(Passkeys)가 필요하다. Zero Trust를 처음 쓰면 소유자가 무료 플랜을 선택해 팀을 등록하고 본인 인증을 마친다. 계정 전체의 기존 IdP, 정책, 구독, 결제 수단은 바꾸지 않는다. Free 좌석은 계정 단위이므로 기존 사용자를 포함해 무료 범위 안에서 설치한다.

계정에 이미 설정된 로컬 `CLOUDFLARE_API_TOKEN` 또는 설치본 Wrangler 인증을 사용한다. 결제 정보 조회, 영역·DNS·경로 조회, Workers 스크립트 및 사용자 지정 도메인 관리, D1 관리, Zero Trust 조직·ID 공급자 조회와 Access 앱·정책 편집 권한이 필요하다. `workers.dev` 설치는 영역·DNS·경로 권한 대신 계정 설정 조회(Account Settings Read) 권한을 쓴다. 토큰이 여러 계정에 닿으면 `CLOUDFLARE_ACCOUNT_ID`로 하나를 지정한다. 다른 서비스에 대한 변경 권한을 요청하지 않는다. 기본 Wrangler 로그인만으로는 결제·Access 조회가 거절될 수 있다. 403이 뜨면 어떤 권한이 부족한지 알려 주고 승인된 로컬 인증 연결을 기다린다. 명령행 인수, 소스, 예시 파일, 대화에 비밀값을 기록하지 않는다.

## 신규 팀 설치 순서

1. 설치 위치를 Cloudflare로 선택한 후 팀명·주소·허용 이메일을 사용한다. 기존 작업 폴더를 재사용하지 않는다. Windows에서 Python 실행 파일은 `py -3` 또는 준비된 Python 환경을 쓴다.
2. 생성된 설치 폴더에서 `python check.py`를 실행한다. npm 잠금 파일을 사용하고 OCR 모델은 원래의 공개 주소에서 크기와 SHA-256을 확인한 뒤 정적 자산에 포함한다. 영수증 파일을 모델 서버에 보내지 않는다. 검증은 로컬 JWT, D1 저장과 충돌 처리, 6MB 파일, 검수·사진 선택 및 Wrangler 모의 배포를 포함한다. `wrangler-check.json`은 점검용이다.
3. `python deploy.py`로 원격 사전 확인을 실행한다. 호스트의 계정과 DNS 영역을 찾아 팀별 고유 이름을 계산한다. 구독 상태, 쓰는 도메인·라우트·Worker, 광범위한 Access 규칙, D1 개수와 사용량이 확인되지 않으면 멈춘다. 사용자가 요청한 대상이 맞고 검사에 통과하면 `python deploy.py --apply`를 사용한다. 실제 배포 시에도 동일한 검사를 다시 한다.
4. 신규 설치는 각 팀별 Access 앱 → 전용 D1 및 빈 대장 초기화 → 대조 → Worker 순서다. 도메인 전체를 보호하며 허용 이메일 정책과 패스키 로그인만 연결한다. 앱의 allowed_idps를 다시 읽어 Passkeys 제공자 하나인지 검사한다. Worker는 HTTPS와 Host, JWT 서명·발급자·AUD·만료·이메일과 사용자 식별자를 다시 확인한다. 기존 주소를 강제로 교체하거나 미리보기 주소를 대신 공개하지 않는다. 이관 설치는 같은 명령에 승인된 `--source`를 처음부터 붙인다.
5. 배포 후 CLI로 설정과 바인딩, 미리보기 비활성화(자체 도메인 설치는 workers.dev도 비활성화), 비로그인 요청의 Access 로그인 전환을 확인한다. 도메인이나 인증서 전파가 지연되면 현재 배포를 조회한다. 설치 이력과 설치 폴더(특히 `install.json`, `.install-state.json`, `wrangler.json`)를 팀 전용 공간에 보관한다. 한도·권한·충돌 오류 시 자동으로 구독을 바꾸거나 기존 사이트·DB를 지우지 않는다.
6. 사용자가 허용한 주소로 직접 로그인한 뒤 /api/install-status의 ready와 build, 대장과 급량비, 영수증 사진, 상세 검수·무시와 증빙 출력을 확인한다. 비허용 이메일과 다른 팀의 JWT가 거절되는지도 구분해 보고한다. 로그인 코드를 대신 수집하지 않는다. 로그인이 필요한 경우 실제 검증 범위를 표시한다.

## 과금과 장애 처리

기본 설치 구성은 Workers Free, D1, Access Free, 정적 자산이다. R2·유료 AI·Images·외부 OCR API 연결과 결제 활성화 코드는 없다. 초기 설정과 배포 직전에 계정 구독으로 무료 상태를 확인한다. 무료 한도는 계정 전체가 공유한다. 한도 오류 시 결제·용량 구매·대체 저장소 전환 없이 해당 요청이 실패한다. 쓰기가 실패하면 새로 조회한 뒤 저장 여부를 확인하고 재개한다. 예산 알림은 차단 수단으로 사용하지 않는다.

- 무료 기준은 Workers 동적 요청 하루 10만, D1 읽기 하루 500만 행·쓰기 10만 행, DB당 500MB 및 계정 합계 5GB, DB 최대 10개다. 일일 한도는 UTC 0시에 초기화된다. 저장 용량은 데이터를 정리하거나 백업한 뒤 다시 확인한다.
- 무료 플랜의 중단 동작은 Cloudflare가 집행한다. 운영자가 나중에 계정을 Paid로 전환하면 과금 조건도 변하므로 계속 무료임을 전제하지 않는다. 계정 내 다른 서비스의 요금 및 외부 도메인 등록비를 별도 확인한다.
- 계정 요금제 조회에 실패하거나 Free가 응답에 명시되지 않으면 배포를 중지한다. 새 유료 구독, 유료 시험, 외부 판독 키를 연결하지 않는다. 다른 팀의 도메인·저장소·플랜 변경은 별도 작업이다.
- 중단되면 `.install-state.json`과 리소스 ID를 대조한다. 같은 설치 폴더·동일한 백업·새 서비스용 미공개 DB로만 재개한다. Worker가 이미 생겼으면 배포를 반복하지 말고 먼저 경로와 인증을 점검한다. 실패 시 앱 연결을 넓히지 않는다. 이전 버전 복구와 자료 복구를 각각 확인한다.

[Workers 무료 한도](https://developers.cloudflare.com/workers/platform/limits/) · [D1 초과 동작](https://developers.cloudflare.com/d1/platform/pricing/) · [D1 저장 한도](https://developers.cloudflare.com/d1/platform/limits/) · [구독 조회](https://developers.cloudflare.com/api/accounts/subscriptions/methods/get/) · [Access 앱](https://developers.cloudflare.com/api/zero-trust/access/applications/methods/create/) · [D1 쿼리](https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/)

## 패스키 설정 및 검증

- [Cloudflare Access 패스키](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/passkeys/)를 사용한다. 소유자가 Zero Trust → Integrations → Identity providers → Add an identity provider에서 Passkeys를 한 번 설정한다. 계정 공용 설정인 자동 프롬프트는 이미 등록된 다른 앱에 미칠 영향을 확인한 경우에만 켠다. 제공자가 없거나 중복되거나 조회가 거절되면 유료 전환이나 PIN 단독 배포 없이 중단한다.
- 첫 접속에서 패스키 등록을 선택한다. 최초 소유 확인은 사용자가 직접 이메일 인증을 마치고 기기에서 지문·얼굴·Windows Hello 등으로 등록한다. 이후 새 브라우저 세션에서 패스키로 로그인하고 허용 이메일, 대장 조회를 확인한다. 등록·기기 승인과 실제 재로그인 성공을 구분한다.
- 기존 사이트 전환은 요청한 호스트에만 적용한다. 기존 앱과 계정·호스트·AUD·허용 정책을 대조하고 설정을 백업한다. 먼저 해당 앱에서 기존 방법과 Passkeys를 함께 허용한 후 소유자가 패스키로 로그인해 대장 접근을 확인한다. 그 후 해당 앱의 로그인 방식을 Passkeys로 한정하고 정책과 접근을 재검증한다. 중간에 실패하면 기존 로그인 경로를 유지한다. 다른 앱이나 공용 제공자를 삭제하지 않는다. 대장·Worker 재배포 없이 Access 설정에서 진행한다.
