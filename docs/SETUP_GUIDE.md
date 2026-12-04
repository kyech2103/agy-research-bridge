# 단계별 설치 및 설정 가이드 (Setup Guide)

이 문서는 `gemini-web-research-bridge`를 **Windows(PowerShell)** 및 **macOS/Linux(Bash)** 환경에서 처음 설정하는 전체 절차를 안내합니다.

---

## 사전 준비물

- **Python 3.10 이상** (`python --version` 또는 `python3 --version` 확인, 외부 라이브러리 설치 불필요)
- **Google AI Pro 또는 Ultra**를 구독 중인 **개인 Google 계정** 1개 (Gemini Spark Gmail 모니터용. 만 18세 이상, EEA·영국·스위스·나이지리아 미지원 — [README의 이용 조건](../README.md#이용-조건-및-약관-안내-2026-12-04-기준) 참고)
- **Antigravity (AGY)** 및/또는 **Claude Code**

---

## Step 1. Google 16자리 앱 비밀번호 발급

SMTP 발송 및 IMAP 임시보관함 조회를 위해 일반 계정 비밀번호 대신 전용 **앱 비밀번호**를 사용합니다.

> **참고:** Google은 앱 비밀번호를 "권장하지 않는다"고 안내합니다. 2단계 인증이 필요하고, 고급 보호 프로그램 가입 계정에서는 쓸 수 없습니다. 앱 비밀번호는 메일 전체 권한을 가지므로 노출되면 즉시 폐기하세요.

1. 사용할 Google 계정에 **2단계 인증(2-Step Verification)**이 켜져 있는지 확인합니다.
2. [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)로 이동합니다.
3. 앱 이름에 `research-bridge` 등을 입력하고 **만들기**를 클릭합니다.
4. 생성된 **16자리 앱 비밀번호**(`xxxx xxxx xxxx xxxx`)를 안전한 곳에 잠시 메모합니다.

---

## Step 2. 로컬 브리지 & 스킬 설치

저장소 루트에서 OS에 맞는 설치 스크립트를 실행합니다.

### Windows (PowerShell)
```powershell
# Antigravity + Claude Code 둘 다 설치 (기본값)
.\scripts\install.ps1 -Target all

# 하나만 설치하려면:
.\scripts\install.ps1 -Target antigravity
.\scripts\install.ps1 -Target claude
```

### macOS / Linux (Bash)
```bash
chmod +x ./scripts/install.sh
./scripts/install.sh --target all
# 또는 --target antigravity / --target claude
```

설치 스크립트가 수행하는 작업:
- `~/.agy_research/web_research.py` 복사
- `~/.agy_research/.env`가 아직 없을 때만 `.env.example`을 복사 (기존 `.env`는 절대 덮어쓰지 않음)
- Antigravity: `~/.gemini/config/skills/deep-research-web/SKILL.md` 설치
- Claude Code: `~/.claude/skills/deep-research-web/SKILL.md` 설치

---

## Step 3. `~/.agy_research/.env` 편집

생성된 `~/.agy_research/.env` 파일에서 아래 3개 값을 본인 계정 정보로 바꿉니다.

```dotenv
GMAIL_USER=your-email@gmail.com
GMAIL_TRIGGER_TO=your-email+research@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
RESULT_BACKEND=gmail_draft
DAILY_LIMIT=20
COOLDOWN_MINUTES=3
MAX_WAIT_SECONDS=1200
```

> **팁 (Plus-Addressing):** Gmail은 `your-email+research@gmail.com`처럼 `+태그`를 붙여도 본인 받은편지함으로 배달됩니다. 일반 메일과 리서치 트리거 메일을 완벽히 분리할 수 있어 권장됩니다.

---

## Step 4. 연결 상태 점검

터미널에서 아래 명령으로 IMAP 접속과 설정을 점검합니다.

```bash
python ~/.agy_research/web_research.py status
```

정상 출력 예시:
```text
ENV_PATH: /home/user/.agy_research/.env
GMAIL_USER: your-email@gmail.com
GMAIL_TRIGGER_TO: your-email+research@gmail.com
GMAIL_APP_PASSWORD: CONFIGURED
RESULT_BACKEND: gmail_draft
TODAY_USAGE: 0/20
COOLDOWN: READY (3분 제한)
GMAIL_IMAP: OK (Drafts: [Gmail]/Drafts)
LOCAL_REPORT_CACHE: /home/user/.agy_research/reports
```

---

## Step 5. Gemini Spark 작업 + Gmail 모니터 등록

1. 브라우저에서 [gemini.google.com/scheduled](https://gemini.google.com/scheduled)에 접속합니다(Step 1과 동일한 Google 계정). 화면 이름과 위치는 Google 업데이트에 따라 바뀔 수 있으니 [공식 도움말](https://support.google.com/gemini/answer/17094710)도 참고하세요.
2. 새 작업을 만들고 일정으로 **Gmail 모니터**를 선택합니다.
3. 아래와 같이 입력합니다:
   - **일정 제목**: `AI 리서치 요청 자동 조사`
   - **빈도 / 트리거 조건**: 이메일 수신 시 → `to:your-email+research@gmail.com` 필터링, 제목에 `[AGY-RESEARCH]` 포함 시 실행
   - **계획(프롬프트)**: [../prompts/gemini_scheduled_action_prompt.md](../prompts/gemini_scheduled_action_prompt.md) 파일의 전체 텍스트를 복사해 그대로 붙여넣습니다.
4. **저장** 버튼을 누르고, 페이지를 새로고침해 프롬프트가 정상 저장됐는지 확인합니다.
5. 제미나이 설정에서 **Gmail 확장(연결된 앱)** 권한이 켜져 있는지 확인합니다.

---

## Step 6. 첫 동작 검증

1. 먼저 오프라인 단위 테스트로 정제기 동작을 확인합니다:
   ```bash
   python -I tests/test_web_research.py
   ```
2. Antigravity 또는 Claude Code의 **새 세션**에서 아래처럼 자연어로 호출해 봅니다:
   - **조사 모드(`research`) 테스트 예시**:
     > `/deep-research-web 2026년 기준 Node.js 내장 테스트 러너(node:test)와 Vitest의 최신 공식 스펙 변경점과 실제 개발자 후기·CI 속도 함정을 비교 정리해줘.`
   - **추론 모드(`reason`) 테스트 예시**:
     > `/deep-research-web 오프라인 환경이 잦은 모바일 PWA + Postgres 앱에서 동시 편집 충돌이 계속 재발해. LWW vs 연산 로그 vs 외부 싱크 엔진 중 소규모 팀에 맞는 최적 아키텍처와 실패 시나리오를 설계해줘.`
3. 발송 후 **4~6분** 뒤 완료 알림과 함께 `TIMING`, `AUDIT_COUNTS`, `3줄 핵심 결론` 요약이 자동 회수되면 설치가 완료된 것입니다.

---

## 자주 묻는 문제 (Troubleshooting)

- **`GMAIL_IMAP: ERROR (AUTHENTICATIONFAILED)`**
  - 일반 비밀번호가 아니라 16자리 **Google 앱 비밀번호**인지 확인하세요. Gmail 설정 → 전달 및 POP/IMAP에서 IMAP이 활성화되어 있어야 합니다.
- **`[BLOCKED] 쿨다운(3분) 중입니다`**
  - 중복 발송 방지 장치입니다. 출력에 함께 표시되는 `LAST_REQUEST_ID`가 방금 보낸 요청이라면 재발송하지 말고 `python ~/.agy_research/web_research.py fetch --id <LAST_REQUEST_ID> --wait 720`으로 회수하세요.
- **`STATUS: PENDING` (시간 초과)**
  - 직전 작업 완료 직후(수 초 이내) 연달아 발송하면 제미나이 트리거가 최대 ~10분 지연될 수 있습니다. `fetch --id <ID> --wait 420`으로 1회 추가 대기하거나, 제미나이 웹의 5시간 한도 사용량을 확인하세요.
- **프록시/사내망 환경에서 SMTP 465 또는 IMAP 993 차단**
  - 사내 방화벽이 외부 SMTP/IMAP 포트를 막는 경우 `RESULT_BACKEND` 및 전송 경로가 제한될 수 있으므로 `status` 명령으로 먼저 포트 연결 여부를 확인하세요.
