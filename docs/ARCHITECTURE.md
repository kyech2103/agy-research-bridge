# 아키텍처 및 설계 원리 (Architecture & Calibration Notes)

이 문서는 `gemini-web-research-bridge`가 단순 프롬프트 래퍼와 다른 핵심 설계 결정과 실측 데이터를 정리합니다.

![Gemini Web Research Bridge Architecture (KR)](architecture-diagram-ko.jpg)

> 🌐 English version: [architecture-diagram.jpg](architecture-diagram.jpg)

---

## 1. 왜 "예산 캡(Ceiling-only)" 프롬프트는 얕은 결과를 만드는가?

초기 설계에서 *"예산 캡: 5시간 한도 내 최소 2회 보장 / 최대 24회 이내"* 같은 억제형 표현을 사용했을 때, 실제 제미나이 실행 로그를 분석해 보니 모델이 **6~8회 조회 후 1라운드 만에 조기 종료**하는 **조기 만족 편향(Premature Satisfaction Bias)**이 반복적으로 발생했습니다.

### 해결: 3-Phase 강제 게이트 + `AUDIT_*` 영수증(Forcing Function)

1. **상한만 두지 않고 하한(Hard Floor)과 분리 단계(Phase Gate)를 강제**:
   - `research / deep`: Phase 1 다축 병렬 탐색(최소 검색 4 + 원문 열람 5페이지) → 중간 결손 감사 → Phase 2 강제 Round 2 표적 검증(최소 추가 검색 2 + 열람 3페이지, **유효 합계 12~22회**).
   - `reason / deep`: Phase 1 정밀 근거 확보(최소 5회) → Phase 2 상호 배타적 대안 최소 3개 전개 → Phase 3 강제 Red-Team 반례 공격 3건 + Round 2 원문 반증(**유효 합계 8~16회**).
2. **차단 URL 1:1 대체 규칙**:
   - 403/로그인벽/봇차단으로 열리지 않은 URL은 조회 횟수에 미산입하고 GitHub Issues·공식 문서 등 접근 가능한 1차 출처로 즉시 1:1 대체 열람하도록 강제합니다.
3. **자기 강제 영수증 (`## 검증 메타데이터`)**:
   - 보고서 말미에 `AUDIT_COUNTS`, `AUDIT_R2_VERIFIED`, `AUDIT_UNVERIFIED_DROPPED` 3줄을 필수 출력하도록 요구합니다. 모델이 Round 2를 건너뛰고 싶어도 구체적 검증·수정 항목을 채워야 하므로 자연스럽게 2라운드가 실행되며, 호출 측(`web_research.py`)에서도 요약 헤더에서 즉시 깊이를 계측할 수 있습니다.
4. **단일 진실 소스(SSOT)**:
   - 상세 실행 엔진 규칙은 **제미나이 예약 프롬프트** 한 곳에만 두고, `web_research.py`가 보내는 메일 본문에는 헤더(`REQUEST_ID`, `AS_OF_DATE`, `RESEARCH_MODE`, `RESEARCH_DEPTH`, `MIN_LOOKUPS`)와 충돌 없는 **4줄 실행 앵커**만 첨부합니다.

---

## 2. 5단계 출처 엄격 분류 체계

단순 `[공식]` / `[커뮤니티]` 2분법에서는 제조사 홍보 블로그나 보도자료가 `[공식]`으로 과대 표기되는 문제가 잦았습니다. 이를 5단계로 세분화했습니다:

| 태그 | 엄격 기준 |
| :--- | :--- |
| **`[공식스펙]`** | 직접 열람한 공식 기술 문서·API 레퍼런스·릴리스 노트·공식 코드/메인테이너 답변 원문에 그대로 명시된 내용 |
| **`[벤더주장]`** | 제조사 홍보 블로그·마케팅 페이지·보도자료·언론 기사 등 독립 검증 없는 자사 주장 (`[공식스펙]` 표기 금지) |
| **`[실전/합의]`** | 독립된 2곳 이상의 GitHub 이슈/PR·오픈소스 레포·개발자 커뮤니티에서 반복 검증된 해법·현상 |
| **`[실전/개별사례]`** | 단일 블로그·포럼 댓글·개인 후기 |
| **`[추론]`** | 위 1차 근거들을 조합해 도출한 분석·권장 (근거 명시 필수) |

---

## 3. Gmail Draft MIME의 `http://` 자동링크 오염 원인과 정밀 수정

### 발견된 버그
Gmail 임시보관함으로 회수한 마크다운 보고서에서 `api.example.com`, `*.hcaptcha.com`, `127.0.0.0/8` 같은 스킴 없는 텍스트가 `http://api.example.com`, `*.http://hcaptcha.com`, `http://127.0.0.0/8`로 깨지는 현상이 100% 재현되었습니다.

### 원본 RFC822 MIME 분석 결과
제미나이가 생성한 Gmail Draft의 `text/html` 원본을 확인한 결과, Gmail은 스킴이 없는 도메인·경로·CIDR을 자동 링크화하면서 다음과 같이 **합성 `http://`를 붙인 리다이렉트 URL**로 변환합니다:
```text
`https://www.google.com/url?q=http://api.example.com&amp;source=gmail&amp;ust=...&amp;sa=E`
`https://www.google.com/url?q=http://127.0.0.0/8%60&amp;source=gmail&amp;ust=...&amp;sa=E`
```
반면 원래 `https://` 링크였던 URL은 `q=https://...`로 보존됩니다.

### 정밀 복원 로직 (`_strip_gmail_synthetic_http`)
`web_research.py`의 `_clean_draft_body()`는 `google.com/url?q=`를 해제할 때:
- `q`가 `https://`로 시작하면 그대로 유지
- `q`가 `http://`로 시작할 때 **명시적 `:port`(예: `http://proxy.internal:8080`, `http://localhost:3000`) 또는 `localhost`인 경우만 `http://`를 보존**하고, 그 외 Gmail이 임의 부착한 합성 `http://`만 정밀 제거합니다.

---

## 4. 실측 캘리브레이션 결과 (Google AI Pro)

개선 전·후 실측 비교:

| 지표 | 개선 전 (억제형 프롬프트) | 개선 후 (`research/deep`) | 개선 후 (`reason/deep`) |
| :--- | :---: | :---: | :---: |
| **유효 조회 수** | 6~8회 (1패스 종료) | **19~22회** (2라운드) | **13회** (대안 3 + Red-Team 3) |
| **소요 시간 (`TIMING`)** | ~3분 15초 | **5분 55초 ~ 6분 03초** | **4분 14초 ~ 5분 11초** |
| **5시간 한도 소비** | ~23.7% / 회 | **~24% / 회** | **~24% / 회** |
| **5시간 창 가동 횟수** | 4회 | **4회** (4회 연속 실측 **95%**) | **4회** |
| **`http://` 도메인 오염** | 7~52건 / 보고서 | **0건** | **0건** |
| **호출 에이전트 컨텍스트 절감** | ~78% | **81.4%** | **80.5%** |

### 핵심 인사이트
- Gemini Spark 작업의 5시간 한도는 **조회 수(6회 vs 22회)보다 작업 1회 실행 자체의 고정 가중치(~24%) 영향이 훨씬 크다**는 점이 실측으로 확인되었습니다.
- 덕분에 동일한 5시간 한도(회당 ~24%, 4회 연속 ~95%)로 탐색 깊이와 Round 2 반증 검증 품질을 약 3배 끌어올릴 수 있었습니다.
- 호출 에이전트(Antigravity / Claude Code) 측면에서는 대기 중 LLM 호출이 0회(로컬 Python IMAP 폴링)이며, 요약 우선 회수(`OMITTED_SECTIONS` 줄 범위 지연 읽기)로 컨텍스트 소모를 80% 이상 절감합니다.
