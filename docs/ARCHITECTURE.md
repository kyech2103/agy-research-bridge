# 아키텍처 및 설계 원리 (Architecture & Calibration Notes — v2)

이 문서는 `agy-research-bridge` v2가 단순 프롬프트 래퍼와 다른 핵심 설계 결정과 실증 근거를 정리합니다.

![AGY Research Bridge Architecture (KR)](architecture-diagram-ko.jpg)

> 🌐 English version: [architecture-diagram.jpg](architecture-diagram.jpg)

---

## 1. 왜 v2에서 코딩·컴퓨터 전문화 + 2-Pass(`--depth ultra`)로 진화했는가?

### 실증적으로 확인된 단일 호출의 한계
1. **조기 만족 편향 (Premature Satisfaction Bias)**: 상한만 두는 억제형 프롬프트는 6~8회 조회 후 1라운드 만에 종료되는 경향이 강했습니다. → **하한(Hard Floor) + 분리 Phase Gate + `AUDIT_*` 자기 강제 영수증**으로 해결.
2. **Classifier Context Rot 및 6분 타임아웃 절벽**: 단일 호출에 30~35회 이상 과도하게 몰아넣으면 긴 컨텍스트에서 검증 누락률이 급증하고 웹 게이트웨이 6분 타임아웃에 걸립니다. → **`Soft-Deadline Circuit Breaker` (4분 경과 또는 유효 조회 24회 도달 시 즉시 Draft 저장)**로 단일 호출을 최적 구간(18~24회)에 고정.
3. **인용 환각 및 반복 요약 손실**: 스니펫만 요약하면 CLI 플래그·설정 키·버전 경계에서 환각이 발생합니다. → 모든 핵심 근거에 **`URL | QUOTE:"원문 5단어 이상 그대로 복사"`**를 강제하는 Verbatim-Quote 규칙 도입.
4. **이진 QA의 과삭제 문제**: 독립 검증자가 이진(삭제/유지) 권한을 가지면 정상 통찰까지 과도하게 삭제합니다. → Pass 2에 **삭제 권한 없는 3티어 Triage QA** (`[CONTRADICTED_WITH_QUOTE]` / `[FLAGGED_UNVERIFIED]` / `[SUPPORTED]`) 적용.

---

## 2. 원스톱 2-Pass (`--depth ultra`) 실행 흐름

`web_research.py send --depth ultra --wait 960 --approved` 실행 시 로컬 Python 프로세스가 AI 토큰 소모 없이 아래 3단계를 자동 연결합니다:

1. **Pass 1 (탐색·합성, 20~24회, <=4분)**:
   - Phase 0(환경·제약 고정) → Phase 1(공식 스펙 `뼈` + GitHub/커뮤니티 장애 `살` + Absence-First 반례 다축 탐색) → Phase 2(강제 Round 2 원문 대조) → 플랜 B(`Zero-Shared-SPOF`) + 로컬 5분 검증용 `Cheapest Kill-Test` 포함 초안 저장.
   - 회수 즉시 `*_pass1.md` 백업 생성(Pass 2 지연·실패 시 무손실 폴백 보장).
2. **로컬 Python 기계 검수 (AI 토큰 0%)**:
   - `_verify_urls_http()`: 보고서 내 고유 URL 최대 20개를 `urllib` 6스레드로 병렬 점검해 `ok` / `restricted`(401/403/405/429/5xx 일시 장애/SSL) / `dead404`(404/410)로 분류. 요청 전 및 리다이렉트 시 `socket.getaddrinfo` + `ipaddress`로 사설·루프백·링크로컬 IP(`10/8`, `172.16/12`, `192.168/16`, `169.254/16`, `::1` 등) 접근을 원천 차단(SSRF 방어).
   - `_check_canary()`: 본문 길이, 고유 URL 수, 5단어+ `QUOTE` 수, `AUDIT_COUNTS` 존재 여부를 검사해 무음 강등·누락을 자동 탐지.
3. **Pass 2 (`ultra_pass2`, Discard-All 클린 컨텍스트, 14~18회, <=4분)**:
   - Pass 1의 탐색 노이즈에서 분리된 새 호출에 **원래 질문 + 기계 검수 결과(`DEAD_404_URLS`) + Pass 1 원문**만 전달.
   - 죽은 404 URL 1:1 대체, 코드/CLI 플래그/설정 키/OS 호환성 적대 반증 및 직접 패치, 말미 `## 3티어 독립 검증 리포트 (Pass 2 Triage QA)` 추가.

---

## 3. 5단계 출처 엄격 분류 체계

| 태그 | 엄격 기준 |
| :--- | :--- |
| **`[공식스펙]`** | 직접 열람한 공식 기술 문서·API 레퍼런스·릴리스 노트·공식 코드/메인테이너 답변 원문에 그대로 명시된 내용 |
| **`[벤더주장]`** | 제조사 홍보 블로그·마케팅 페이지·보도자료·언론 기사 등 독립 검증 없는 자사 주장 (`[공식스펙]` 표기 금지) |
| **`[실전/합의]`** | 독립된 2곳 이상의 GitHub 이슈/PR·오픈소스 레포·개발자 커뮤니티에서 반복 검증된 해법·현상 |
| **`[실전/개별사례]`** | 단일 블로그·포럼 댓글·개인 후기 |
| **`[추론]`** | 위 1차 근거들을 조합해 도출한 분석·권장 (근거 명시 필수) |

---

## 4. Gmail Draft MIME의 `http://` 자동링크 오염 복원

Gmail 임시보관함 직렬화 시 스킴 없는 도메인(`api.example.com`), 와일드카드(`*.example.net`), CIDR(`127.0.0.0/8`)이 `https://www.google.com/url?q=http://...`로 강제 변환됩니다.
`web_research.py`의 `_clean_draft_body()` / `_strip_gmail_synthetic_http()`는:
- `q=https://...`는 원문 유지
- `q=http://...` 중 **명시적 `:port`(예: `http://proxy.internal:8080`, `http://localhost:3000`) 또는 `localhost`만 보존**하고 나머지 합성 `http://`는 정밀 제거합니다.

---

## 5. 컨텍스트 절감 및 지연 읽기 (`OMITTED_SECTIONS`)

호출 에이전트(Antigravity / Claude Code)의 컨텍스트 보호를 위해 `web_research.py`는 전문을 `~/.agy_research/reports/<REQUEST_ID>.md`에 저장하고, `stdout`에는 다음 결정 핵심 섹션만 출력합니다:
- `TIMING`, `CANARY`, `URL_HEALTH`, `DEAD_404_URLS`
- `3줄 핵심 결론`, `플랜 B / Kill-Test`, `3티어 독립 검증 리포트`, `미확인/충돌/벤더주장`, `1차 출처 URL`, `검증 메타데이터(AUDIT_*)`
- 생략된 본문 섹션의 정확한 줄 범위(`OMITTED_SECTIONS: ## 검증된 구현 패턴 (L95-L160) | ...`)
