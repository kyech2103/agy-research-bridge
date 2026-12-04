#!/usr/bin/env python3
"""Single-Account, Stdlib-only, Human-Approved Research Bridge for Antigravity (agy).

Triggers Gemini Web Gmail Monitor at low frequency and fetches reports via
a private GitHub repository or local Google Drive mirror.
"""

import argparse
import datetime
import email
import html
import imaplib
import json
import os
import re
import smtplib
import subprocess
import sys
import time
from contextlib import contextmanager
from email.header import decode_header
from email.message import EmailMessage
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(os.environ.get("AGY_RESEARCH_DIR", str(Path.home() / ".agy_research"))).expanduser()
ENV_PATH = BASE_DIR / ".env"
USAGE_PATH = BASE_DIR / "usage.json"
SEND_LOCK_PATH = BASE_DIR / ".send.lock"
MAX_BODY_CHARS = 8000
DEFAULT_MAX_WAIT_SECONDS = 1200
RECENT_HISTORY_LIMIT = 5
PLACEHOLDER_PASSWORDS = {
    "",
    "xxxx xxxx xxxx xxxx",
    "xxxxxxxxxxxxxxxx",
    "여기에_16자리_앱_비밀번호_입력",
}


def load_env(path: Path) -> dict[str, str]:
    if not path.exists():
        sys.exit(f"[ERROR] .env 파일이 없습니다: {path}")
    cfg: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        cfg[k.strip()] = v.strip().strip('"').strip("'")
    return cfg


def load_usage() -> dict:
    default = {
        "date": "",
        "count": 0,
        "last_ts": 0,
        "last_request_id": "",
        "last_title": "",
        "last_mode": "",
        "last_depth": "",
        "recent": [],
    }
    if not USAGE_PATH.exists():
        return default
    try:
        loaded = json.loads(USAGE_PATH.read_text(encoding="utf-8"))
        if not isinstance(loaded, dict):
            return default
        return {**default, **loaded}
    except json.JSONDecodeError:
        return default


def save_usage(data: dict) -> None:
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = USAGE_PATH.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_path, USAGE_PATH)


@contextmanager
def acquire_send_lock(timeout_sec: float = 10.0, stale_sec: float = 90.0):
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + timeout_sec
    fd = None
    while True:
        try:
            fd = os.open(str(SEND_LOCK_PATH), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{os.getpid()}:{time.time():.0f}\n".encode("ascii"))
            os.close(fd)
            fd = None
            break
        except FileExistsError:
            try:
                if time.time() - SEND_LOCK_PATH.stat().st_mtime > stale_sec:
                    SEND_LOCK_PATH.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
            if time.time() >= deadline:
                sys.exit(
                    "[BLOCKED] 다른 발송 프로세스가 실행 중입니다. 잠시 후 `status`로 최근 요청을 확인하세요."
                )
            time.sleep(0.2)
    try:
        yield
    finally:
        try:
            SEND_LOCK_PATH.unlink(missing_ok=True)
        except OSError:
            pass


def get_rate_limit_state(cfg: dict[str, str]) -> tuple[int, int, dict, float]:
    daily_limit = int(cfg.get("DAILY_LIMIT", "20"))
    cooldown_min = int(cfg.get("COOLDOWN_MINUTES", "3"))
    today = datetime.date.today().isoformat()
    now_ts = time.time()
    usage = load_usage()
    if usage.get("date") != today:
        usage = {
            "date": today,
            "count": 0,
            "last_ts": 0,
            "last_request_id": usage.get("last_request_id", ""),
            "last_title": usage.get("last_title", ""),
            "last_mode": usage.get("last_mode", ""),
            "last_depth": usage.get("last_depth", ""),
            "recent": usage.get("recent", [])[-RECENT_HISTORY_LIMIT:],
        }
    elapsed_min = (now_ts - usage.get("last_ts", 0)) / 60.0 if usage.get("last_ts", 0) > 0 else float("inf")
    return daily_limit, cooldown_min, usage, elapsed_min


def check_and_record_rate_limit(
    cfg: dict[str, str],
    dry_run: bool = False,
    req_meta: dict[str, str] | None = None,
) -> None:
    daily_limit, cooldown_min, usage, elapsed_min = get_rate_limit_state(cfg)
    if usage["count"] >= daily_limit:
        sys.exit(
            f"[BLOCKED] 오늘 일일 상한({daily_limit}회)에 도달했습니다. 남발 방지를 위해 발송을 중단합니다."
        )
    if elapsed_min < cooldown_min:
        wait_left = round(cooldown_min - elapsed_min, 1)
        lines = [f"[BLOCKED] 쿨다운({cooldown_min}분) 중입니다. {wait_left}분 후 다시 시도하세요."]
        last_id = usage.get("last_request_id", "")
        last_title = usage.get("last_title", "")
        last_mode = usage.get("last_mode", "")
        last_depth = usage.get("last_depth", "")
        if last_id:
            lines.append(f"LAST_REQUEST_ID: {last_id}")
            if last_title:
                lines.append(f"LAST_TITLE: {last_title}")
            if last_mode:
                lines.append(f"LAST_MODE: {last_mode} ({last_depth or 'deep'})")
            lines.append(
                f'HINT: 되감기·재시도로 동일 요청이 이미 발송된 경우 재발송하지 말고 '
                f'`python "{Path(__file__)}" fetch --id {last_id} --wait 720`으로 회수하세요.'
            )
        sys.exit("\n".join(lines))
    if not dry_run:
        now_ts = time.time()
        usage["count"] += 1
        usage["last_ts"] = now_ts
        if req_meta:
            usage["last_request_id"] = req_meta.get("id", "")
            usage["last_title"] = req_meta.get("title", "")
            usage["last_mode"] = req_meta.get("mode", "")
            usage["last_depth"] = req_meta.get("depth", "")
            recent = list(usage.get("recent") or [])
            recent.append(
                {
                    "id": req_meta.get("id", ""),
                    "title": req_meta.get("title", ""),
                    "mode": req_meta.get("mode", ""),
                    "depth": req_meta.get("depth", ""),
                    "ts": round(now_ts, 2),
                }
            )
            usage["recent"] = recent[-RECENT_HISTORY_LIMIT:]
        save_usage(usage)


def is_app_password_configured(cfg: dict[str, str]) -> bool:
    raw = cfg.get("GMAIL_APP_PASSWORD", "").strip()
    compact = raw.replace(" ", "")
    return raw not in PLACEHOLDER_PASSWORDS and compact not in PLACEHOLDER_PASSWORDS and len(compact) >= 16


def resolve_report_path(req_id: str, cfg: dict[str, str]) -> Path:
    backend = cfg.get("RESULT_BACKEND", "gmail_draft").lower()
    if backend == "gmail_draft":
        return BASE_DIR / "reports" / f"{req_id}.md"
    if backend == "github":
        repo = Path(cfg["GITHUB_LOCAL_REPO"])
        return repo / "reports" / f"{req_id}.md"
    if backend == "drive":
        return Path(cfg["DRIVE_LOCAL_DIR"]) / f"{req_id}.md"
    sys.exit(f"[ERROR] 지원하지 않는 RESULT_BACKEND: {backend}")


def _decode_mime_header(value: str | None) -> str:
    if not value:
        return ""
    parts = []
    for chunk, charset in decode_header(value):
        if isinstance(chunk, bytes):
            parts.append(chunk.decode(charset or "utf-8", errors="replace"))
        else:
            parts.append(chunk)
    return "".join(parts)


def _html_to_text(raw_html: str) -> str:
    text = re.sub(r"(?i)<br\s*/?>", "\n", raw_html)
    text = re.sub(r"(?i)</(p|div|li|tr|h[1-6])>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _strip_gmail_synthetic_http(url_text: str) -> str:
    """Remove `http://` that Gmail auto-linkification injects onto bare domains/CIDRs
    inside google.com/url?q=http://... redirects, while preserving explicit-port or
    localhost HTTP URLs (e.g. http://proxy.company.internal:8080, http://localhost:3000)."""
    if not url_text.startswith("http://"):
        return url_text
    rest = url_text[len("http://") :]
    host_part = re.split(r"[/\s?#`'\")>,]", rest, maxsplit=1)[0]
    if re.search(r":\d+$", host_part):
        return url_text
    if host_part.lower() in {"localhost", "localhost.localdomain"}:
        return url_text
    return rest


def _clean_draft_body(body: str) -> str:
    # Strip trailing Gmail reply quote ("On Thu, ... wrote:" / Korean quote header)
    body = re.split(r"\n+On [A-Z][a-z]{2}, .+? wrote:\s*\n", body, maxsplit=1)[0]
    body = re.split(r"\n+20\d\d년 .+?님이 작성:\s*\n", body, maxsplit=1)[0]

    # Unwrap Gmail redirect URLs (https://www.google.com/url?q=<REAL_URL>&...)
    def _unwrap(match: re.Match) -> str:
        raw_url = match.group(0)
        parsed = urlparse(raw_url)
        q_vals = parse_qs(parsed.query).get("q")
        if not q_vals:
            return raw_url
        return _strip_gmail_synthetic_http(unquote(q_vals[0]))

    # Gmail redirects end with &sa=X or &usg=...; match through to that so a ")" inside q isn't cut off.
    body = re.sub(
        r"https://www\.google\.com/url\?[^\s\"'<>]*?&(?:sa=[A-Za-z]+|usg=[\w-]+)(?![\w-])"
        r"|https://www\.google\.com/url\?[^\s)\"'>]+",
        _unwrap,
        body,
    )
    # Defensive cleanup for any residual wildcard/CIDR synthetic http:// patterns
    body = re.sub(r"\*\.http://", "*.", body)
    body = re.sub(r"\bhttp://(\d{1,3}(?:\.\d{1,3}){3}/\d{1,2})\b", r"\1", body)
    return body.strip()


def _format_timing(req_id: str, date_header: str | None) -> str:
    if not date_header:
        return ""
    try:
        saved_dt = parsedate_to_datetime(date_header).astimezone()
    except Exception:
        return ""
    saved_str = saved_dt.strftime("%H:%M:%S")
    m = re.fullmatch(r"(\d{8})-(\d{6})", req_id)
    if not m:
        return f"draft_saved={saved_str}"
    try:
        sent_naive = datetime.datetime.strptime(req_id, "%Y%m%d-%H%M%S")
        sent_dt = sent_naive.replace(tzinfo=saved_dt.tzinfo)
        delta_sec = int(round((saved_dt - sent_dt).total_seconds()))
        sent_str = sent_dt.strftime("%H:%M:%S")
        if delta_sec >= 0:
            mins, secs = divmod(delta_sec, 60)
            return f"sent={sent_str}, draft_saved={saved_str}, elapsed={mins}m{secs:02d}s"
        return f"sent={sent_str}, draft_saved={saved_str}"
    except Exception:
        return f"draft_saved={saved_str}"


def _extract_email_text(msg: email.message.Message) -> str:
    plain_parts: list[str] = []
    html_parts: list[str] = []
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_disposition() == "attachment":
                continue
            ctype = part.get_content_type()
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            charset = part.get_content_charset() or "utf-8"
            decoded = payload.decode(charset, errors="replace")
            if ctype == "text/plain":
                plain_parts.append(decoded)
            elif ctype == "text/html":
                html_parts.append(decoded)
    else:
        payload = msg.get_payload(decode=True)
        if payload is not None:
            charset = msg.get_content_charset() or "utf-8"
            decoded = payload.decode(charset, errors="replace")
            if msg.get_content_type() == "text/html":
                html_parts.append(decoded)
            else:
                plain_parts.append(decoded)
    if plain_parts:
        return "\n".join(plain_parts).strip()
    if html_parts:
        return _html_to_text("\n".join(html_parts))
    return ""


def _find_drafts_mailbox(imap: imaplib.IMAP4_SSL) -> str:
    typ, boxes = imap.list()
    if typ == "OK" and boxes:
        for raw in boxes:
            line = raw.decode("utf-8", errors="replace")
            if "\\Drafts" in line:
                match = re.search(r'"([^"]+)"\s*$', line)
                if match:
                    return match.group(1)
                return line.split()[-1].strip('"')
    return "[Gmail]/Drafts"


def fetch_from_gmail_draft(
    req_id: str,
    cfg: dict[str, str],
    report_path: Path,
    meta: dict[str, str] | None = None,
) -> tuple[bool, str]:
    if not is_app_password_configured(cfg):
        return False, "GMAIL_APP_PASSWORD가 설정되지 않았습니다."
    try:
        with imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=20) as imap:
            imap.login(cfg["GMAIL_USER"], cfg["GMAIL_APP_PASSWORD"].replace(" ", ""))
            drafts_box = _find_drafts_mailbox(imap)
            typ, _ = imap.select(f'"{drafts_box}"', readonly=True)
            if typ != "OK":
                return False, f"임시보관함 선택 실패: {drafts_box}"
            typ, data = imap.search(None, "ALL")
            if typ != "OK" or not data or not data[0]:
                return True, ""
            msg_ids = data[0].split()[-30:]
            for mid in reversed(msg_ids):
                typ, msg_data = imap.fetch(mid, "(RFC822)")
                if typ != "OK" or not msg_data or not msg_data[0]:
                    continue
                raw_bytes = msg_data[0][1]
                if not isinstance(raw_bytes, (bytes, bytearray)):
                    continue
                msg = email.message_from_bytes(raw_bytes)
                subj = _decode_mime_header(msg.get("Subject"))
                body = _clean_draft_body(_extract_email_text(msg))
                if req_id in subj or req_id in body:
                    if not body or len(body) < 40:
                        continue
                    report_path.parent.mkdir(parents=True, exist_ok=True)
                    report_path.write_text(body + "\n", encoding="utf-8")
                    if meta is not None:
                        timing = _format_timing(req_id, msg.get("Date"))
                        if timing:
                            meta["timing"] = timing
                    return True, ""
        return True, ""
    except Exception as exc:
        return False, f"IMAP 조회 오류: {exc}"


def sync_backend(
    cfg: dict[str, str],
    req_id: str | None = None,
    report_path: Path | None = None,
    meta: dict[str, str] | None = None,
) -> tuple[bool, str]:
    backend = cfg.get("RESULT_BACKEND", "gmail_draft").lower()
    if backend == "gmail_draft":
        if req_id and report_path:
            return fetch_from_gmail_draft(req_id, cfg, report_path, meta=meta)
        if not is_app_password_configured(cfg):
            return False, "GMAIL_APP_PASSWORD 미설정"
        try:
            with imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=15) as imap:
                imap.login(cfg["GMAIL_USER"], cfg["GMAIL_APP_PASSWORD"].replace(" ", ""))
                drafts_box = _find_drafts_mailbox(imap)
                return True, f"Drafts: {drafts_box}"
        except Exception as exc:
            return False, str(exc)
    if backend != "github":
        return True, ""
    repo = cfg.get("GITHUB_LOCAL_REPO", "")
    if not repo or not Path(repo).exists():
        return False, f"GitHub 로컬 클론 경로가 없습니다: {repo}"
    git_env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        res = subprocess.run(
            ["git", "-C", repo, "pull", "--rebase", "--autostash"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=git_env,
            timeout=30,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, "git pull 타임아웃(30초)"
    if res.returncode != 0:
        err = (res.stderr or res.stdout).strip()
        return False, err
    return True, ""


def cmd_status(_args, cfg: dict[str, str]) -> None:
    daily_limit, cooldown_min, usage, elapsed_min = get_rate_limit_state(cfg)
    backend = cfg.get("RESULT_BACKEND", "github").lower()
    pw_ok = is_app_password_configured(cfg)

    print(f"ENV_PATH: {ENV_PATH}")
    print(f"GMAIL_USER: {cfg.get('GMAIL_USER', '(unset)')}")
    print(f"GMAIL_TRIGGER_TO: {cfg.get('GMAIL_TRIGGER_TO', '(unset)')}")
    print(f"GMAIL_APP_PASSWORD: {'CONFIGURED' if pw_ok else 'NOT_SET (Edit .env before sending)'}")
    print(f"RESULT_BACKEND: {backend}")
    print(f"TODAY_USAGE: {usage['count']}/{daily_limit}")
    if elapsed_min < cooldown_min:
        print(f"COOLDOWN: ACTIVE ({round(cooldown_min - elapsed_min, 1)}분 남음)")
    else:
        print(f"COOLDOWN: READY ({cooldown_min}분 제한)")
    if usage.get("last_request_id"):
        print(
            f"LAST_REQUEST: {usage['last_request_id']} | "
            f"{usage.get('last_title', '')} ({usage.get('last_mode', '')}/{usage.get('last_depth', '')})"
        )

    if backend == "gmail_draft":
        ok, info = sync_backend(cfg)
        print(f"GMAIL_IMAP: {'OK (' + info + ')' if ok else f'ERROR ({info})'}")
        print(f"LOCAL_REPORT_CACHE: {BASE_DIR / 'reports'}")
    elif backend == "github":
        repo = Path(cfg.get("GITHUB_LOCAL_REPO", ""))
        print(f"GITHUB_LOCAL_REPO: {repo} ({'EXISTS' if (repo / '.git').exists() else 'MISSING'})")
        ok, err = sync_backend(cfg)
        print(f"GITHUB_SYNC: {'OK' if ok else f'ERROR ({err})'}")
    elif backend == "drive":
        drive_dir = Path(cfg.get("DRIVE_LOCAL_DIR", ""))
        print(f"DRIVE_LOCAL_DIR: {drive_dir} ({'EXISTS' if drive_dir.exists() else 'MISSING'})")


def cmd_send(args, cfg: dict[str, str]) -> None:
    if not args.approved:
        sys.exit(
            "[BLOCKED] 사용자 명시 승인 없이는 발송할 수 없습니다. "
            "사용자에게 질문 요약과 사유를 보여주고 승인을 받은 뒤 --approved 플래그를 붙여 실행하세요."
        )
    if not is_app_password_configured(cfg):
        sys.exit(
            f"[ERROR] GMAIL_APP_PASSWORD가 아직 설정되지 않았습니다. "
            f"{ENV_PATH} 파일에 Google 16자리 앱 비밀번호를 입력한 뒤 다시 시도하세요."
        )

    body_path = Path(args.body_file)
    if not body_path.exists():
        sys.exit(f"[ERROR] 질문 파일이 없습니다: {body_path}")
    body = body_path.read_text(encoding="utf-8").strip()
    if not body:
        sys.exit("[ERROR] 질문 파일이 비어 있습니다.")
    if len(body) > MAX_BODY_CHARS:
        sys.exit(
            f"[ERROR] 질문 본문이 너무 깁니다({len(body)}자). {MAX_BODY_CHARS}자 이내로 핵심만 요약하세요."
        )

    with acquire_send_lock():
        check_and_record_rate_limit(cfg, dry_run=True)

        req_id = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        as_of_date = datetime.date.today().isoformat()
        clean_title = args.title.strip()[:60]
        subject = f"[AGY-RESEARCH] {req_id} | {clean_title}"
        backend = cfg.get("RESULT_BACKEND", "gmail_draft").lower()
        depth = args.depth
        mode = args.mode
        if depth == "standard":
            min_lookups = 6
            mode_anchor = (
                f"[실행 앵커 — {mode} / standard (기준일: {as_of_date})]\n"
                f"1. 빠른 교차검증 모드: 유효 검색·원문 열람 6~10회(1라운드 허용), 스니펫 설정 키와 핵심 수치는 1차 원문 확인.\n"
                f"2. 5단계 출처 분류 엄수([공식스펙]/[벤더주장]/[실전/합의]/[실전/개별사례]/[추론]) 및 말미 '## 검증 메타데이터' 3줄 필수 기록.\n"
            )
        elif mode == "reason":
            min_lookups = 8
            mode_anchor = (
                f"[실행 앵커 — reason / deep (기준일: {as_of_date})]\n"
                f"1. Phase 1 정밀 근거 확보(최소 5회: 검색 2~3회 + 원문 열람 3~4페이지) → Phase 2 상호 배타적 대안 최소 3개 전개·트레이드오프 심층 추론 → Phase 3 강제 Red-Team 반례 공격 3건 + Round 2 표적 반증 검색/열람(최소 3~5회, 총 8~16회) 완료 전 초안 작성 금지.\n"
                f"2. 차단 URL은 횟수 미산입·즉시 대체 열람. 5단계 출처 분류 엄수([공식스펙]/[벤더주장]/[실전/합의]/[실전/개별사례]/[추론]).\n"
                f"3. Round 2에서 추론 가정이 반증되면 채택안을 수정하고, 말미 '## 검증 메타데이터' 3줄(AUDIT_COUNTS / AUDIT_R2_VERIFIED / AUDIT_UNVERIFIED_DROPPED) 필수 기록.\n"
            )
        else:
            min_lookups = 12
            mode_anchor = (
                f"[실행 앵커 — research / deep (기준일: {as_of_date})]\n"
                f"1. Phase 1 다축 병렬 탐색(최소 검색 4회 + 원문 열람 5페이지, 차단 URL 미산입·1:1 대체) → Phase 2 강제 Round 2 표적 검증(최소 추가 검색 2회 + 원문 열람 3페이지: 스니펫 설정 키 원문 대조·충돌 해소·반례 탐색·벤더주장 교차검증) → 유효 합계 최소 12회 이상(권장 14~18회, 상한 22회) 완료 전 초안 작성 금지.\n"
                f"2. 5단계 출처 분류 엄수: [공식스펙] / [벤더주장] / [실전/합의] / [실전/개별사례] / [추론] (제조사 홍보 블로그·보도자료는 [공식스펙] 금지, [벤더주장] 표기).\n"
                f"3. 섹션 간 중복 서술 금지, 근본 메커니즘·조건부 의사결정 분기·Red-Team 실패 시나리오 중심으로 고밀도 작성.\n"
                f"4. 보고서 말미 '## 검증 메타데이터' 3줄(AUDIT_COUNTS / AUDIT_R2_VERIFIED / AUDIT_UNVERIFIED_DROPPED) 필수 기록.\n"
            )
        full_body = (
            f"REQUEST_ID: {req_id}\n"
            f"AS_OF_DATE: {as_of_date}\n"
            f"DELIVERY_MODE: {backend}\n"
            f"RESEARCH_MODE: {mode}\n"
            f"RESEARCH_DEPTH: {depth}\n"
            f"MIN_LOOKUPS: {min_lookups}\n"
            f"REPORT_FILENAME: {req_id}.md\n"
            f"---\n\n"
            f"{body}\n\n"
            f"---\n"
            f"{mode_anchor}"
        )

        msg = EmailMessage()
        msg["From"] = cfg["GMAIL_USER"]
        msg["To"] = cfg["GMAIL_TRIGGER_TO"]
        msg["Subject"] = subject
        msg.set_content(full_body, subtype="plain", charset="utf-8")

        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
                smtp.login(cfg["GMAIL_USER"], cfg["GMAIL_APP_PASSWORD"].replace(" ", ""))
                smtp.send_message(msg)
        except Exception as exc:
            sys.exit(f"[ERROR] SMTP 발송 실패: {exc}")

        check_and_record_rate_limit(
            cfg,
            dry_run=False,
            req_meta={"id": req_id, "title": clean_title, "mode": mode, "depth": depth},
        )

    print("STATUS: SENT")
    print(f"REQUEST_ID: {req_id}")
    print(f"MODE: {mode}")
    print(f"DEPTH: {depth}")
    print(f"BACKEND: {backend}")
    print(
        f'NEXT: 5~8분 후 `python "{Path(__file__)}" fetch --id {req_id} --wait 0` '
        f'(또는 대기 시 `--wait 720`)으로 결과를 회수하세요.'
    )


SUMMARY_HEADING_RE = re.compile(
    r"(결론|요약|추천|미확인|충돌|한계|출처|참고|검증\s*메타데이터|audit|summary|conclusion|unresolved|source|url)",
    re.I,
)


def _extract_summary(report_text: str) -> tuple[str, list[str]]:
    """Extract compact decision-ready sections (conclusion, unresolved, sources)
    plus line-range pointers for omitted sections to keep agent context lean."""
    lines = report_text.splitlines()
    sections: list[tuple[str, int, int, list[str]]] = []
    preamble: list[str] = []
    cur_heading: str | None = None
    cur_start = 1
    cur_lines: list[str] = []

    for idx, line in enumerate(lines, start=1):
        if line.startswith("## "):
            if cur_heading is not None:
                sections.append((cur_heading, cur_start, idx - 1, cur_lines))
            cur_heading = line.strip()
            cur_start = idx
            cur_lines = [line]
        else:
            if cur_heading is None:
                if line.strip():
                    preamble.append(line)
            else:
                cur_lines.append(line)
    if cur_heading is not None:
        sections.append((cur_heading, cur_start, len(lines), cur_lines))

    kept_blocks: list[str] = []
    omitted_index: list[str] = []
    if preamble:
        kept_blocks.append("\n".join(preamble))

    matched_any = False
    for heading, start_ln, end_ln, sec_lines in sections:
        if SUMMARY_HEADING_RE.search(heading):
            matched_any = True
            kept_blocks.append("\n".join(sec_lines).strip())
        else:
            omitted_index.append(f"{heading} (L{start_ln}-L{end_ln})")

    if not matched_any:
        fallback = report_text.strip()
        if len(fallback) > 2000:
            fallback = fallback[:2000].rstrip() + "\n... [truncated — see full report PATH]"
        return fallback, omitted_index

    return "\n\n".join(b for b in kept_blocks if b), omitted_index


def cmd_fetch(args, cfg: dict[str, str]) -> None:
    report_path = resolve_report_path(args.id, cfg)
    try:
        max_wait_cap = int(cfg.get("MAX_WAIT_SECONDS", str(DEFAULT_MAX_WAIT_SECONDS)))
    except ValueError:
        max_wait_cap = DEFAULT_MAX_WAIT_SECONDS
    max_wait_cap = min(max(max_wait_cap, 60), 3600)
    requested_wait = max(args.wait, 0)
    if requested_wait > max_wait_cap:
        print(
            f"[WARN] --wait {requested_wait}초가 최대 상한({max_wait_cap}초)으로 조정되었습니다 "
            f"(.env의 MAX_WAIT_SECONDS로 변경 가능).",
            file=sys.stderr,
        )
    max_wait = min(requested_wait, max_wait_cap)
    deadline = time.time() + max_wait
    last_sync_err = ""
    fetch_meta: dict[str, str] = {}
    need_sync = args.refresh or not (report_path.exists() and report_path.stat().st_size > 0)

    while True:
        if need_sync:
            ok, err = sync_backend(cfg, req_id=args.id, report_path=report_path, meta=fetch_meta)
            if not ok:
                last_sync_err = err
        if report_path.exists() and report_path.stat().st_size > 0:
            full_text = report_path.read_text(encoding="utf-8")
            print("STATUS: READY")
            print(f"PATH: {report_path}")
            if fetch_meta.get("timing"):
                print(f"TIMING: {fetch_meta['timing']}")
            if args.full:
                print("OUTPUT_MODE: full")
                print("----- REPORT START -----")
                print(full_text)
                print("----- REPORT END -----")
            else:
                summary_text, omitted = _extract_summary(full_text)
                print(f"OUTPUT_MODE: summary (full={len(full_text)} chars, summary={len(summary_text)} chars)")
                if omitted:
                    print("OMITTED_SECTIONS: " + " | ".join(omitted))
                print("----- SUMMARY START -----")
                print(summary_text)
                print("----- SUMMARY END -----")
                if omitted:
                    print(f"NOTE: 표·코드 스니펫 등 상세 내용이 필요할 때만 {report_path}의 해당 줄 범위를 읽거나 `--full`을 사용하세요.")
            return
        if time.time() >= deadline:
            print("STATUS: PENDING")
            print(f"EXPECTED_PATH: {report_path}")
            if last_sync_err:
                print(f"SYNC_WARNING: {last_sync_err}")
            print(
                f"아직 보고서가 도착하지 않았습니다({max_wait}초 대기 완료). "
                "심층 조사가 진행 중이거나 일시적 트리거 지연(최대 ~10분), 또는 Google AI Pro 5시간 태스크 한도 도달 가능성이 있습니다."
            )
            print(
                f'RESUME_HINT: 추가 대기하려면 `python "{Path(__file__)}" fetch --id {args.id} --wait 420`을 실행하세요.'
            )
            return
        need_sync = True
        time.sleep(20)


def main() -> None:
    cfg = load_env(ENV_PATH)
    parser = argparse.ArgumentParser(description="AGY -> Gemini Web Safe Research Bridge")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", help="현재 설정, 일일 사용량/쿨다운, 저장소 동기화 상태 확인")

    p_send = sub.add_parser("send", help="승인된 리서치 질문을 Gmail 모니터로 발송")
    p_send.add_argument("--title", required=True, help="짧은 주제 제목")
    p_send.add_argument("--body-file", required=True, help="요약된 마크다운 질문 파일 경로")
    p_send.add_argument(
        "--mode",
        choices=["research", "reason"],
        default="research",
        help="작업 모드: research(기본, 뼈+살 심층 조사 60:15:15:10) 또는 reason(근거 기반 심층 추론·반례 검증 30:35:25:10)",
    )
    p_send.add_argument(
        "--depth",
        choices=["standard", "deep"],
        default="deep",
        help="조사 강도: deep(기본, 딥리서치급 멀티트랙·1차출처 검증) 또는 standard(빠른 교차검증)",
    )
    p_send.add_argument("--approved", action="store_true", help="사용자의 명시적 발송 승인 확인")

    p_fetch = sub.add_parser("fetch", help="완료된 마크다운 보고서 회수")
    p_fetch.add_argument("--id", required=True, help="send 시 발급된 REQUEST_ID")
    p_fetch.add_argument(
        "--wait", type=int, default=0, help="최대 대기 초(기본 상한 1200초, .env MAX_WAIT_SECONDS로 조정 가능)"
    )
    p_fetch.add_argument(
        "--full", action="store_true", help="요약 대신 보고서 전문 전체를 stdout으로 출력"
    )
    p_fetch.add_argument(
        "--refresh", action="store_true", help="로컬 캐시가 있어도 백엔드(IMAP/Git)에서 다시 동기화"
    )

    args = parser.parse_args()
    if args.command == "status":
        cmd_status(args, cfg)
    elif args.command == "send":
        cmd_send(args, cfg)
    elif args.command == "fetch":
        cmd_fetch(args, cfg)


if __name__ == "__main__":
    main()
