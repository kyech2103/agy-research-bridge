# Self-check for Gmail redirect unwrapping, synthetic http:// cleanup,
# timing telemetry, v2 Canary/URL filtering, and compact summary extraction:
#   python -I tests/test_web_research.py
import importlib.util
import pathlib

SCRIPT_PATH = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "web_research.py"
spec = importlib.util.spec_from_file_location("web_research", SCRIPT_PATH)
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)

# 1. Gmail redirect URL unwrapping & synthetic http:// cleanup tests
c = w._clean_draft_body
assert (
    c(
        "폼(`https://www.google.com/url?q=https://forms.gle/AbCdEfExample123%2560)%25EC%259D%2584&source=gmail&ust=1796379873893000&sa=E 직접"
    )
    == "폼(`https://forms.gle/AbCdEfExample123`)을 직접"
)
assert (
    c("[x](https://www.google.com/url?q=https://a.dev/p&source=gmail&ust=1&usg=AOv-Vaw1) next")
    == "[x](https://a.dev/p) next"
)
assert c("see https://www.google.com/url?q=https://b.dev/q) end") == "see https://b.dev/q) end"

# Bare domains / paths / CIDRs auto-linkified by Gmail as q=http://...
assert (
    c(
        "도메인 `https://www.google.com/url?q=http://api.example.com&source=gmail&ust=1&sa=E`, "
        "`*.https://www.google.com/url?q=http://cdn.example.net&source=gmail&ust=1&sa=E`"
    )
    == "도메인 `api.example.com`, `*.cdn.example.net`"
)
assert (
    c("문서(`https://www.google.com/url?q=http://docs.example.org/guide/config%60&source=gmail&ust=1&sa=E)")
    == "문서(`docs.example.org/guide/config`)"
)
assert (
    c("루프백(`https://www.google.com/url?q=http://127.0.0.0/8%60&source=gmail&ust=1&sa=E)")
    == "루프백(`127.0.0.0/8`)"
)

# Legitimate explicit-port and localhost HTTP URLs must be preserved
assert (
    c('proxy "https://www.google.com/url?q=http://proxy.internal:8080&source=gmail&ust=1&sa=E"')
    == 'proxy "http://proxy.internal:8080"'
)
assert (
    c("dev https://www.google.com/url?q=http://localhost:3000/api&source=gmail&ust=1&sa=E ok")
    == "dev http://localhost:3000/api ok"
)
assert (
    c("local https://www.google.com/url?q=http://localhost/health&source=gmail&ust=1&sa=E ok")
    == "local http://localhost/health ok"
)

# Defensive residual patterns
assert c("allow *.http://example.com and http://10.0.0.0/8") == "allow *.example.com and 10.0.0.0/8"

# 2. Timing formatting test
t_ok = w._format_timing("20261204-113012", "Thu, 3 Dec 2026 20:33:08 -0600")
assert "draft_saved=" in t_ok and ("elapsed=2m56s" in t_ok or "sent=" in t_ok)

# 3. Research-mode v2 compact summary + Plan B + 3-Tier QA + audit metadata extraction
research_report = """REQUEST_ID: 20261205-111111-P2

## 3줄 핵심 결론 (기준일: 2026-12-05)
- 뼈+살 요약 1 [공식스펙]
- 뼈+살 요약 2 [실전/합의]

## 뼈: 공식 스펙·근본 메커니즘·버전 경계
- 공식 상세

## 살: 실전 장애·커뮤니티 해법·반례
- GitHub 이슈 상세

## 의사결정 매트릭스 및 공식(뼈) vs 실전(살) 갭
| 항목 | 공식 | 실전 |
|---|---|---|
| A | 1 | 2 |

## 검증된 구현 패턴 / 핵심 스니펫
```python
x = 1
```

## 플랜 B (Zero-Shared-SPOF 차선책) 및 5분 Cheapest Kill-Test
- 플랜 B 실행 요약

## 반례·실패 시나리오 및 주의 함정
- [ ] 함정 [공식스펙]

## 미확인 / 출처 간 충돌 / 벤더 주장 분리
- 벤더 주장 1건 [벤더주장]

## 1차 출처 URL (공식 + 실전/커뮤니티)
- https://example.com/official | QUOTE:"this is a verbatim quote over five words"

## 검증 메타데이터
- `AUDIT_COUNTS`: R1_search=5, R1_read=8, R2_search=3, R2_read=5, blocked_replaced=1
- AUDIT_R2_VERIFIED: 환경변수 철자 원문 대조 완료
- AUDIT_UNVERIFIED_DROPPED: 벤더 마케팅 수치 분리

## 3티어 독립 검증 리포트 (Pass 2 Triage QA)
- [SUPPORTED] 통과 요약
"""
r_sum, r_omit = w._extract_summary(research_report)
assert "## 3줄 핵심 결론" in r_sum
assert "## 플랜 B (Zero-Shared-SPOF 차선책)" in r_sum
assert "## 3티어 독립 검증 리포트" in r_sum
assert "## 미확인 / 출처 간 충돌 / 벤더 주장 분리" in r_sum
assert "## 1차 출처 URL" in r_sum
assert "## 검증 메타데이터" in r_sum and "AUDIT_COUNTS" in r_sum
assert "공식 상세" not in r_sum and "GitHub 이슈 상세" not in r_sum and "x = 1" not in r_sum
assert len(r_omit) == 5

# 4. Reason-mode report summary extraction
reason_report = """REQUEST_ID: 20261205-222222

## 3줄 핵심 결론 (기준일: 2026-12-05)
- 설계안 C 채택 [추론]

## 1. 확보된 핵심 근거 (뼈=공식 제약 + 살=실전 선례)
- 공식 제약 원문

## 2. 채택 설계안·근본 메커니즘 및 핵심 로직/스니펫
```python
def solve(): pass
```

## 3. 기각된 대안·트레이드오프 매트릭스 및 Zero-Shared-SPOF 플랜 B
| 안 | 이유 |
|---|---|
| A | 손실 |

## 4. Red-Team 반례 공격·Round 2 반증 및 5분 Cheapest Kill-Test
- [ ] 반례 1 [실전/합의]

## 미확인 / 출처 간 충돌 / 벤더 주장 분리
- 정량 벤치마크 미확인

## 1차 출처 URL (공식 + 실전/커뮤니티)
- https://example.com/spec

## 검증 메타데이터
- AUDIT_COUNTS: R1_search=4, R1_read=5, R2_search=3, R2_read=4, blocked_replaced=0
- AUDIT_R2_VERIFIED: 데드락 반증 후 설계 수정
- AUDIT_UNVERIFIED_DROPPED: 없음
"""
rs_sum, rs_omit = w._extract_summary(reason_report)
assert "## 3줄 핵심 결론" in rs_sum
assert "## 미확인 / 출처 간 충돌 / 벤더 주장 분리" in rs_sum
assert "## 검증 메타데이터" in rs_sum
assert "def solve" not in rs_sum and len(rs_omit) == 2

# 5. Fallback when report has no standard headings
fallback, fb_omitted = w._extract_summary("plain text " * 300)
assert len(fallback) <= 2060 and "truncated" in fallback and fb_omitted == []

# 6. v2 Canary check tests (PASS, backticked AUDIT_COUNTS, WARN, SKIP_STANDARD)
good_body = (
    "본문 " * 900
    + "\nhttps://a.example.com/1 https://b.example.com/2 https://c.example.com/3 https://d.example.com/4\n"
    + 'QUOTE:"exact five words from primary source"\n'
    + "`AUDIT_COUNTS`: R1_search=5, R1_read=8\n"
)
ok_c, msg_c = w._check_canary(good_body, depth="deep")
assert ok_c and msg_c.startswith("PASS(") and "quotes=1" in msg_c

ok_bad, msg_bad = w._check_canary("too short", depth="ultra")
assert (not ok_bad) and "short(" in msg_bad and "missing_AUDIT_COUNTS" in msg_bad

ok_std, msg_std = w._check_canary("short", depth="standard")
assert ok_std and msg_std == "SKIP_STANDARD"

# 7. v2 Offline URL SSRF filter & HTTP status classification tests (zero network calls)
audit_offline = w._verify_urls_http(
    "ignore https://... and http://localhost:3000/test and http://127.0.0.1:8080/x "
    "and http://192.168.1.1/admin and http://10.0.0.5/secret and http://172.16.0.2/a "
    "and http://169.254.169.254/latest/meta-data/ and http://[::1]:8080/p "
    "and https://router.local/ui and http://svc.internal/health",
    max_urls=10,
)
assert audit_offline["checked"] == 0 and audit_offline["dead"] == []
assert w._is_public_http_host("https://github.com/openai/openai-python", resolve_dns=False) is True
assert w._is_public_http_host("http://192.168.0.1/status", resolve_dns=False) is False
assert w._is_public_http_host("http://169.254.169.254/latest/meta-data/", resolve_dns=False) is False
assert w._is_public_http_host("http://[::1]/", resolve_dns=False) is False
assert w._classify_http_error_code(404) == "dead"
assert w._classify_http_error_code(410) == "dead"
assert w._classify_http_error_code(500) == "restricted"
assert w._classify_http_error_code(502) == "restricted"
assert w._classify_http_error_code(503) == "restricted"
assert w._classify_http_error_code(403) == "restricted"
assert w._classify_http_error_code(429) == "restricted"

# 8. v2 Mode anchors & Pass 2 prompt builder
m_cnt, anchor_r = w._build_mode_anchor("research", "ultra", "2026-12-05")
assert m_cnt == 18 and "Soft-Deadline Circuit Breaker" in anchor_r and "Zero-Shared-SPOF" in anchor_r
p2_body = w._build_pass2_body(
    "20261205-111111-P2",
    "2026-12-05",
    "gmail_draft",
    "research",
    "테스트 질문",
    research_report,
    {"checked": 1, "ok": 0, "restricted": 0, "dead": [("https://example.com/dead", "404")]},
    "PASS(chars=3000, urls=4, quotes=1)",
)
assert "RESEARCH_DEPTH: ultra_pass2" in p2_body and "https://example.com/dead" in p2_body

print("OK")
