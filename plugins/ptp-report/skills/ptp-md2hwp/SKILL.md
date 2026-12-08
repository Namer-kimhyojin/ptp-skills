---
name: ptp-md2hwp
description: "마크다운(.md) 파일을 한글(.hwpx) 문서로 변환. MD→HWP 변환, md2hwp, 마크다운을 hwp로, md 파일 한글 변환 요청 시 사용."
---

# ptp-md2hwp 스킬 — 마크다운 → HWPX 변환

마크다운 파일을 `md2hwp` CLI를 사용해 한글(HWPX) 문서로 변환하는 스킬.

## 환경 설정

이 스킬은 PC에 설치한 `md2hwp` 변환 도구(Python)를 부른다. 처음 쓸 때 사용자에게 **md2hwp 설치 폴더**를 물어 아래 `<md2hwp폴더>` 자리에 넣는다.

| 운영체제 | Python 실행파일 |
|---|---|
| Windows | `<md2hwp폴더>\.venv\Scripts\python.exe` |
| macOS·Linux | `<md2hwp폴더>/.venv/bin/python` |

> **중요**: 사용자 PC의 가상환경(.venv)은 Claude가 직접 실행할 수 없는 경우가 많다.
> 그럴 때는 변환 명령어를 사용자에게 주고 실행하도록 안내한다. 아래 예시는 Windows PowerShell 기준이다.

---

## 핵심 명령어

### 1. 단일 파일 변환 (convert)

```powershell
cd <md2hwp폴더>
.venv\Scripts\python.exe -m md2hwp convert <입력.md> <출력.hwpx> --style formal --numbering official
```

**옵션:**

| 옵션 | 기본값 | 선택지 | 설명 |
|------|--------|--------|------|
| `--style` | `formal` | `formal` / `academic` / `modern` | 글자·문단 스타일 |
| `--numbering` | `official` | `official` / `academic` | 번호 체계 |
| `--table` | `default` | `default` | 표 스타일 |
| `--template` | (없음) | 템플릿 이름 | 리포트 레이아웃 |
| `--config` | (없음) | JSON 경로 | 사용자 설정 직접 지정 |

출력 경로 생략 시 입력 파일과 같은 폴더에 `.hwpx`로 저장.

### 2. 폴더 일괄 변환 (batch)

```powershell
.venv\Scripts\python.exe -m md2hwp batch <입력폴더> <출력폴더> --style formal
```

### 3. 여러 MD를 하나의 HWPX로 합치기 (merge)

```powershell
.venv\Scripts\python.exe -m md2hwp merge <입력폴더> <출력.hwpx> --sort name --style formal
```

`--sort name` (파일명 순) / `--sort modified` (수정시간 순)

---

## Claude 작업 흐름

### 케이스 A — 사용자가 MD 내용을 붙여넣거나 파일을 첨부한 경우

1. **MD 파일 저장**: 내용을 `<md2hwp폴더>\` 아래 파일로 저장
2. **옵션 파악**: 스타일·번호체계 요청 확인 (없으면 `formal` / `official` 기본값)
3. **변환 명령어 제공**:

```powershell
cd <md2hwp폴더>
.venv\Scripts\python.exe -m md2hwp convert "파일명.md" "파일명.hwpx" --style formal --numbering official
```

4. **실행 후 오류 있으면** 로그를 받아 디버깅

### 케이스 B — 사용자가 MD 파일 경로를 알려준 경우

md2hwp 폴더 안이면 바로 명령어 제공.
다른 경로면 절대경로 사용:

```powershell
.venv\Scripts\python.exe -m md2hwp convert "C:\경로\파일.md" "C:\경로\파일.hwpx"
```

### 케이스 C — 폴더 안 MD를 일괄 변환하는 경우

```powershell
.venv\Scripts\python.exe -m md2hwp batch "C:\입력폴더" "C:\출력폴더" --style formal
```

---

## 스타일 프리셋

| 프리셋 | 특징 | 주요 용도 |
|--------|------|-----------|
| `formal` | 함초롬바탕, 공문서 여백·줄간격 | 공문서, 보고서, 사업계획서 |
| `academic` | 논문 스타일 | 학술 문서, 연구보고서 |
| `modern` | 현대적 레이아웃 | 제안서, 소개자료 |

## 번호 체계

| 프리셋 | 예시 | 용도 |
|--------|------|------|
| `official` | 1. → 가. → 1) → 가) | 공문서 표준 |
| `academic` | 1. → 1.1. → 1.1.1. | 논문·기술문서 |

---

## 오류 대응

### `ModuleNotFoundError: No module named 'md2hwp'`
venv 미활성화. 전체 경로로 실행:
```powershell
<md2hwp폴더>\.venv\Scripts\python.exe -m md2hwp convert ...
```

### `lxml` 오류
```powershell
<md2hwp폴더>\.venv\Scripts\pip.exe install lxml
```

### 번호가 이상하게 나올 때
`--numbering official` 또는 `--numbering academic`을 명시적으로 지정.

### 한글이 깨질 때
MD 파일 인코딩이 UTF-8인지 확인. BOM 없는 UTF-8 권장.

---

## 관련 스킬

- **`hwpx` 스킬**: 기존 HWPX 파일을 XML 수준에서 정밀 편집, 또는 HWPX 내용 읽기 시 사용.
  - MD → HWPX **변환**은 `md2hwp` 스킬
  - 변환 결과물의 **세부 서식 수정**은 `hwpx` 스킬
