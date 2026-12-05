# AGY Research Bridge for Gemini v2 (`deep-research-web`)

**무엇을 하나요?**
1. Claude Code·Antigravity에서 코딩·개발 관련 조사가 필요할 때, 질문을 내 Gmail로 보내 Gemini(Gmail 모니터 예약 작업)가 웹을 조사하게 합니다.
2. Gemini가 임시보관함에 남긴 보고서를 IMAP으로 가져와 출처 링크가 살아 있는지 자동으로 확인하고, 전문은 로컬에 저장합니다.
3. Claude에는 핵심 요약만 돌아와 토큰을 아낍니다. Python 표준 라이브러리만 쓰고, 1회 4~12분 걸립니다.

> [!CAUTION]
> **사용 전 위험성 및 책임 안내 (본인 판단하에 사용하세요)**
> - 이 프로젝트는 Google과 무관한 **비공식 개인 프로젝트**입니다. Gmail 앱 비밀번호(메일 전체 권한)와 Gemini 웹 Gmail 모니터 기능을 조합하므로, Google의 약관·정책 해석 변경 또는 자동화 탐지에 따라 **계정 일시 제한·기능 비활성화·예고 없는 동작 중단 위험**이 존재합니다.
> - **개인·비상업·저빈도 용도**로만 사용하고, 계정 공유·타인 대행·재판매·한도 우회 용도로 쓰지 마세요. 민감 정보·API 키·사내 기밀은 질문에 절대 넣지 마세요. **사용 여부와 그에 따른 모든 결과는 사용자 본인의 판단과 책임입니다.** (상세: [이용 조건 및 약관 안내](#이용-조건-및-약관-안내-2026-12-05-기준))

### 조사 결과에 들어가는 것

- 공식 문서 근거와 GitHub·커뮤니티의 실제 장애 사례
- 출처 원문을 5단어 이상 그대로 옮긴 인용 (지어낸 근거 방지)
- 주력안이 실패해도 쓸 수 있는 독립 차선책(Plan B)과, 5분 안에 직접 확인해 볼 수 있는 검증 명령
- `--depth ultra`를 쓰면 1차 보고서의 죽은 링크와 오류를 2차 조사에서 다시 반박·보완

### 아래 문서에 나오는 용어

| 용어 | 뜻 |
| :--- | :--- |
| 뼈 / 살 | 공식 스펙·문서 / 현장 장애 사례 |
| Pass 1 / Pass 2 | 1차 조사 / 1차 결과를 새 맥락에서 다시 검증하는 2차 조사 (`--depth ultra`) |
| Discard-All | 앞 단계의 대화 맥락을 버리고 핵심 근거만으로 새로 다시 쓰기 |
| Zero-Shared-SPOF 플랜 B | 주력안과 같은 약점(단일 장애점)을 공유하지 않는 차선책 |
| Cheapest Kill-Test | 주력안이 틀렸는지 가장 싸게(5분 내) 확인하는 명령 |
| CANARY / URL_HEALTH | 결과가 비정상적으로 짧거나 근거가 없는지 보는 로컬 검사 / 링크 404 점검 |
| `4 Neon` | Gemini 예약 작업에서 선택하는 모델 이름 |

---

## v2에서 무엇이 달라졌나요?

v1은 주제를 가리지 않는 1회 조사 도구였습니다. v2는 **코딩·개발 조사에 집중**하고, v1을 쓰면서 겪은 문제(한 번에 너무 많이 조사시키면 검증이 빠지고 시간 초과가 나는 문제 등)를 고쳤습니다. 자세한 내용은 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)에 있습니다.

- **2단계 조사 (`--depth ultra`)**
  - 1차 조사: 공식 문서와 실제 장애 사례를 20~24번 찾아봅니다. 4분이 지나거나 24번을 채우면 바로 결과를 저장합니다.
  - 로컬 점검: 내 컴퓨터의 Python이 1차 결과의 링크를 6개씩 동시에 열어 404를 찾고, 결과가 비정상적으로 짧거나 근거가 없는지 봅니다. AI 사용량은 들지 않습니다.
  - 2차 조사: 1차 대화를 버리고 새로 시작해 14~18번 더 찾아봅니다. 죽은 링크를 대체하고, 코드·CLI 옵션·설정 이름·OS 호환성이 맞는지 반박해 보고, 주장마다 근거 있음 / 확인 필요 / 근거와 모순을 표시합니다. 확인되지 않은 내용도 지우지 않고 표시만 합니다.
  - 2차 조사가 늦어지거나 실패하면 1차 결과(`*_pass1.md`)를 그대로 돌려줍니다.
- **1단계 조사 (`--depth deep`)**: 18~24번 찾아보고, 출처 원문 인용, 같은 약점이 없는 차선책, 5분 안에 직접 돌려 볼 수 있는 검증 명령을 반드시 넣게 합니다.
- **자동 점검 결과 출력**: `fetch`나 `send --wait`가 끝나면 `CANARY`(결과가 부실한지)와 `URL_HEALTH`(링크 점검: 확인 수, 정상, 접근 제한, 404)를 함께 보여 줍니다.
- **외부 패키지 없음**: Python 표준 라이브러리(`smtplib`, `imaplib`, `urllib`, `concurrent.futures`)만 씁니다.

---

## 다른 방식과의 차이

| 항목 | 웹 쿠키·역공학 방식 | Gemini CLI·API 방식 | 이 프로젝트 (`v2`) |
| :--- | :--- | :--- | :--- |
| 연결 방식 | 브라우저 쿠키, 비공식 내부 프로토콜, 헤드리스 브라우저 | 공식 CLI·API | Gemini Gmail 모니터 + Gmail SMTP/IMAP (공식 기능) |
| 깨지는 지점 | 쿠키 만료, Google 내부 변경 | 쿼터·요금 정책 | 앱 비밀번호, Gemini 예약 작업/모델 UI 변경 |
| 약관 측면 | 비공식 접근이라 계정 제재 위험이 큼 | 해당 서비스 약관 적용 | 공식 기능만 쓰지만 Google 약관은 그대로 적용 ([안내](#이용-조건-및-약관-안내-2026-12-05-기준)) |
| 의존성 | Node·Playwright 등 | CLI·SDK 설치 | **Python 표준 라이브러리만** |
| 응답 속도 | 수 초~수십 초 | 수 초~수십 초 | **비동기 4~6분(`deep`) / 8~12분(`ultra` 2-Pass)** |

---

## 아키텍처 흐름

![AGY Research Bridge Architecture (KR)](docs/architecture-diagram-ko.jpg)

> 🌐 **English Diagram:** [docs/architecture-diagram.jpg](docs/architecture-diagram.jpg)

<details>
<summary>2단계 조사(`--depth ultra`) 흐름 다이어그램</summary>

```mermaid
flowchart LR
    A["Antigravity / Claude Code<br/>(/deep-research-web)"] -->|"1. 질문 넘김<br/>--mode, --depth 지정"| B["web_research.py send<br/>(메일 발송 · 3분 간격 · 동시 발송 잠금)"]
    B -->|"2. 조사 요청 메일<br/>[AGY-RESEARCH]"| C["Gmail 받은편지함"]
    C -->|"3. 메일이 오면 자동 실행<br/>(4 Neon · 최대 4분/24회 조사)"| D["Gemini 예약 작업<br/>(1차 조사: 공식 문서 + 장애 사례 + 원문 인용)"]
    D -->|"4. 보고서를 임시보관함에만 저장<br/>[AGY-REPORT] (메일 발송 안 함)"| E["Gmail 임시보관함"]
    E -->|"5. IMAP으로 가져오기 (AI 사용량 없음)<br/>본문 정리 + 링크 404·부실 결과 점검"| F["web_research.py<br/>(1차 결과 보관 + 죽은 링크 목록)"]
    F -->|"6. --depth ultra면 자동으로<br/>새 맥락에서 2차 조사 요청"| C
    F -->|"7. 전문은 로컬 저장, 요약만 반환<br/>(CANARY + URL_HEALTH)"| A
```

</details>

---

## 모드·깊이별 운용 가이드 (Google AI Pro 5시간 한도 기준)

> **수치 성격 구분**: 아래의 조회 횟수(`8~12회`, `18~24회`, `34~42회`)와 4분 제한은 **프롬프트로 모델에 요청하는 목표치**이며 Python 코드가 강제하는 값이 아닙니다. 반면 2단계 조사 진행, 3분 간격, 일일 상한, 링크 404 점검과 내부망 접근 차단, 부실 결과 점검은 `web_research.py`가 **코드로 강제**합니다.

| 깊이 (`--depth`) | 호출 구성 (코드 강제) | 목표 검색·열람 (프롬프트 지시) | 예상 소요 | 권장 용도 |
| :--- | :--- | :---: | :---: | :--- |
| **`ultra`** (가장 꼼꼼) | 2단계 조사 (1차 조사 → 로컬 링크·부실 점검 → 새 맥락에서 2차 반박·보완) | **34~42회** (20~24 + 14~18) | **8~12분** | 중요한 설계 결정, 복잡한 버그, 오래 쓸 라이브러리 선택 (5시간 한도 안에서 2회 이상 가능) |
| **`deep`** (기본) | 1단계 조사 (공식 문서·장애 사례 + 반례 + 차선책 + 5분 검증 명령 + 로컬 링크·부실 점검) | **18~24회** (최대 4분) | **4~6분** | 평소의 최신 스펙·장애 조사, 구조 검토 |
| **`standard`** (가벼움) | 1단계 빠른 확인 | **8~12회** | **2~4분** | 버전·옵션 정도의 간단한 확인 |

- **`--mode research`**: 최신 공식 문서·API/SDK 릴리스 노트 + GitHub Issues/PR·OS 장애·우회 방법을 찾고, 공식 설명과 실제 동작이 어디서 다른지 정리합니다.
- **`--mode reason`**: 구조·설계 결정이나 두 번 이상 재발한 버그의 원인을 분석합니다. 서로 다른 대안 3개 이상을 비교하고, 각 안을 깨뜨리는 반례 3건을 찾습니다.

---

## 폴더 구조

```text
agy-research-bridge/
├── README.md
├── LICENSE
├── .gitignore
├── .env.example                                   # Gmail 앱 비밀번호 설정 템플릿
├── scripts/
│   ├── web_research.py                            # 메일 발송·회수, 2단계 조사, 링크·부실 점검 (표준 라이브러리만)
│   ├── install.ps1                                # Windows 원클릭 설치 스크립트
│   └── install.sh                                 # macOS / Linux 원클릭 설치 스크립트
├── prompts/
│   └── gemini_scheduled_action_prompt.md          # Gemini 예약 작업에 붙여넣을 v2 코딩 특화 프롬프트
├── skills/
│   ├── antigravity/deep-research-web/SKILL.md     # Antigravity(AGY)용 v2 스킬
│   └── claude-code/deep-research-web/SKILL.md     # Claude Code용 v2 스킬
├── tests/
│   └── test_web_research.py                       # MIME 정제·요약·카나리·URL 필터·Pass 2 단위 테스트
└── docs/
    ├── architecture-diagram-ko.jpg                # 전체 아키텍처 다이어그램 (한글)
    ├── architecture-diagram.jpg                   # 전체 아키텍처 다이어그램 (영문)
    ├── SETUP_GUIDE.md                             # 단계별 설치 가이드 (4 Neon 모델 바인딩 주의사항 포함)
    └── ARCHITECTURE.md                            # v2 설계 원리 (Context Rot, Discard-All, 3-Tier QA, MIME 복원)
```

---

## 빠른 시작 (Quick Start)

상세한 단계별 안내는 [docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md)를 참고하세요.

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

### 3) Gemini 예약 작업 + Gmail 모니터 등록 (**`4 Neon` 모델 바인딩 주의**)

> [!IMPORTANT]
> `/scheduled` 페이지에서 바로 새 작업을 만들면 모델 선택기가 없어 하위 모델로 고정될 수 있습니다. **`gemini.google.com/app`의 `태스크` 탭에서 원하는 상위 모델(예: `4 Neon`)을 선택한 상태로 예약 작업을 생성**한 뒤, `/scheduled`에서 프롬프트를 편집·확인하는 것을 권장합니다.

1. [gemini.google.com/app](https://gemini.google.com/app)에서 상위 모델(`4 Neon`)을 선택한 상태로 Gmail 모니터 예약 작업을 생성합니다([공식 도움말](https://support.google.com/gemini/answer/17094710)).
2. **트리거 조건 (보안 필수)**: `from:your-email@gmail.com to:your-email+research@gmail.com` 이메일 수신 시 (제목에 `[AGY-RESEARCH]` 포함). **반드시 `from:` 본인 주소를 함께 지정**해 외부 발신자의 프롬프트 주입 및 쿼터 소모를 차단하세요.
3. **계획(프롬프트)**: [prompts/gemini_scheduled_action_prompt.md](prompts/gemini_scheduled_action_prompt.md) 전문을 붙여넣고 저장 후 새로고침해 반영을 확인합니다.

### 4) 연결 및 테스트 확인

```bash
python -I tests/test_web_research.py
python ~/.agy_research/web_research.py status
```

`GMAIL_IMAP: OK`가 표시되면 준비 완료입니다. 원스톱 2-Pass CLI 실행 예시:
```bash
python ~/.agy_research/web_research.py send \
  --title "Node test runner vs Vitest" \
  --body-file _handoff/question.md \
  --mode research --depth ultra --wait 960 --approved
```

---

## 보안 및 주의사항

- **절대 비밀정보 전송 금지**: `.env`, API 키, 비밀번호, 사내 비공개 도메인·개인정보는 질문에 넣지 말고 일반화합니다(`SKILL.md`에 강제 규칙 내장).
- **외부 트리거 차단 & SSRF 방어**: Gemini 모니터에 `from:` 본인 발신자 조건을 강제하고, 로컬 HTTP 404 검수(`_verify_urls_http`)는 사설 IP(`10/8`, `172.16/12`, `192.168/16`, `169.254/16`, `::1` 등)·내부 호스트·리다이렉트를 사전에 차단합니다.
- **발송 차단(Draft Only)**: 제미나이 예약 프롬프트는 외부 이메일 발송(`Send`)과 원격 셸 실행을 금지하고, 오직 본인 Gmail **임시보관함 초안 저장**만 수행하도록 제한되어 있습니다.
- **남발 방지**: 로컬에서 일일 상한(`DAILY_LIMIT=20`), 3분 쿨다운(`COOLDOWN_MINUTES=3`), 동시 발송 파일 락(`.send.lock`)을 자동 강제합니다.
- **`.env` 보호**: `.gitignore`가 `.env`, `usage.json`, `reports/`, `_handoff/`를 차단합니다.

---

## 이용 조건 및 약관 안내 (2026-12-05 기준)

사용 전에 아래 조건을 직접 확인하세요. 약관과 기능은 바뀔 수 있으므로 최종 판단은 Google 원문을 기준으로 하세요.

- **Gemini 예약 작업(Gmail 모니터) 이용 조건** ([도움말](https://support.google.com/gemini/answer/17094710)): 만 18세 이상 **개인 Google 계정** 전용(회사·학교 계정 불가), 일부 지역(EEA·영국·스위스·나이지리아 등) 미지원. **Google AI Pro 또는 Ultra** 구독이 필요하며 연산량 기반 5시간/주간 사용 한도가 적용됩니다.
- **앱 비밀번호** ([도움말](https://support.google.com/accounts/answer/185833)): 2단계 인증이 켜진 계정에서만 쓸 수 있으며, Google은 앱 비밀번호를 권장하지 않습니다. 메일 전체 권한을 가지므로 유출 시 즉시 [폐기](https://myaccount.google.com/apppasswords)하세요.
- **자동화 관련 조항** ([Google 서비스 약관](https://policies.google.com/terms)): 약관은 자동화 수단을 이용한 무단 접근과 보호 조치 우회를 금지합니다. 공식 프로토콜과 공식 트리거만 사용하도록 설계했으나 Google이 공식 보증한 패턴이 아니므로, 낮은 빈도와 개인 용도를 엄수하세요.
- **개인·비상업 용도**: 계정 공유, 타인 대행, 재판매, 사용 한도 우회 용도로 쓰지 마세요.
- **정책 변경 예정**: [생성형 AI 금지 사용 정책](https://policies.google.com/terms/generative-ai/use-policy)은 2027-01-05 개정 예정이므로 변경 사항을 수시로 확인하세요.

## 면책 (Disclaimer)

- 이 프로젝트는 Google과 무관한 비공식 개인 프로젝트이며, Google의 보증·후원을 받지 않습니다. Gemini, Gmail은 Google LLC의 상표입니다.
- 이 소프트웨어 사용으로 생기는 계정 제한·정지, 쿼터 소진, 데이터 오류 등 모든 결과는 전적으로 사용자 본인의 책임입니다(Apache 2.0 라이선스의 무보증 조항 참조).
- Gemini 앱 활동은 Google 정책에 따라 검토될 수 있으므로 민감 정보를 질문에 넣지 마세요.

## 라이선스

[Apache License 2.0](LICENSE)
