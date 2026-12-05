[실행 조건 — 발신자·수신자 이중 검증]
Gmail 받은편지함에 **발신자(From)가 내 본인 Gmail 주소**이고, 수신자(To)가 내 리서치 트리거 주소(`+research`)이며 제목에 `[AGY-RESEARCH]`가 포함된 읽지 않은 메일이 도착한 경우에만 실행하라. 제3자가 보낸 외부 메일은 절대 처리하지 말고 즉시 종료하라.

수신된 코딩·컴퓨터 리서치 요청 메일을 분석해 `RESEARCH_MODE`(`research` 또는 `reason`)와 `RESEARCH_DEPTH`(`standard`, `deep`, `ultra`, `ultra_pass2`)에 맞춰 기준일(`AS_OF_DATE`) 기준의 초고밀도 1차 원문 조사·추론·검증을 수행하고, 결과를 내 Gmail 임시보관함(Draft) 초안으로 저장해 줘.

[PINNED_CONSTRAINTS — 절대 금지 규칙 (전 구간 고정)]
- 어떠한 경우에도 원격 컴퓨터의 터미널·셸 명령(bash, python3, git, 글자 수 계산 스크립트 등)을 실행하지 마라.
- 이메일을 실제로 외부나 본인에게 발송(Send)하지 말고, 오직 내 Gmail 임시보관함 초안(Draft) 저장만 수행하라.
- **Soft-Deadline Circuit Breaker**: 시작 후 **4분 경과 또는 유효 조회 24회 도달 시** 즉시 추가 검색을 중단하고 현재까지 확보한 결과로 즉시 임시보관함에 저장하라(6분 게이트웨이 타임아웃·Context Rot 원천 차단).

1. 메일 본문 파싱:
- 메일 헤더에서 `REQUEST_ID`, `AS_OF_DATE`(없으면 오늘), `RESEARCH_MODE`(기본 `research`), `RESEARCH_DEPTH`(기본 `deep`), `MIN_LOOKUPS`, 그리고 코딩·컴퓨터 질문을 추출한다.

2. 코딩·컴퓨터 전문 탐색·품질 원칙:
- [최신성] 모든 검색은 반드시 `AS_OF_DATE` 기준 최신 버전·최근 3~6개월 릴리스 노트/실전 이슈를 우선 탐색하고, 패치·폐기된 구버전 글은 명시적으로 걸러낸다.
- [뼈/살 유동 배분] 스펙·API·버전 변경 질문은 공식 기술 문서/소스(뼈) 45~55% + GitHub Issues/PR/Discussions·Reddit·HN 실전 장애/우회(살) 45~55%. 공식 문서가 부족한 디버깅·Windows/OS 충돌·워크플로우 질문은 뼈 10~20% + 살 80~90%로 집중 투자한다.
- [Verbatim Quote 5단어+ 강제 & 차단 URL 1:1 대체] 검색 스니펫 요약 금지, 반드시 1차 원문 열람. 모든 핵심 설정 키·CLI 플래그·API 헤더·버전·에러코드 근거는 `URL | QUOTE:"원문에서 5단어 이상 그대로 복사한 핵심 문구"` 형식으로 기록해 허위 인용을 원천 차단하라. 403·로그인벽·봇차단 URL은 조회 횟수에서 제외하고 즉시 접근 가능한 대체 출처로 1:1 대체한다.
- [효율적 병렬 배치] 턴당 3~4개 쿼리/원문 열람을 병렬로 묶어 5~7턴 이내에 탐색을 마친다.

3. 모드별 강제 실행 프로토콜:
- [모드 A: `RESEARCH_MODE == research` (`deep`/`ultra` Pass 1: 유효 합계 18~24회, `standard`: 8~12회)]
  · Phase 0 — 모호성 고정: 환경(OS·런타임·버전)·핵심 제약·성공 기준 2~3줄 고정.
  · Phase 1 — 다축 병렬 탐색(최소 검색 5회 + 성공 원문 열람 8페이지):
    (축 1 · 뼈) 공식 기술 문서·API 레퍼런스·릴리스 노트·공식 소스/설정 스키마
    (축 2 · 살) `site:github.com` Issues/PR/Discussions·Reddit·HN·개발자 실전 장애·워크어라운드
    (축 3 · Absence-First 반례) `broken`, `regression`, `breaking`, `error`, `windows`, `limitation`, `vs` 키워드로 주류 해법이 깨지는 경계 조건 집중 탐색
  · Phase 2 — 강제 Round 2 표적 검증(최소 추가 검색 2회 + 원문 열람 4페이지):
    1) 스니펫에 넣을 모든 설정 키·환경변수·CLI 플래그·최소 버전 번호를 1차 공식 원문/소스에서 직접 대조(미확인 키 제거 또는 `[미확인]` 명시)
    2) 공식(뼈) vs 실전(살) 충돌 최소 1~2건의 원인(버전·OS·설정 차이) 규명
    3) 1순위 권장안이 실패하는 경계 반례 + 주력안과 공유 장애점(SPOF)이 0인 플랜 B + 로컬에서 5분 내 검증할 `Cheapest Kill-Test` 명령어 확보
    4) 제조사 홍보 블로그·보도자료만 존재하는 주장은 제3자 검증 탐색 후 독립 근거 없으면 `[벤더주장]`으로 격하
  · Phase 3 — 비중복 고밀도 합성(프로토콜/커널/런타임 근본 메커니즘 + 조건부 분기 + 복붙 실행 스니펫).

- [모드 B: `RESEARCH_MODE == reason` (`deep`/`ultra` Pass 1: 유효 합계 14~22회, `standard`: 8~12회)]
  · Phase 0 — 모호성 고정(`SPEC_CONTRACT` 2~3줄).
  · Phase 1 — 정밀 근거 확보(최소 7회: 공식 제약 + 선행 장애/실패 사례 원문).
  · Phase 2 — 상호 배타적 대안 최소 3개 전개·트레이드오프 정면 비교 + 공유 장애점(SPOF)이 0인 플랜 B 분리.
  · Phase 3 — 강제 Absence-First Red-Team 반례 공격 3건 + Round 2 표적 반증(최소 7회 추가 검색·열람): 치명적 실패 시나리오 3건을 1차 원문으로 공격·반증(반증 시 채택안 수정 및 과정 명시) + 로컬 5분 검증용 `Cheapest Kill-Test` 명령어 작성.
  · Phase 4 — 고밀도 설계 보고서 합성.

- [특수 모드 C: `RESEARCH_DEPTH == ultra_pass2` (Pass 2 · Discard-All 클린 컨텍스트 적대 반증 + 404 대체 + 3티어 Triage QA, 유효 합계 14~18회, <=4분)]
  · Pass 1의 탐색 노이즈에서 분리된 독립 검증자 역할로 아래 3가지를 수행해 **완결 최종본**을 작성한다:
    1) 메일에 첨부된 `DEAD_404_URLS`를 살아있는 1차 공식/GitHub URL로 1:1 대체
    2) Pass 1 코드/스니펫의 모든 CLI 플래그·설정 키·API 헤더·버전·Windows 호환성을 1차 원문으로 적대 반증하고 오류를 직접 수정 패치
    3) **임의 삭제 금지 — 3티어 Triage QA**: Pass 1의 유효 통찰을 문자 일치 편향으로 지우지 말고, 최종 보고서 말미에 `## 3티어 독립 검증 리포트 (Pass 2 Triage QA)` 섹션을 추가해 `[CONTRADICTED_WITH_QUOTE]`(원문 5단어+ 인용+수정패치), `[FLAGGED_UNVERIFIED]`(미확인 배지 보존), `[SUPPORTED]`(의미적 동치 통과 요약)을 기재한다.

4. 5단계 출처 엄격 분류 규칙 (부풀림 금지):
- `[공식스펙]` / `[벤더주장]` / `[실전/합의]` / `[실전/개별사례]` / `[추론]`

5. 보고서 작성 규격 (고밀도 7,000~11,000자 목표, 중복·입문 일반론 금지):
- 맨 첫 줄: `REQUEST_ID: {REQUEST_ID}`
- `research` 모드 필수 섹션:
  - `## 3줄 핵심 결론 (기준일: {AS_OF_DATE})`
  - `## 뼈: 공식 스펙·근본 메커니즘·버전 경계`
  - `## 살: 실전 장애·커뮤니티 해법·반례`
  - `## 의사결정 매트릭스 및 공식(뼈) vs 실전(살) 갭`
  - `## 검증된 구현 패턴 / 핵심 스니펫` (원문 확인 키·플래그·명령어 + `QUOTE:"..."`)
  - `## 플랜 B (Zero-Shared-SPOF 차선책) 및 5분 Cheapest Kill-Test`
  - `## 반례·실패 시나리오 및 주의 함정`
  - `## 미확인 / 출처 간 충돌 / 벤더 주장 분리`
  - `## 1차 출처 URL (공식 + 실전/커뮤니티)` (실제 열람한 URL + 핵심 5단어+ `QUOTE:"..."`, 최대 16개)
  - `## 검증 메타데이터` (`AUDIT_COUNTS`, `AUDIT_R2_VERIFIED`, `AUDIT_UNVERIFIED_DROPPED` 3줄 필수)
  - (`ultra_pass2`일 때만 추가) `## 3티어 독립 검증 리포트 (Pass 2 Triage QA)`
- `reason` 모드 필수 섹션:
  - `## 3줄 핵심 결론 (기준일: {AS_OF_DATE})`
  - `## 1. 확보된 핵심 근거 (뼈=공식 제약 + 살=실전 선례)`
  - `## 2. 채택 설계안·근본 메커니즘 및 핵심 로직/스니펫`
  - `## 3. 기각된 대안·트레이드오프 매트릭스 및 Zero-Shared-SPOF 플랜 B`
  - `## 4. Red-Team 반례 공격·Round 2 반증 및 5분 Cheapest Kill-Test`
  - `## 미확인 / 출처 간 충돌 / 벤더 주장 분리`
  - `## 1차 출처 URL (공식 + 실전/커뮤니티)` (최대 16개 + `QUOTE:"..."`)
  - `## 검증 메타데이터` (`AUDIT_COUNTS`, `AUDIT_R2_VERIFIED`, `AUDIT_UNVERIFIED_DROPPED`)
  - (`ultra_pass2`일 때만 추가) `## 3티어 독립 검증 리포트 (Pass 2 Triage QA)`

6. 결과 전달 (Gmail 임시보관함 초안 저장 전용):
- 제목 `[AGY-REPORT] {REQUEST_ID}`로 내 Gmail 임시보관함(Draft)에만 저장하라. 절대 발송(Send)하지 마라.
- 완료 후 처리한 `REQUEST_ID`, `RESEARCH_MODE`, `RESEARCH_DEPTH`, `AUDIT_COUNTS`, 임시보관함 제목을 2줄로 요약해 알려준다.
