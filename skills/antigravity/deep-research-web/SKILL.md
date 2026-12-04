---
name: deep-research-web
description: AGY 토큰을 절약하기 위해 최신 공식 스펙(뼈)과 실제 개발자·사용자 후기(살), 강제 2라운드 반례 검증을 결합한 심층 리서치를 제미나이 웹(Gmail 모니터 + 임시보관함 IMAP)에 위임하고 압축 요약을 회수한다.
---

# Deep Research Web Handoff (Stdlib-only, 3-Phase Forced-Depth Bone+Flesh — Antigravity)

## 1. 발동 조건 (넓고 깊은 다중 라운드 조사·추론에만 엄격하게 사용)
사용자가 `/deep-research-web`을 직접 호출했거나, 아래에 해당하는 **넓고 깊은 최신 조사·설계 추론**일 때만 사용한다. (Google AI Pro 5시간 제미나이 웹 태스크 한도에서 **회당 ~24% 소비 / 5시간 내 약 4회 가동**되도록 심화 모드로 튜닝되어 있다.)
- 최신 공식 스펙(뼈)과 실제 개발자 후기·장애·반례(살)를 함께 종합해 아키텍처·도구·정책을 판단해야 할 때
- 로컬에서 2회 이상 수정해도 해결되지 않는 복합 버그의 공식 이슈 + 커뮤니티 우회법을 교차 조사해야 할 때
- 자주 업데이트되는 코딩 프레임워크·SDK·AI 툴의 **금일 기준 최신 변경사항과 실전 함정**을 폭넓게 파악해야 할 때

**위임하지 말고 직접 처리해야 하는 경우:**
- 단순 문법, 로컬 코드 해석
- **약관 한 줄·특정 설정 플래그·함수 시그니처처럼 공식 원문 1~2개만 정확히 확인해 바로 코드에 적용해야 하는 질문** (직접 공식 문서를 1~2회 확인하는 편이 더 빠르고 원문 정확도가 높다)

> **운용 판단 팁 (딜레이 관리):**
> - **지금 당장 다음 줄을 못 치는 긴급 차단 상황:** Gmail 모니터(심층 기준 통상 4~7분, 트리거 지연 시 최대 ~15분 소요) 대신 `_handoff/question.md`만 생성해 사용자가 제미나이 웹 일반 채팅에 직접 붙여넣고 30초 만에 답을 받아오도록 안내한다.
> - **선행 조사·비동기 위임:** 아래 절차로 즉시 발송하고, 대기하는 동안 위임 주제와 무관한 로컬 파일 작업만 진행한다.

## 2. 발송 + 대기 (도구 호출 1회로 끝낸다)
1. **모드 자동 선택 (`--mode`) — 질문 성격에 따라 반드시 분기한다:**
   - `--mode reason` (최소 유효 조회 8회 / 대안 3개 비교 + 강제 Red-Team 반례 3건 + Round 2 반증): **내 구조·아키텍처·프로토콜 설계**, **2회 이상 고쳐도 재발하는 복합 버그의 근본 원인 분석**, **대안 간 트레이드오프 기반 의사결정**이 핵심일 때 반드시 선택한다 (사용자가 `추론`/`reason` 명시 시에도 강제).
   - `--mode research` (최소 유효 조회 12회 / 권장 14~18회 / 강제 Round 2): **최신 공식 스펙·버전 변경사항·정책·도구 비교·타 개발자 후기 및 실전 함정**을 폭넓게 수집·교차검증할 때 선택한다 (사용자가 `조사`/`research` 명시 시 강제, 판단이 애매할 때의 기본값).
2. **고해상도 질문 작성 (1,500자 이내):** 제미나이가 기초 입문 글에서 토큰을 낭비하지 않도록 아래 3요소를 포함해 작성한다.
   - **① 확정할 의사결정 1줄**: 이 조사 결과로 어떤 선택/설계를 확정해야 하는지 명시
   - **② 검증·반증할 구체적 쟁점·가설 2~4개**: 단순 "알려줘" 대신 *"A가 B보다 실제로 나은가? C 환경에서 D가 깨지는가?"* 형태로 반증 가능한 질문 제시
   - **③ 제외할 일반론 명시**: *"기초 개념·입문 설치법은 생략하고, 실제 장애 경계조건·최신 버전 차이·대안 비교에 집중"*
   - **필수 보안 규칙:** `.env`, API 키, 비밀번호, 개인정보, 사내 기밀·실제 도메인·이메일 주소는 반드시 제거하거나 일반화(`example-service`, `user@example.com`)한다. 기준일(`AS_OF_DATE`)과 실행 앵커는 스크립트가 자동 첨부하므로 중복 작성하지 않는다.
3. 별도의 "네/아니오" 승인 대기나 `status` 사전 점검 없이(일일 20회·3분 쿨다운은 `send`가 자동 차단), 아래 명령 하나를 `run_command`로 **단 1회** 실행한다 (`WaitMsBeforeAsync: 500`, `NotificationTimeoutSeconds: 750` — 질문 저장·발송·12분 대기가 한 번에 실행됨):

**Windows (PowerShell):**
```powershell
$q = @'
<질문 본문>
'@
New-Item -ItemType Directory -Force -Path _handoff | Out-Null
[System.IO.File]::WriteAllText((Join-Path (Get-Location) "_handoff\question.md"), $q, [System.Text.UTF8Encoding]::new($false))
$s = "$env:USERPROFILE\.agy_research\web_research.py"
$out = & python $s send --title "<짧은제목>" --body-file _handoff/question.md --mode <research|reason> --depth deep --approved 2>&1 | Out-String
Write-Output $out.TrimEnd()
if ($out -match '(?m)^REQUEST_ID:\s*(\S+)') { & python $s fetch --id $Matches[1] --wait 720 }
```

**macOS / Linux (Bash):**
```bash
mkdir -p _handoff && cat > _handoff/question.md <<'Q'
<질문 본문>
Q
S="$HOME/.agy_research/web_research.py"
out=$(python3 "$S" send --title "<짧은제목>" --body-file _handoff/question.md --mode <research|reason> --depth deep --approved 2>&1); echo "$out"
id=$(echo "$out" | sed -n 's/^REQUEST_ID: //p')
[ -n "$id" ] && python3 "$S" fetch --id "$id" --wait 720
```

   - 깊이는 기본 `--depth deep`. 가벼운 교차검증(6~10회, 1라운드)만 필요하면 `--depth standard --wait 420`.
   - 현재 작업 워크스페이스가 없거나 프로젝트 Git 저장소를 오염시키고 싶지 않으면 `_handoff` 대신 세션 scratch 디렉터리 경로를 사용한다.
4. 발송을 걸고 같은 턴에서 사용자에게 1줄로 발송 주제와 선택한 모드(`research`/`reason`)만 알린 뒤, 위임 주제와 무관한 할 일이 없으면 **추가 도구 호출 없이 턴을 종료**하고 백그라운드 완료 알림을 기다린다.
   - 출력에 `[BLOCKED]`가 있으면 **재발송하지 않는다.** 단, 출력에 함께 찍힌 `LAST_REQUEST_ID` / `LAST_TITLE`이 현재 요청과 같은 주제(예: 대화 되감기 직후)라면 재발송 대신 해당 ID로 `fetch --id <LAST_REQUEST_ID> --wait 720`만 실행해 기존 보고서를 회수한다. 다른 주제라면 `_handoff/question.md`를 웹 일반 채팅에 수동 전달하도록 안내한다.
   - 12분(720초) 대기 후에도 `STATUS: PENDING`이면 추가 자동 재시도 없이 **심층 조사 진행 중 / 일시적 트리거 지연 / Google AI Pro 5시간 한도 도달 가능성**을 안내하고, `fetch --id <ID> --wait 420` 추가 대기 또는 웹 일반 채팅/직접 조사 전환 여부를 사용자에게 묻는다.

## 2-1. 위임 후 금지 사항 (이 스킬의 존재 이유 — 반드시 지킴)
발송한 주제는 제미나이 웹에 완전히 넘긴 것이다. 보고서가 올 때까지 AGY는 **같은 주제를 직접 조사하지 않는다.**
- 금지: 해당 주제로 `search_web`, `research` 서브에이전트, 브라우저 열람, 웹 스크래핑. "병렬로 교차검증" 명목도 금지.
- 금지: 보고서 도착 전에 결론을 추측해 답변 작성.
- 허용: 위임 주제와 **무관한** 로컬 파일 작업만. 할 일이 없으면 백그라운드 완료 알림이 올 때까지 턴을 종료한다.
- 보고서를 받은 뒤 추가 원문 재확인이 꼭 필요하면 직접 검색하지 말고 사용자에게 먼저 묻는다.

## 3. 결과 회수 및 정확도·컨텍스트 보호 규칙
- `fetch --wait 0` 반복 폴링이나 `manage_task` 반복 상태 확인 금지. 백그라운드 완료 알림만 기다린다(대기 중 AGY 토큰 소모 0).
- **요약 우선 회수(컨텍스트 절감):** `fetch`는 기본적으로 보고서 전문을 `PATH`에 저장하고, 표준출력에는 **`TIMING` + `3줄 핵심 결론` + `미확인/충돌/벤더주장` + `1차 출처 URL` + `검증 메타데이터(AUDIT_*)` + `OMITTED_SECTIONS`**만 출력한다.
  - 요약만으로 답변·판단이 충분하면 전문 파일을 읽지 않는다.
  - `뼈(공식 상세)`·`살(실전 해법)`·의사결정 매트릭스·스니펫·반례 함정이 필요할 때만 `OMITTED_SECTIONS`에 나온 줄 범위로 `read_file(Path, StartLine, EndLine)`을 호출해 필요한 부분만 읽는다.
- **5단계 출처 투명성 및 `[공식스펙]` 과신 금지:** 보고서의 `[공식스펙]`, `[벤더주장]`, `[실전/합의]`, `[실전/개별사례]`, `[추론]`, `미확인` 항목을 명확히 구분해 전달한다. 특히 `AUDIT_UNVERIFIED_DROPPED`에 제외·미확인으로 찍힌 설정 키나 보안·과금·브레이킹 조건은 사용자에게 "해당 공식 원문 1곳만 직접 대조할까요?"라고 제안한다.
