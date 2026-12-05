---
name: deep-research-web
description: 코딩·컴퓨터·개발·인프라·OS/툴 작업 전용 심층 리서치 스킬. AGY 토큰을 절약하기 위해 최신 공식 스펙(뼈)과 GitHub/커뮤니티 실전 장애(살), Verbatim-Quote 원장, Absence-First 반증, Zero-Shared-SPOF 플랜 B, 5분 Cheapest Kill-Test, 원스톱 2-Pass 클린 반증(`--depth ultra`) 및 로컬 HTTP 404·카나리 기계 검수를 결합해 제미나이 웹(Gmail 모니터 + 임시보관함 IMAP)에 위임하고 압축 요약을 회수한다.
---

# Deep Research Web Handoff v2 (코딩·컴퓨터 특화 · 5시간 2회 풀파워 · Antigravity)

## 1. 발동 조건 (코딩·컴퓨터·시스템 엔지니어링 전용)
사용자가 `/deep-research-web`을 직접 호출했거나, 아래에 해당하는 **코딩·컴퓨터·개발·OS/툴·인프라 심층 조사·설계 추론**일 때 사용한다.
(Google AI Pro 5시간 한도 내 최소 2회 이상 가동 가능하도록 **원스톱 2-Pass 클린 반증(`--depth ultra`, 총 34~42회 조회, ~8~12분)**과 **고밀도 1-Pass(`--depth deep`, 18~24회 조회, ~4~6분)**를 지원한다.)

- 최신 공식 API/SDK/릴리스 노트(뼈)와 GitHub Issues/PR·OS/Windows 충돌·실전 워크어라운드(살)를 종합해 구현·아키텍처를 확정할 때
- 로컬에서 2회 이상 수정해도 해결되지 않는 복합 버그·환경 충돌의 공식 이슈와 검증된 우회법을 교차 조사할 때
- 빠르게 변하는 코딩 프레임워크·AI CLI·MCP·개발 도구·OS 정책의 **금일 기준 최신 변경사항·Breaking Change·실전 함정**을 폭넓게 파악해야 할 때

**위임하지 말고 직접 처리해야 하는 경우:**
- 단순 문법, 로컬 코드 해석
- 공식 원문 1~2줄(특정 함수 시그니처·옵션 1개)만 바로 확인하면 끝나는 질문
- 코딩/컴퓨터가 아닌 일반 일상·비즈니스·모호한 초고난도 돌파 난제(→ 2계정 멀티에이전트 엔진 사용 권장)

> **운용 판단 팁 (딜레이 관리):**
> - **지금 당장 다음 줄을 못 치는 긴급 차단 상황:** Gmail 모니터 대기 대신 `_handoff/question.md`만 생성해 사용자가 제미나이 웹 일반 채팅에 직접 붙여넣고 즉시 답을 받아오도록 안내한다.
> - **선행 조사·비동기 위임:** 아래 절차로 즉시 발송하고, 대기하는 동안 위임 주제와 무관한 로컬 파일 작업만 진행한다.

## 2. 깊이(`--depth`) 및 모드(`--mode`) 선택 기준
1. **깊이 선택 (`--depth`)**:
   - **`--depth ultra` (권장 · 5시간 2회 조건 풀파워 · 원스톱 2-Pass, ~8~12분)**: Pass 1(20~24회 뼈+살 탐색·Verbatim-Quote 원장) → 로컬 Python 자동 **HTTP 404 링크 검수 + Flash-Lite 카나리 체크** → Pass 2(`Discard-All` 클린 컨텍스트 14~18회 스니펫/CLI 플래그/버전 적대 반증 + 404 대체 + 3티어 Triage QA + 완결 최종본). 중요한 코딩 설계·복합 버그·장기 의존성 결정에 기본 사용한다.
   - **`--depth deep` (고밀도 1-Pass, ~4~6분)**: 18~24회(4분 Soft-Deadline) + 5단어+ `QUOTE` 원장 + Zero-Shared-SPOF 플랜 B + 5분 `Cheapest Kill-Test` + 로컬 HTTP 404·카나리 검수. 빠른 중간 조사에 사용한다.
   - **`--depth standard` (경량 교차검증, ~3~4분)**: 8~12회 1라운드 확인.
2. **모드 선택 (`--mode`)**:
   - `--mode reason`: **구조·아키텍처·프로토콜 설계**, **2회 이상 고쳐도 재발하는 복합 버그의 근본 원인 분석**, **대안 3개+ 트레이드오프 의사결정**
   - `--mode research`: **최신 공식 스펙·버전 변경사항·도구 비교·GitHub 장애 및 실전 함정** 수집·교차검증 (기본값)

## 3. 발송 + 대기 (도구 호출 단 1회)
1. **고해상도 질문 작성 (1,500자 이내):**
   - **① 확정할 기술 의사결정 1줄**: 대상 OS·런타임·버전과 확정할 선택/설계 명시
   - **② 검증·반증할 구체적 쟁점·가설 2~4개**: 반증 가능한 형태(*"A가 B보다 실제로 나은가? C 환경에서 D가 깨지는가?"*)로 작성
   - **③ 제외할 입문 일반론 명시**: 기초 개념·설치법 생략, 장애 경계조건·최신 버전 차이·대안 비교 집중
   - **필수 보안 규칙:** `.env`, API 키, 비밀번호, 개인정보, 사내 기밀·실제 도메인·이메일 주소는 반드시 제거하거나 일반화(`example-service`, `user@example.com`)한다.
2. 아래 명령 하나를 `run_command`로 **단 1회** 실행한다 (`WaitMsBeforeAsync: 500`, `ultra`는 `NotificationTimeoutSeconds: 1050`, `deep`은 `750`):

**Windows (PowerShell):**
```powershell
$q = @'
<질문 본문>
'@
$dir = "_handoff" # 워크스페이스가 없거나 Git 오염 방지 시 세션 scratch 디렉터리 사용
New-Item -ItemType Directory -Force -Path $dir | Out-Null
$qf = Join-Path $dir "question.md"
[System.IO.File]::WriteAllText($qf, $q, [System.Text.UTF8Encoding]::new($false))
$s = "$env:USERPROFILE\.agy_research\web_research.py"
# 원스톱 2-Pass (ultra) 또는 고밀도 1-Pass (deep)
& python $s send --title "<짧은제목>" --body-file $qf --mode <research|reason> --depth ultra --wait 960 --approved
```

**macOS / Linux (Bash):**
```bash
mkdir -p _handoff && cat > _handoff/question.md <<'Q'
<질문 본문>
Q
S="$HOME/.agy_research/web_research.py"
python3 "$S" send --title "<짧은제목>" --body-file _handoff/question.md --mode <research|reason> --depth ultra --wait 960 --approved
```

   - 빠른 1-Pass 조사는 `--depth deep --wait 720`, 경량 교차검증은 `--depth standard --wait 420`을 사용한다.
3. 발송을 걸고 같은 턴에서 사용자에게 1줄로 발송 주제와 선택한 모드·깊이만 알린 뒤 **추가 도구 호출 없이 턴을 종료**하고 백그라운드 완료 알림을 기다린다.
   - 출력에 `[BLOCKED]`가 있으면 **재발송하지 않는다.** 동일 주제면 출력된 `LAST_REQUEST_ID`로 `fetch --id <LAST_REQUEST_ID> --wait 720`만 실행해 기존 보고서를 회수한다.
   - `STATUS: PASS2_PENDING_FALLBACK_TO_PASS1`이 출력되면 이미 회수된 Pass 1 보고서(`*_pass1.md`)로 즉시 답변하거나, `PASS2_RESUME_HINT`로 Pass 2 완료본을 추가 회수할 수 있다.

## 3-1. 위임 후 금지 사항
발송한 주제는 제미나이 웹에 완전히 넘긴 것이다. 보고서가 올 때까지 AGY는 **같은 주제를 직접 조사하지 않는다.**
- 금지: 해당 주제로 `search_web`, `research` 서브에이전트, 브라우저 열람, 웹 스크래핑.
- 금지: 보고서 도착 전에 결론을 추측해 답변 작성.
- 허용: 위임 주제와 **무관한** 로컬 파일 작업만. 할 일이 없으면 백그라운드 완료 알림이 올 때까지 턴을 종료한다.

## 4. 결과 회수 및 정확도·컨텍스트 보호 규칙
- `fetch --wait 0` 반복 폴링이나 `manage_task` 반복 상태 확인 금지(대기 중 AGY 토큰 소모 0).
- **자동 기계 검수 + 요약 우선 회수:** `web_research.py`는 완료 시 자동으로 **로컬 HTTP 404 기계 검수(`URL_HEALTH`)**와 **Flash-Lite 무음 강등 카나리 체크(`CANARY`)**를 실행하고, 전문은 `PATH`에 저장한 뒤 압축 요약(`3줄 결론` + `플랜 B / Kill-Test` + `3티어 QA` + `미확인/충돌` + `1차 URL` + `AUDIT_*` + `OMITTED_SECTIONS`)만 출력한다.
  - 세부 스니펫·표가 필요할 때만 `OMITTED_SECTIONS`에 나온 줄 범위로 `read_file(Path, StartLine, EndLine)`을 호출한다.
- **5단계 출처 투명성:** `[공식스펙]`, `[벤더주장]`, `[실전/합의]`, `[실전/개별사례]`, `[추론]`, `[미확인]` 및 `DEAD_404_URLS`·`CANARY` 경고를 투명하게 구분해 보고한다.
