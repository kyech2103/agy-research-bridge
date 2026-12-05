#!/usr/bin/env python3
"""Single-Account, Stdlib-only, Coding-Specialized 1-Pass/2-Pass Research Bridge for Antigravity & Claude Code.

Triggers Gemini Web Gmail Monitor at low frequency, runs zero-token HTTP 404 &
Canary mechanical audits, and optionally orchestrates a Discard-All Pass 2
verification pass (--depth ultra) via Gmail Drafts IMAP.
"""

import argparse
import datetime
import email
import html
import imaplib
import ipaddress
import json
import os
import re
import smtplib
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from email.header import decode_header
from email.message import EmailMessage
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, unquote, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

BASE_DIR = Path(os.environ.get("AGY_RESEARCH_DIR", str(Path.home() / ".agy_research"))).expanduser()
ENV_PATH = BASE_DIR / ".env"
USAGE_PATH = BASE_DIR / "usage.json"
SEND_LOCK_PATH = BASE_DIR / ".send.lock"
MAX_BODY_CHARS = 8000
MAX_PASS2_BODY_CHARS = 28000
DEFAULT_MAX_WAIT_SECONDS = 1200
RECENT_HISTORY_LIMIT = 5
MAX_URLS_TO_VERIFY = 20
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


def _is_public_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    return bool(
        ip.is_global
        and not ip.is_private
        and not ip.is_loopback
        and not ip.is_link_local
        and not ip.is_multicast
        and not ip.is_reserved
        and not ip.is_unspecified
    )


def _is_public_http_host(url: str, resolve_dns: bool = False) -> bool:
    """Block localhost, private/link-local/reserved IPs, and internal suffixes (SSRF guard)."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    if parsed.scheme.lower() not in ("http", "https"):
        return False
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host or "..." in url:
        return False
    if host in {"localhost", "localhost.localdomain"} or host.endswith((".local", ".internal", ".localhost")):
        return False
    try:
        ipaddress.ip_address(host)
        return _is_public_ip(host)
    except ValueError:
        pass
    if "." not in host:
        return False
    if resolve_dns:
        try:
            infos = socket.getaddrinfo(host, None, type=socket.SOCK_STREAM)
        except OSError:
            return True  # Let probe report unreachable/DNS failure cleanly
        addrs = {info[4][0] for info in infos if info and info[4]}
        if not addrs:
            return False
        if not all(_is_public_ip(a) for a in addrs):
            return False
    return True


def _classify_http_error_code(code: int) -> str:
    """Classify HTTP error status: only 404/410 are dead links; 5xx/401/403/429 are restricted/transient."""
    if code in (404, 410):
        return "dead"
    return "restricted"


class _SafePublicRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _is_public_http_host(newurl, resolve_dns=True):
            raise URLError("PRIVATE_IP_REDIRECT_BLOCKED")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _verify_urls_http(markdown_text: str, max_urls: int = MAX_URLS_TO_VERIFY) -> dict:
    """Zero-token mechanical HTTP 404 link check via stdlib urllib + thread pool (with SSRF guard)."""
    raw_urls = re.findall(r"https?://[^\s)>\]\"',;`]+", markdown_text or "", flags=re.I)
    unique: list[str] = []
    seen: set[str] = set()
    for u in raw_urls:
        clean = u.rstrip(".,;:")
        if not _is_public_http_host(clean, resolve_dns=False):
            continue
        if clean not in seen:
            seen.add(clean)
            unique.append(clean)

    targets = unique[:max_urls]
    ok = 0
    restricted = 0
    dead: list[tuple[str, str]] = []
    opener = build_opener(_SafePublicRedirectHandler())

    def _probe(url: str) -> tuple[str, str]:
        if not _is_public_http_host(url, resolve_dns=True):
            return ("restricted", "PRIVATE_IP_BLOCKED")
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; AgyResearchLinkCheck/2.0)"})
        try:
            with opener.open(req, timeout=8) as resp:
                code = getattr(resp, "status", 200) or 200
                return ("ok" if 200 <= code < 400 else "restricted", str(code))
        except HTTPError as e:
            return (_classify_http_error_code(e.code), str(e.code))
        except URLError as e:
            reason_s = str(e.reason)
            if (
                "CERTIFICATE_VERIFY_FAILED" in reason_s
                or "SSL" in reason_s.upper()
                or "PRIVATE_IP_REDIRECT_BLOCKED" in reason_s
            ):
                return ("restricted", "SSL_OR_BLOCKED")
            return ("dead", f"ERR:{reason_s[:40]}")
        except Exception as e:
            return ("dead", f"ERR:{str(e)[:40]}")

    if targets:
        with ThreadPoolExecutor(max_workers=6) as pool:
            futs = {pool.submit(_probe, u): u for u in targets}
            for fut in as_completed(futs):
                u = futs[fut]
                status, code = fut.result()
                if status == "ok":
                    ok += 1
                elif status == "restricted":
                    restricted += 1
                else:
                    dead.append((u, code))

    return {
        "checked": len(targets),
        "total_unique": len(unique),
        "ok": ok,
        "restricted": restricted,
        "dead": dead,
    }


def _check_canary(markdown_text: str, depth: str = "deep") -> tuple[bool, str]:
    """Zero-token Flash-Lite silent downgrade canary check on fetched report."""
    if depth == "standard":
        return True, "SKIP_STANDARD"
    text = (markdown_text or "").strip()
    issues: list[str] = []
    if len(text) < 2200:
        issues.append(f"short({len(text)}<2200)")
    quotes = [
        m.group(1).strip()
        for m in re.finditer(r'QUOTE\s*:\s*"([^"]+)"', text, flags=re.I)
        if len(m.group(1).strip().split()) >= 5
    ]
    urls = {u.rstrip(".,;:") for u in re.findall(r"https?://[^\s)>\]\"',;`]+", text, flags=re.I)}
    if len(urls) < 4:
        issues.append(f"urls_low({len(urls)}<4)")
    if not re.search(r"AUDIT_COUNTS[`*]*\s*:", text, flags=re.I):
        issues.append("missing_AUDIT_COUNTS")
    if issues:
        return False, "WARN(" + ", ".join(issues) + ")"
    return True, f"PASS(chars={len(text)}, urls={len(urls)}, quotes={len(set(quotes))})"


def _send_smtp_message(cfg: dict[str, str], subject: str, full_body: str) -> None:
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


def _build_mode_anchor(mode: str, depth: str, as_of_date: str) -> tuple[int, str]:
    if depth == "standard":
        return (
            8,
            f"[실행 앵커 — {mode} / standard (코딩·컴퓨터 특화 · 기준일: {as_of_date})]\n"
            f"1. 빠른 교차검증 모드: 유효 검색·원문 열람 8~12회(1라운드 허용, 4분 Soft-Deadline), 핵심 설정 키·CLI 플래그·버전은 1차 원문 확인.\n"
            f"2. Verbatim Quote(5단어+ 원문 인용 `QUOTE:\"...\"`) + 5단계 출처 분류 엄수 및 말미 '## 검증 메타데이터' 3줄 필수 기록.\n",
        )
    if mode == "reason":
        return (
            14,
            f"[실행 앵커 — reason / {depth} (코딩·컴퓨터 아키텍처·디버깅 특화 · 기준일: {as_of_date})]\n"
            f"1. [Soft-Deadline Circuit Breaker] 시작 4분 또는 유효 조회 24회 도달 시 즉시 탐색을 마치고 Draft를 저장하라(6분 타임아웃·Context Rot 방어).\n"
            f"2. Phase 0 모호성 고정(핵심 전제/환경 제약 2~3줄) → Phase 1 정밀 근거 확보(최소 7회: 공식 문서/스펙 + GitHub 이슈/장애 원문) → Phase 2 상호 배타적 대안 3개 전개·트레이드오프 추론 → Phase 3 Absence-First Red-Team 반례 공격 3건 + Round 2 표적 반증(최소 7회, 총 14~22회) 완료 전 초안 작성 금지.\n"
            f"3. [Verbatim Quote & Zero-Shared-SPOF] 핵심 설정 키·플래그·버전·에러코드마다 URL + 원문 5단어+ `QUOTE:\"...\"` 필수. 주력안과 공유 장애점(SPOF)이 0인 플랜 B + 로컬에서 5분 내 실행할 `Cheapest Kill-Test` 명령어 필수 수록.\n"
            f"4. 차단 URL 미산입·1:1 대체, 5단계 출처 분류 엄수, 말미 '## 검증 메타데이터' 3줄(AUDIT_COUNTS / AUDIT_R2_VERIFIED / AUDIT_UNVERIFIED_DROPPED) 필수 기록.\n",
        )
    return (
        18,
        f"[실행 앵커 — research / {depth} (코딩·컴퓨터 스펙·실전장애 특화 · 기준일: {as_of_date})]\n"
        f"1. [Soft-Deadline Circuit Breaker] 시작 4분 또는 유효 조회 24회 도달 시 즉시 탐색을 마치고 Draft를 저장하라(6분 타임아웃·Context Rot 방어).\n"
        f"2. Phase 1 다축 병렬 탐색(공식 문서/릴리스노트/소스 뼈 + GitHub Issues/PR/Reddit/HN 살 + 회귀/breaking/vs 반례, 최소 검색 5회 + 원문 열람 8페이지) → Phase 2 강제 Round 2 표적 검증(최소 추가 검색 2회 + 원문 열람 4페이지: 스니펫 설정 키/플래그/버전 1차 원문 대조·공식vs실전 충돌 해소·경계 반례 검증) → 유효 합계 18~24회 완료 전 초안 작성 금지.\n"
        f"3. [Verbatim Quote & Zero-Shared-SPOF] 모든 핵심 설정 키·CLI 플래그·에러코드·수치에 URL + 원문 5단어+ `QUOTE:\"...\"` 필수. 주력안 실패 시 공유 의존성 0인 플랜 B + 로컬 5분 검증용 `Cheapest Kill-Test` 명령어 필수 수록.\n"
        f"4. 차단 URL 미산입·1:1 대체, 5단계 출처 분류 엄수([공식스펙]/[벤더주장]/[실전/합의]/[실전/개별사례]/[추론]), 말미 '## 검증 메타데이터' 3줄 필수 기록.\n",
    )


def _build_pass2_body(
    req_id_p2: str,
    as_of_date: str,
    backend: str,
    mode: str,
    orig_question: str,
    pass1_text: str,
    url_audit: dict,
    canary_msg: str,
) -> str:
    dead_lines = (
        "\n".join(f"- [{code}] {u}" for u, code in url_audit.get("dead", []))
        if url_audit.get("dead")
        else "- 없음"
    )
    truncated_p1 = pass1_text[:18000]
    if len(pass1_text) > 18000:
        truncated_p1 += "\n... [Pass 1 일부 생략]"
    return (
        f"REQUEST_ID: {req_id_p2}\n"
        f"AS_OF_DATE: {as_of_date}\n"
        f"DELIVERY_MODE: {backend}\n"
        f"RESEARCH_MODE: {mode}\n"
        f"RESEARCH_DEPTH: ultra_pass2\n"
        f"MIN_LOOKUPS: 14\n"
        f"REPORT_FILENAME: {req_id_p2}.md\n"
        f"---\n\n"
        f"[PASS 2: DISCARD-ALL 클린 컨텍스트 적대 반증 + 404 대체 + 3티어 Triage QA + 완결 최종본 합성]\n"
        f"1. [Soft-Deadline] 시작 4분 또는 유효 조회 20회 도달 시 즉시 탐색을 마치고 최종본을 Draft에 저장하라.\n"
        f"2. 너는 Pass 1의 탐색 노이즈에서 분리된 독립 검증·진화 담당이다. 아래 Pass 1 보고서를 그대로 믿지 말고 14~18회 신규 1차 원문 조회로:\n"
        f"   (a) 기계 검사에서 적발된 죽은 404 URL을 살아있는 1차 공식/GitHub URL로 1:1 대체하라.\n"
        f"   (b) Pass 1 코드/스니펫의 모든 CLI 플래그·설정 키·환경변수·버전·API 헤더·OS(특히 Windows 11) 호환성을 1차 원문으로 적대 반증하고, 틀린 부분은 직접 패치하라.\n"
        f"   (c) 주력안의 치명적 2차 함정 2건 이상을 추가로 파헤치고, 주력안과 공유 장애점(SPOF)이 0인 플랜 B + 5분 로컬 `Cheapest Kill-Test` 명령어를 완성하라.\n"
        f"3. [임의 삭제 금지 — 3티어 Triage QA 섹션 필수] Pass 1의 유효한 통찰을 문자 일치 편향으로 지우지 말고, 패치된 완결 보고서 본문 말미에 반드시 `## 3티어 독립 검증 리포트 (Pass 2 Triage QA)` 섹션을 추가해 `[CONTRADICTED_WITH_QUOTE]`(원문 5단어+ 인용+수정패치), `[FLAGGED_UNVERIFIED]`(미확인 배지 보존), `[SUPPORTED]`(통과 요약)을 기재하라.\n"
        f"4. 첫 줄은 반드시 `REQUEST_ID: {req_id_p2}`로 시작하고, 임시보관함 제목은 `[AGY-REPORT] {req_id_p2}`로 저장하라.\n\n"
        f"### 원래 질문\n{orig_question[:2500]}\n\n"
        f"### Pass 1 로컬 기계 검수 결과 (AI 토큰 0%)\n"
        f"- CANARY: {canary_msg}\n"
        f"- URL_HEALTH: checked={url_audit.get('checked', 0)}, ok={url_audit.get('ok', 0)}, restricted={url_audit.get('restricted', 0)}, dead404={len(url_audit.get('dead', []))}\n"
        f"- DEAD_404_URLS (반드시 대체 또는 제거):\n{dead_lines}\n\n"
        f"### Pass 1 보고서 원문\n{truncated_p1}\n"
    )


def _poll_until_fetched(
    req_id: str,
    cfg: dict[str, str],
    report_path: Path,
    max_wait_sec: int,
    refresh: bool = False,
) -> tuple[bool, dict[str, str], str]:
    deadline = time.time() + max(0, max_wait_sec)
    last_sync_err = ""
    fetch_meta: dict[str, str] = {}
    need_sync = refresh or not (report_path.exists() and report_path.stat().st_size > 0)

    while True:
        if need_sync:
            ok, err = sync_backend(cfg, req_id=req_id, report_path=report_path, meta=fetch_meta)
            if not ok:
                last_sync_err = err
        if report_path.exists() and report_path.stat().st_size > 0:
            return True, fetch_meta, last_sync_err
        if time.time() >= deadline:
            return False, fetch_meta, last_sync_err
        need_sync = True
        time.sleep(20)


def _print_fetched_report(
    report_path: Path,
    full_text: str,
    fetch_meta: dict[str, str],
    show_full: bool,
    depth: str = "deep",
    url_audit: dict | None = None,
) -> None:
    if url_audit is None:
        url_audit = _verify_urls_http(full_text)
    canary_ok, canary_msg = _check_canary(full_text, depth=depth)

    print("STATUS: READY")
    print(f"PATH: {report_path}")
    if fetch_meta.get("timing"):
        print(f"TIMING: {fetch_meta['timing']}")
    print(f"CANARY: {canary_msg}")
    print(
        f"URL_HEALTH: checked={url_audit['checked']}, ok={url_audit['ok']}, "
        f"restricted={url_audit['restricted']}, dead404={len(url_audit['dead'])}"
    )
    if url_audit["dead"]:
        print("DEAD_404_URLS: " + " | ".join(f"[{c}] {u}" for u, c in url_audit["dead"][:6]))

    if show_full:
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
        min_lookups, mode_anchor = _build_mode_anchor(mode, depth, as_of_date)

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

        _send_smtp_message(cfg, subject, full_body)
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

    # One-stop 2-Pass orchestration when `--depth ultra` + `--wait > 0`
    wait_sec = max(getattr(args, "wait", 0), 0)
    if depth == "ultra" and wait_sec > 0:
        p1_wait = min(wait_sec, 660)
        p1_path = resolve_report_path(req_id, cfg)
        ok1, meta1, err1 = _poll_until_fetched(req_id, cfg, p1_path, p1_wait, refresh=True)
        if not ok1:
            print("STATUS: PENDING_PASS1")
            if err1:
                print(f"SYNC_WARNING: {err1}")
            print(f'RESUME_HINT: Pass 1 회수 후 수동 확인: python "{Path(__file__)}" fetch --id {req_id} --wait 420')
            return

        p1_text = p1_path.read_text(encoding="utf-8")
        p1_backup = p1_path.with_name(f"{req_id}_pass1.md")
        p1_backup.write_text(p1_text, encoding="utf-8")
        p1_url_audit = _verify_urls_http(p1_text)
        _, p1_canary_msg = _check_canary(p1_text, depth="ultra")
        print(f"PASS1_READY: {p1_backup} ({len(p1_text)} chars | {p1_canary_msg} | dead404={len(p1_url_audit['dead'])})")

        # Dispatch Pass 2 immediately (internal 2-Pass continuation — clean Discard-All context!)
        req_id_p2 = f"{req_id}-P2"
        subj_p2 = f"[AGY-RESEARCH] {req_id_p2} | [P2 검증·패치] {clean_title[:45]}"
        body_p2 = _build_pass2_body(
            req_id_p2, as_of_date, backend, mode, body, p1_text, p1_url_audit, p1_canary_msg
        )
        _send_smtp_message(cfg, subj_p2, body_p2)
        # Update usage count +1 for Pass 2 without blocking on cooldown
        usage = load_usage()
        usage["count"] = int(usage.get("count", 0)) + 1
        usage["last_ts"] = time.time()
        usage["last_request_id"] = req_id_p2
        save_usage(usage)
        print(f"PASS2_SENT: {req_id_p2}")

        p2_path = resolve_report_path(req_id_p2, cfg)
        p2_wait = max(360, wait_sec - 120)
        ok2, meta2, err2 = _poll_until_fetched(req_id_p2, cfg, p2_path, p2_wait, refresh=True)
        if ok2:
            p2_text = p2_path.read_text(encoding="utf-8")
            _print_fetched_report(p2_path, p2_text, meta2, show_full=False, depth="ultra")
        else:
            print("STATUS: PASS2_PENDING_FALLBACK_TO_PASS1")
            if err2:
                print(f"SYNC_WARNING: {err2}")
            print(f'PASS2_RESUME_HINT: python "{Path(__file__)}" fetch --id {req_id_p2} --wait 420')
            _print_fetched_report(p1_backup, p1_text, meta1, show_full=False, depth="ultra", url_audit=p1_url_audit)
        return

    if wait_sec > 0:
        rep_path = resolve_report_path(req_id, cfg)
        ok, meta, err = _poll_until_fetched(req_id, cfg, rep_path, wait_sec, refresh=True)
        if ok:
            _print_fetched_report(rep_path, rep_path.read_text(encoding="utf-8"), meta, show_full=False, depth=depth)
        else:
            print("STATUS: PENDING")
            if err:
                print(f"SYNC_WARNING: {err}")
            print(f'RESUME_HINT: python "{Path(__file__)}" fetch --id {req_id} --wait 420')
        return

    print(
        f'NEXT: 4~8분 후 `python "{Path(__file__)}" fetch --id {req_id} --wait 0` '
        f'(또는 대기 시 `--wait 720`)으로 결과를 회수하세요.'
    )


SUMMARY_HEADING_RE = re.compile(
    r"(결론|요약|추천|플랜\s*B|차선책|Kill-Test|3티어|Triage|미확인|충돌|한계|출처|참고|검증\s*메타데이터|audit|summary|conclusion|unresolved|source|url)",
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
    ok, fetch_meta, last_sync_err = _poll_until_fetched(args.id, cfg, report_path, max_wait, refresh=args.refresh)
    if ok:
        full_text = report_path.read_text(encoding="utf-8")
        _print_fetched_report(report_path, full_text, fetch_meta, show_full=args.full)
        return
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
        choices=["standard", "deep", "ultra"],
        default="deep",
        help="조사 강도: ultra(2-Pass 클린 반증·3티어 QA·404 대체, 5h 2회 조건 풀파워), deep(기본, 고밀도 1-Pass 18~24회), standard(빠른 교차검증)",
    )
    p_send.add_argument(
        "--wait",
        type=int,
        default=0,
        help="발송 후 자동 대기·회수 초(--depth ultra에서 지정 시 Pass 1->404검수->Pass 2까지 원스톱 자동 실행)",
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
