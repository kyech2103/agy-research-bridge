# AGY Research Bridge for Gemini (`deep-research-web`)

> **Stdlib-only, 3-Phase Forced-Depth Web Research & Architectural Reasoning Bridge for Antigravity (AGY) and Claude Code**
>
> 코딩 에이전트(Antigravity · Claude Code)의 토큰과 컨텍스트를 절약하기 위해, **최신 공식 스펙(뼈) + 실제 개발자 장애·GitHub 이슈(살) + 강제 Round 2 반례 검증**을 **본인 계정의 Gemini Spark Gmail 모니터(+ 임시보관함 IMAP)**에 위임하고 **80%+ 압축 요약**만 자동 회수하는 브리지입니다.
>
> **쿠키 추출·웹 역공학·API 키 없이**, Gmail 임시보관함을 메시지 큐로 삼아 **Gemini 공식 기능만으로** 딥리서치를 위임합니다.

---

## 왜 만들었나요?

코딩 에이전트(Claude Code, Antigravity)에게 직접 웹 검색 15~20회와 원문 열람을 시키면 **60k~150k+ 토큰**이 순식간에 소모되고 메인 컨텍스트가 오염됩니다.
이 브리지는 Gemini 앱의 공식 기능인 **Gemini Spark Gmail 모니터**와 Gmail 표준 프로토콜(**SMTP/IMAP**)을 조합해 다음을 구현합니다. Gemini API를 대체하는 도구가 아니며, 본인 Gemini 구독의 사용 한도와 Google 약관이 그대로 적용됩니다:

- **외부 의존성 0개**: Python 표준 라이브러리(`smtplib`, `imaplib`, `email`)만 사용하며, 별도 API 키나 외부 패키지가 필요 없습니다.
- **에이전트 대기 토큰 0**: 백그라운드 Python 프로세스가 20초 간격으로 IMAP 임시보관함만 확인하므로 대기 중 LLM 호출이 전혀 없습니다.
- **컨텍스트 ~80% 절감**: 20k~32k자 전문 보고서를 로컬에 저장하고, 에이전트에게는 **`TIMING` + `3줄 핵심 결론` + `출처 충돌·벤더 주장 분리` + `1차 출처 URL` + `검증 메타데이터(AUDIT_*)` + 생략 섹션 줄 범위**만 전달합니다.
- **자동 모드 분기 (`research` vs `reason`)**:
  - **`research` (3-Phase 강제 심층 조사)**: 다축 병렬 수집(공식·실전·반대관점) → 결손 감사 → 강제 Round 2 표적 검증(유효 조회 12~22회, 차단 URL 1:1 대체).
  - **`reason` (4-Phase 강제 설계·추론)**: 정밀 근거 확보 → 상호 배타적 대안 3개 비교 → 강제 Red-Team 반례 공격 3건 + Round 2 원문 반증으로 채택안 수정.
- **5단계 엄격 출처 분리**: `[공식스펙]` · `[벤더주장]` · `[실전/합의]` · `[실전/개별사례]` · `[추론]`을 분리해 제조사 홍보 블로그가 공식 스펙으로 둔갑하는 것을 차단합니다.
- **Gmail 자동링크 `http://` 오염 정밀 복원**: Gmail 초안 직렬화 시 도메인·와일드카드(`*.example.com`)·CIDR(`127.0.0.0/8`) 앞에 임의 부착되는 `http://`를 원상 복구하면서 `http://localhost:3000` 같은 정상 포트 URL은 보존합니다.

### 다른 방식과의 차이

코딩 에이전트의 작업을 Gemini에 넘기는 도구는 이미 많습니다. 대부분은 Gemini CLI·API를 호출하거나, Gemini 웹의 브라우저 쿠키·내부 프로토콜을 이용합니다. 이 프로젝트는 다른 경로를 택했습니다.

| 항목 | 웹 쿠키·역공학 방식 | Gemini CLI·API 방식 | 이 프로젝트 |
| :--- | :--- | :--- | :--- |
| 연결 방식 | 브라우저 쿠키, 비공식 내부 프로토콜, 헤드리스 브라우저 | 공식 CLI·API | Gemini Spark Gmail 모니터 + Gmail SMTP/IMAP (공식 기능) |
| 깨지는 지점 | 쿠키 만료, Google 내부 변경 | 쿼터·요금 정책 | 앱 비밀번호, Spark 기능 변경 |
| 약관 측면 | 비공식 접근이라 계정 제재 위험이 큼 | 해당 서비스 약관 적용 | 공식 기능만 쓰지만 Google 약관은 그대로 적용 ([안내](#이용-조건-및-약관-안내-2026-12-04-기준)) |
| 의존성 | Node·Playwright 등 | CLI·SDK 설치 | Python 표준 라이브러리만 |
| 응답 속도 | 수 초~수십 초 | 수 초~수십 초 | **비동기 3~6분** (딥리서치·설계 검토 전용) |

---

## 아키텍처 흐름

![AGY Research Bridge Architecture (KR)](docs/architecture-diagram-ko.jpg)

> 🌐 **English Diagram:** [docs/architecture-diagram.jpg](docs/architecture-diagram.jpg)

<details>
<summary>텍스트/Mermaid 다이어그램으로 보기</summary>

```mermaid
flowchart LR
    A["Antigravity / Claude Code<br/>(/deep-research-web)"] -->|"1. 모드 자동 분기<br/>(research / reason)"| B["web_research.py send<br/>(SMTP + 3분 쿨다운 + 파일락)"]
    B -->|"2. 트리거 메일<br/>[AGY-RESEARCH] to:+research"| C["Gmail Inbox"]
    C -->|"3. Gmail 모니터 자동 실행"| D["Gemini Spark Gmail Monitor<br/>(Phase 1 → 갭 감사 → Round 2 반증)"]
    D -->|"4. 임시보관함 저장 전용<br/>[AGY-REPORT] (발송 금지)"| E["Gmail Drafts"]
    E -->|"5. IMAP 폴링(토큰 0)<br/>MIME 정제 + TIMING 계측"| F["web_research.py fetch"]
    F -->|"6. 전문 저장 + 80% 압축 요약<br/>(AUDIT_* + OMITTED_SECTIONS)"| A
```

</details>

---

## 실측 벤치마크 (Google AI Pro 5시간 한도 기준)

실제 4회 연속 풀파워 블라인드 테스트 기준 실측치입니다:

| 모드 | 평균 소요 시간 (`TIMING`) | 유효 검색·열람 (`AUDIT_COUNTS`) | 전문 → 요약 압축률 | 5시간 한도 소비 (회당) | 5시간 창 연속 실행 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`research --depth deep`** | **5~6분** | **19~22회** (2라운드) | **81.4% 절감** (`25.7k → 4.8k`) | **~24%** | **최대 4회** (4회 합계 ~95%) |
| **`reason --depth deep`** | **4~5분** | **13회** (대안 3 + Red-Team 3) | **80.5% 절감** (`23.5k → 4.6k`) | **~24%** | **최대 4회** |
| **`--depth standard`** | **2~3분** | **6~10회** (1라운드) | **~78% 절감** | **~24%** | 빠른 교차검증용 |

---

## 폴더 구조

```text
agy-research-bridge/
├── README.md
├── LICENSE
├── .gitignore
├── .env.example                                   # Gmail 앱 비밀번호 설정 템플릿
├── scripts/
│   ├── web_research.py                            # Zero-dependency SMTP/IMAP 브리지 본체
│   ├── install.ps1                                # Windows 원클릭 설치 스크립트
│   └── install.sh                                 # macOS / Linux 원클릭 설치 스크립트
├── prompts/
│   └── gemini_scheduled_action_prompt.md          # Gemini Spark 작업에 붙여넣을 프롬프트
├── skills/
│   ├── antigravity/deep-research-web/SKILL.md     # Antigravity(AGY)용 스킬
│   └── claude-code/deep-research-web/SKILL.md     # Claude Code용 스킬
├── tests/
│   └── test_web_research.py                       # 정제·요약·TIMING·감사메타 단위 테스트
└── docs/
    ├── architecture-diagram-ko.jpg                # 전체 아키텍처 다이어그램 (한글)
    ├── architecture-diagram.jpg                   # 전체 아키텍처 다이어그램 (영문)
    ├── SETUP_GUIDE.md                             # 처음부터 끝까지 단계별 설치 가이드
    └── ARCHITECTURE.md                            # 설계 원리, MIME 버그 원인, 캘리브레이션 기록
```

---

## 빠른 시작 (Quick Start)

상세한 단계별 스크린샷 기준 안내는 [docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md)를 참고하세요.

### 1) 로컬 설치 (Python 3.10+ 필요, 외부 패키지 불필요)

**Windows (PowerShell):**
```powershell
.\scripts\install.ps1 -Target all        # antigravity | claude | all
```

**macOS / Linux:**
```bash
chmod +x ./scripts/install.sh
./scripts/install.sh --target all        # antigravity | claude | all
```

### 2) `.env` 설정

`~/.agy_research/.env` 파일을 열어 본인 Gmail과 [Google 앱 비밀번호(16자리)](https://myaccount.google.com/apppasswords)를 입력합니다:

```dotenv
GMAIL_USER=your-email@gmail.com
GMAIL_TRIGGER_TO=your-email+research@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
RESULT_BACKEND=gmail_draft
DAILY_LIMIT=20
COOLDOWN_MINUTES=3
MAX_WAIT_SECONDS=1200
```

### 3) Gemini Spark 작업 + Gmail 모니터 등록

1. [gemini.google.com/scheduled](https://gemini.google.com/scheduled)에서 새 작업을 만듭니다([공식 도움말](https://support.google.com/gemini/answer/17094710)). 화면 이름과 위치는 Google 업데이트에 따라 바뀔 수 있습니다.
2. **일정(Gmail 모니터)**: `to:your-email+research@gmail.com` 이메일 수신 시 (조건: 제목에 `[AGY-RESEARCH]` 포함).
3. **계획(프롬프트)**: [prompts/gemini_scheduled_action_prompt.md](prompts/gemini_scheduled_action_prompt.md) 전문을 그대로 붙여넣고 저장합니다.

### 4) 연결 및 테스트 확인

```bash
python -I tests/test_web_research.py
python ~/.agy_research/web_research.py status
```

`GMAIL_IMAP: OK`가 표시되면 준비 완료입니다. 이제 Antigravity 또는 Claude Code에서 `/deep-research-web <질문>`으로 바로 호출할 수 있습니다.

---

## 보안 및 주의사항

- **절대 비밀정보 전송 금지**: `.env`, API 키, 비밀번호, 사내 비공개 도메인·개인정보는 질문에 넣지 말고 일반화합니다(`SKILL.md`에 강제 규칙 내장).
- **발송 차단(Draft Only)**: 제미나이 예약 프롬프트는 외부 이메일 발송(`Send`)과 원격 셸 실행을 금지하고, 오직 본인 Gmail **임시보관함 초안 저장**만 수행하도록 제한되어 있습니다.
- **남발 방지**: 로컬에서 일일 상한(`DAILY_LIMIT=20`), 3분 쿨다운(`COOLDOWN_MINUTES=3`), 동시 발송 파일 락(`.send.lock`)을 자동 강제하며, 쿨다운 중 재호출 시 직전 `LAST_REQUEST_ID`를 안내해 중복 발송을 막습니다.
- **`.env` 보호**: `.gitignore`가 `.env`, `usage.json`, `reports/`, `_handoff/`를 차단합니다. 개인 보고서나 앱 비밀번호를 절대 커밋하지 마세요.

---

## 이용 조건 및 약관 안내 (2026-12-04 기준)

사용 전에 아래 조건을 직접 확인하세요. 약관과 기능은 바뀔 수 있으므로 최종 판단은 Google 원문을 기준으로 하세요.

- **Gemini Spark 이용 조건** ([도움말](https://support.google.com/gemini/answer/17094710)): 만 18세 이상, **개인 Google 계정** 전용입니다(회사·학교 계정 불가). EEA·영국·스위스·나이지리아에서는 사용할 수 없습니다. Gmail 모니터는 **Google AI Pro 또는 Ultra** 구독이 필요하고, 연산량 기반 사용 한도가 적용됩니다. 지역·언어별 Pro 제공 범위는 출처마다 설명이 달라 확인되지 않았으니 본인 계정에서 직접 확인하세요.
- **앱 비밀번호** ([도움말](https://support.google.com/accounts/answer/185833)): 2단계 인증이 켜진 계정에서만 쓸 수 있습니다. Google은 앱 비밀번호를 "권장하지 않는다"고 안내하며, 고급 보호 프로그램에 가입하면 사용할 수 없습니다. 앱 비밀번호는 계정 전체 메일 권한을 가지므로 유출 시 즉시 [폐기](https://myaccount.google.com/apppasswords)하세요.
- **자동화 관련 조항** ([Google 서비스 약관](https://policies.google.com/terms)): 약관은 자동화 수단을 이용한 콘텐츠 접근과 보호 조치 우회를 금지합니다. 이 도구는 본인 메일함을 Gmail 공식 프로토콜로 읽고 Gemini 공식 트리거만 사용하도록 설계했지만, 이 해석은 Google이 확인해 준 것이 아닙니다. 낮은 빈도(기본 일 20회, 3분 쿨다운)를 유지하세요.
- **개인·비상업 용도**: 소비자용 Google 서비스는 개인·비상업 목적을 전제로 합니다. 계정 공유, 다른 사람 대신 요청 처리, 재판매, 사용 한도 우회 용도로 쓰지 마세요.
- **정책 변경 예정**: [생성형 AI 금지 사용 정책](https://policies.google.com/terms/generative-ai/use-policy)은 2027-01-05에 개정될 예정입니다. 개정 후 다시 확인하세요.

## 면책 (Disclaimer)

- 이 프로젝트는 Google과 무관한 비공식 개인 프로젝트이며, Google의 보증·후원을 받지 않습니다. Gemini, Gmail은 Google LLC의 상표입니다.
- 이 소프트웨어 사용으로 생기는 계정 제한 등의 결과는 사용자 책임입니다(Apache 2.0 라이선스의 무보증 조항 참조).
- Gemini 앱 활동은 Google 정책에 따라 검토될 수 있으므로 민감 정보를 질문에 넣지 마세요.

## 라이선스

[Apache License 2.0](LICENSE)
