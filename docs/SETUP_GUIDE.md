# 단계별 설치 및 설정 가이드 (Setup Guide — v2)

이 문서는 `agy-research-bridge` v2를 **Windows(PowerShell)** 및 **macOS/Linux(Bash)** 환경에서 설정하는 전체 절차를 안내합니다.

> [!WARNING]
> 사용 전 [README의 위험성 안내 및 이용 조건](../README.md#이용-조건-및-약관-안내-2026-12-05-기준)을 반드시 확인하고 본인 판단하에 진행하세요.

---

## 사전 준비물

- **Python 3.10 이상** (`python --version` 또는 `python3 --version` 확인, 외부 패키지 설치 불필요)
- **Google AI Pro 또는 Ultra**를 구독 중인 **개인 Google 계정** 1개 (만 18세 이상, 개인·비상업 용도)
- **Antigravity (AGY)** 및/또는 **Claude Code**

---

## Step 1. Google 16자리 앱 비밀번호 발급

SMTP 발송 및 IMAP 임시보관함 조회를 위해 일반 계정 비밀번호 대신 전용 **앱 비밀번호**를 사용합니다.

> **참고:** 2단계 인증이 필요하며, 고급 보호 프로그램 가입 계정에서는 사용할 수 없습니다. 앱 비밀번호는 메일 전체 권한을 가지므로 노출 시 즉시 [폐기](https://myaccount.google.com/apppasswords)하세요.

1. 사용할 Google 계정에 **2단계 인증(2-Step Verification)**이 켜져 있는지 확인합니다.
2. [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)로 이동합니다.
3. 앱 이름에 `research-bridge` 등을 입력하고 **만들기**를 클릭합니다.
4. 생성된 **16자리 앱 비밀번호**(`xxxx xxxx xxxx xxxx`)를 안전한 곳에 잠시 메모합니다.

---

## Step 2. 로컬 브리지 & 스킬 설치

저장소 루트에서 OS에 맞는 설치 스크립트를 실행합니다.

### Windows (PowerShell)
```powershell
.\scripts\install.ps1 -Target all        # all | antigravity | claude
```

### macOS / Linux (Bash)
```bash
chmod +x ./scripts/install.sh
./scripts/install.sh --target all        # all | antigravity | claude
```

설치 항목:
- `~/.agy_research/web_research.py` 복사
- `~/.agy_research/.env`가 없을 때만 `.env.example` 복사 (기존 `.env` 보존)
- Antigravity: `~/.gemini/config/skills/deep-research-web/SKILL.md`
- Claude Code: `~/.claude/skills/deep-research-web/SKILL.md`

---

## Step 3. `~/.agy_research/.env` 편집

```dotenv
GMAIL_USER=your-email@gmail.com
GMAIL_TRIGGER_TO=your-email+research@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
RESULT_BACKEND=gmail_draft
DAILY_LIMIT=20
COOLDOWN_MINUTES=3
MAX_WAIT_SECONDS=1200
```

> **팁 (Plus-Addressing):** `your-email+research@gmail.com`처럼 `+태그`를 쓰면 일반 메일과 리서치 트리거 메일을 깔끔하게 분리할 수 있습니다.

---

## Step 4. 연결 상태 점검

```bash
python ~/.agy_research/web_research.py status
```

`GMAIL_IMAP: OK (Drafts: [Gmail]/Drafts)`가 출력되면 정상입니다.

---

## Step 5. Gemini 예약 작업 + Gmail 모니터 등록 (**중요: 모델 바인딩**)

> [!IMPORTANT]
> `gemini.google.com/scheduled` 화면의 새 작업 생성창에는 모델 선택기가 없는 경우가 있어 하위 모델로 생성될 수 있습니다. 아래 순서대로 **`/app`에서 상위 모델(`4 Neon`)을 선택한 상태로 생성**하세요.

1. 브라우저에서 [gemini.google.com/app](https://gemini.google.com/app)에 Step 1과 동일한 계정으로 로그인합니다.
2. 입력창의 **`태스크`**(또는 채팅) 모드에서 상위 모델(**`4 Neon`**)이 선택되어 있는지 확인합니다.
3. 이 상태에서 Gmail 모니터 예약 작업을 생성합니다:
   - **트리거 조건 (보안 필수)**: `from:your-email@gmail.com to:your-email+research@gmail.com` 이메일 수신 시 (제목에 `[AGY-RESEARCH]` 포함) — `from:`을 누락하면 제3자가 트리거 주소로 메일을 보내 쿼터를 소모하거나 프롬프트 주입을 시도할 수 있습니다.
4. 생성 후 [gemini.google.com/scheduled](https://gemini.google.com/scheduled)로 이동해 해당 작업을 클릭합니다.
5. **계획(프롬프트)** 입력칸에 [../prompts/gemini_scheduled_action_prompt.md](../prompts/gemini_scheduled_action_prompt.md) 전문을 붙여넣고 **저장**합니다.
6. 페이지를 새로고침해 프롬프트가 유지되는지 확인하고, **`채팅으로 이동`**을 눌러 연결된 채팅의 모델이 **`Neon`**인지 최종 확인합니다.
7. 제미나이 설정에서 **Gmail 확장(연결된 앱)** 권한이 켜져 있는지 확인합니다.

---

## Step 6. 동작 검증

1. 오프라인 단위 테스트:
   ```bash
   python -I tests/test_web_research.py
   ```
2. Antigravity 또는 Claude Code 새 세션에서 호출:
   - **풀파워 2-Pass (`--depth ultra`)**:
     > `/deep-research-web Windows 11 + Python 3.12 환경에서 MCP 서버 stdio 파이프가 간헐적으로 행(hang) 걸리는 원인과 최신 공식 스펙·GitHub 이슈 기반 우회 아키텍처를 조사해줘.`
   - **고밀도 1-Pass (`--depth deep`)**:
     > `/deep-research-web 2026년 기준 Node.js 내장 테스트 러너(node:test)와 Vitest의 최신 스펙 변경점과 실전 함정을 비교 정리해줘.`

---

## 자주 묻는 문제 (Troubleshooting)

- **`GMAIL_IMAP: ERROR (AUTHENTICATIONFAILED)`**: 일반 비밀번호가 아닌 16자리 앱 비밀번호인지, Gmail 설정에서 IMAP이 활성화되어 있는지 확인하세요.
- **`CANARY: WARN(...)`**: 일시적인 하위 모델 응답 또는 출력 축약 가능성입니다. 연결된 채팅이 `4 Neon`인지 확인하고 필요 시 재시도하세요.
- **`STATUS: PASS2_PENDING_FALLBACK_TO_PASS1`**: Pass 1 원본은 이미 `*_pass1.md`에 보존·출력되었으며, 안내된 `PASS2_RESUME_HINT` 명령으로 Pass 2 최종본만 추가 회수할 수 있습니다.
- **`[BLOCKED] 쿨다운(3분) 중입니다`**: 중복 발송 방지 장치입니다. 동일 요청이라면 `LAST_REQUEST_ID`로 `fetch`만 실행하세요.
