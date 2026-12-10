# Gemini 화면 절차

2026-12-09에 생성을, 2026-12-10에 공유 링크로 받기를 실제로 확인한 절차.

- **주소**: `https://gemini.google.com/app` (`preview_start` 또는 `navigate`)
- **로그인 판별**: "Google 계정: …" 버튼이 있으면 로그인 상태. "로그인" 버튼만 있으면 미로그인.
- **입력**: `textbox "Gemini 프롬프트 입력"`을 클릭하고 `이미지를 만들어줘: <프롬프트>`를 입력한 뒤 Enter. 별도 모드 선택은 필요 없다. 새 이미지는 `/app` 새 채팅에서 시작한다.
- **대기**: 약 60~100초. `wait` 10초씩 반복. 중간에 "Translating…", "Reviewing generated visual alignment" 같은 문구가 보인다. 탭 제목이 대화 주제로 바뀌고 이미지 위에 공유·복사·다운로드 아이콘이 나타나면 완료. 3분이 넘으면 오류나 한도 안내가 있는지 확인한다.
- 브라우저 창이 좁으면 모바일 화면으로 보이지만 동작에는 문제없다.

## 받기: 공유 링크로 직접 받기 (기본)

다운로드 버튼을 누르면 내장 브라우저에 Windows **저장 창**이 뜬다. 폴더 지정과 저장 버튼은 Claude가 누를 수 없어 사용자가 직접 해야 하고, 그 사이 작업이 멈춘다. 공유 링크의 이미지 주소는 로그인 없이 받을 수 있어서 저장 창 없이 원하는 폴더에 바로 저장된다.

**허락 먼저**: 공유 링크는 공개 링크다. 링크를 아는 누구나 프롬프트와 이미지를 볼 수 있다. 다운로드 허락을 받을 때 함께 묻는다.

> 이미지 1장을 Gemini 공개 공유 링크(링크를 아는 사람은 프롬프트와 이미지를 볼 수 있음)로 만들어 받아도 될까요?

허락하지 않으면 아래 "대안: 다운로드 버튼"으로 받는다.

1. 이미지 위 `button "이미지 공유"`를 누른다. "이미지에 대한 공유 가능한 공개 링크" 창에 `share.gemini.google/<코드>` 링크가 나온다.
2. 링크 주소를 읽는다.
   ```js
   [...document.querySelectorAll('a')].map(a => a.href).find(h => h.includes('share.gemini.google'))
   ```
3. `preview_start`에 그 링크를 `url`로 주어 새 탭으로 연다. `gemini.google.com/share/…`로 넘어간다.
4. 새 탭에서 실제 이미지 주소를 찾는다. 화면의 `<img>`는 `blob:` 주소라서 쓸 수 없다. 네트워크 기록에서 `/gg/`로 시작하는 주소를 찾는다.
   ```js
   await new Promise(r => setTimeout(r, 3000));
   performance.getEntriesByType('resource').map(e => e.name)
     .find(n => n.startsWith('https://lh3.googleusercontent.com/gg/'))
   ```
5. 주소 끝의 `=s2720-rw?alr=yes` 부분(마지막 `=`부터)을 `=d`로 바꿔 PowerShell로 받는다. `-rw`를 그대로 두면 WebP로 받아진다.
   ```powershell
   $u = "<4번 주소에서 마지막 = 앞까지>=d"
   Invoke-WebRequest -Uri $u -OutFile "<폴더>\<의미있는이름>.png" -UseBasicParsing
   ```
6. 받은 파일의 첫 바이트가 `89 50 4E 47`(PNG)이고 크기가 MB 단위인지 확인한다. 시험 결과: 2720×1530 PNG, 약 5.2MB.
7. 공유 탭을 닫는다(`tabs_close`). 공개 링크는 지울 때까지 남는다. 마지막 보고에 "공개 링크는 gemini.google.com/sharing 에서 지울 수 있다"고 알린다. 지우기는 사용자가 원할 때만 한다.

**쓰지 말 것**: 원래 대화 화면의 `/gg-dl/` 주소는 로그인이 필요해 PowerShell로 받으면 403이 난다. 대화 화면의 `blob:` 주소를 JS로 base64로 꺼내는 방법은 수 MB 문자열이 되어 도구 출력에 맞지 않는다.

## 대안: 다운로드 버튼

공개 링크를 원하지 않을 때 쓴다.

- 이미지 위 아래 화살표 아이콘(`button "원본 크기 이미지 다운로드"`)을 한 번만 누른다. 여러 번 누르면 저장 창이 겹쳐 뜬다.
- 저장 창이 뜨면 `tabs_context`로 브라우저 창이 보이는지 확인하고 사용자에게 알린다: "저장 창에서 폴더를 고르고 저장을 눌러 주세요." Claude가 저장 창을 조작하지 않는다.
- 사용자가 저장했다고 하면 고른 폴더(보통 `%USERPROFILE%\Downloads`)에서 `Gemini_Generated_Image_<임의문자>.png` 최신 파일을 찾는다. 시험 결과: 2720×1530, 약 7.5MB.
