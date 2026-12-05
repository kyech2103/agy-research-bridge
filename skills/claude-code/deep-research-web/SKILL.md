---
name: deep-research-web
description: 코딩·컴퓨터·개발·인프라·OS/툴 작업 전용 심층 리서치 스킬. Claude Code 토큰을 절약하기 위해 최신 공식 스펙(뼈)과 GitHub/커뮤니티 실전 장애(살), Verbatim-Quote 원장, Absence-First 반증, Zero-Shared-SPOF 플랜 B, 5분 Cheapest Kill-Test, 원스톱 2-Pass 클린 반증(`--depth ultra`) 및 로컬 HTTP 404·카나리 기계 검수를 결합해 제미나이 웹(Gmail 모니터 + 임시보관함 IMAP)에 위임하고 압축 요약을 회수한다.
---

# Deep Research Web Handoff v2 (코딩·컴퓨터 특화 · 5시간 2회 풀파워 · Claude Code)

## 1. 발동 조건 (코딩·컴퓨터·시스템 엔지니어링 전용)
사용자가 `/deep-research-web`을 직접 호출했거나, 아래에 해당하는 **코딩·컴퓨터·개발·OS/툴·인프라 심층 조사·설계 추론**일 때 사용한다.
(Google AI Pro 5시간 한도 내 최소 2회 이상 가동 가능하도록 **원스톱 2-Pass 클린 반증(`--depth ultra`, 총 34~42회 조회, ~8~12분)**과 **고밀도 1-Pass(`--depth deep`, 18~24회 조회, ~4~6분)**를 지원한다.)

- 최신 공식 API/SDK/릴리스 노트(뼈)와 GitHub Issues/PR·OS/Windows 충돌·실전 워크어라운드(살)를 종합해 구현·아키텍처를 확정할 때
- 로컬에서 2회 이상 수정해도 해결되지 않는 복합 버그·환경 충돌의 공식 이슈와 검증된 우회법을 교차 조사할 때
- 빠르게 변하는 코딩 프레임워크·AI CLI·MCP·개발 도구·OS 정책의 **금일 기준 최신 변경사항·Breaking Change·실전 함정**을 폭넓게 파악해야 할 때

**위임하지 말고 직접 처리해야 하는 경우:**
- 단순 문법, 로컬 코드 해석
- 공식 원문 1~2줄(특정 함수 시그니처·옵션 1개)만 바로 확인하면 끝나는 질문

## 2. 깊이(`--depth`) 및 모드(`--mode`) 선택 기준
1. **깊이 선택 (`--depth`)**:
   - **`--depth ultra` (권장 · 5시간 2회 조건 풀파워 · 원스톱 2-Pass, ~8~12분)**: Pass 1(20~24회 뼈+살 탐색·Verbatim-Quote 원장) → 로컬 Python 자동 **HTTP 404 링크 검수 + Flash-Lite 카나리 체크** → Pass 2(`Discard-All` 클린 컨텍스트 14~18회 스니펫/CLI 플래그/버전 적대 반증 + 404 대체 + 3티어 Triage QA + 완결 최종본).
   - **`--depth deep` (고밀도 1-Pass, ~4~6분)**: 18~24회(4분 Soft-Deadline) + 5단어+ `QUOTE` 원장 + Zero-Shared-SPOF 플랜 B + 5분 `Cheapest Kill-Test` + 로컬 HTTP 404·카나리 검수.
   - **`--depth standard` (경량 교차검증, ~3~4분)**: 8~12회 1라운드 확인.
2. **모드 선택 (`--mode`)**:
   - `--mode reason`: 구조·아키텍처·프로토콜 설계, 2회 이상 재발하는 복합 버그 근본 원인 분석, 대안 3개+ 트레이드오프 의사결정
   - `--mode research`: 최신 공식 스펙·버전 변경사항·도구 비교·GitHub 장애 및 실전 함정 수집·교차검증 (기본값)

## 3. 발송 + 대기 (도구 호출 단 1회)
1. **고해상도 질문 작성 (1,500자 이내):**
   - ① 확정할 기술 의사결정 1줄 (대상 OS·런타임·버전 명시)
   - ② 검증·반증할 구체적 쟁점·가설 2~4개
   - ③ 제외할 입문 일반론 명시
   - **필수 보안 규칙:** `.env`, API 키, 비밀번호, 개인정보, 사내 기밀·실제 도메인·이메일 주소는 제거/일반화한다.
2. 아래 명령 하나를 Bash 도구 `run_in_background: true`, `timeout: 580000`으로 실행한다:

```bash
mkdir -p _handoff && cat > _handoff/question.md <<'Q'
<질문 본문>
Q
S="$HOME/.agy_research/web_research.py"
PY=$(command -v python3 || command -v python)
# 고밀도 1-Pass (--depth deep --wait 540) 또는 원스톱 2-Pass (--depth ultra --wait 540, 필요 시 PASS2_RESUME_HINT로 추가 회수)
"$PY" "$S" send --title "<짧은제목>" --body-file _handoff/question.md --mode <research|reason> --depth <ultra|deep> --wait 540 --approved
```

3. 같은 메시지에서 사용자에게 1줄로 발송 주제와 모드·깊이만 알리고, 위임 주제와 무관한 할 일이 없으면 **턴을 끝낸다.**
   - `[BLOCKED]` 출력 시 재발송 금지(동일 주제면 `LAST_REQUEST_ID`로 `fetch` 회수).
   - `STATUS: PASS2_PENDING_FALLBACK_TO_PASS1`이 출력되면 Pass 1 결과로 즉시 진행하거나, 출력된 `PASS2_RESUME_HINT` 명령으로 Pass 2 최종본을 1회 추가 회수한다.

## 3-1. 위임 후 금지 사항
보고서가 올 때까지 같은 주제를 `WebSearch`, `WebFetch`, 리서치 서브에이전트, 브라우저로 중복 조사하거나 결론을 추측하지 않는다.

## 4. 결과 회수 및 정확도·컨텍스트 보호 규칙
- 완료 시 자동으로 **로컬 HTTP 404 기계 검수(`URL_HEALTH`)**와 **Flash-Lite 카나리 체크(`CANARY`)**가 실행되며, 전문은 `~/.agy_research/reports/<REQUEST_ID>.md`에 저장되고 압축 요약만 출력된다.
- 요약만으로 부족한 스니펫·표만 `OMITTED_SECTIONS` 줄 범위로 `Read(file_path, offset, limit)`으로 부분 열람한다.
- `[공식스펙]`, `[벤더주장]`, `[실전/합의]`, `[실전/개별사례]`, `[추론]`, `[미확인]` 및 `DEAD_404_URLS`·`CANARY` 경고를 투명하게 구분해 보고한다.
