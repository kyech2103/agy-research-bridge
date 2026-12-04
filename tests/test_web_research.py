# Self-check for Gmail redirect unwrapping, synthetic http:// cleanup,
# timing telemetry, and compact summary extraction:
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

# 3. Research-mode compact summary + audit metadata extraction
research_report = """REQUEST_ID: 20261204-111111

## 3줄 핵심 결론 (기준일: 2026-12-04)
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

## 반례·실패 시나리오 및 주의 함정
- [ ] 함정 [공식스펙]

## 미확인 / 출처 간 충돌 / 벤더 주장 분리
- 벤더 주장 1건 [벤더주장]

## 1차 출처 URL (공식 + 실전/커뮤니티)
- https://example.com/official

## 검증 메타데이터
- AUDIT_COUNTS: R1_search=4, R1_read=6, R2_search=3, R2_read=5, blocked_replaced=1
- AUDIT_R2_VERIFIED: 환경변수 철자 원문 대조 완료
- AUDIT_UNVERIFIED_DROPPED: 벤더 마케팅 수치 분리
"""
r_sum, r_omit = w._extract_summary(research_report)
assert "## 3줄 핵심 결론" in r_sum
assert "## 미확인 / 출처 간 충돌 / 벤더 주장 분리" in r_sum
assert "## 1차 출처 URL" in r_sum
assert "## 검증 메타데이터" in r_sum and "AUDIT_COUNTS" in r_sum
assert "공식 상세" not in r_sum and "GitHub 이슈 상세" not in r_sum and "x = 1" not in r_sum
assert len(r_omit) == 5

# 4. Reason-mode report summary extraction
reason_report = """REQUEST_ID: 20261204-222222

## 3줄 핵심 결론 (기준일: 2026-12-04)
- 설계안 C 채택 [추론]

## 1. 확보된 핵심 근거 (뼈=공식 제약 + 살=실전 선례)
- 공식 제약 원문

## 2. 채택 설계안·근본 메커니즘 및 핵심 로직/스니펫
```python
def solve(): pass
```

## 3. 기각된 대안 및 트레이드오프 매트릭스
| 안 | 이유 |
|---|---|
| A | 손실 |

## 4. Red-Team 반례 공격 및 Round 2 반증 검증
- [ ] 반례 1 [실전/합의]

## 미확인 / 출처 간 충돌 / 벤더 주장 분리
- 정량 벤치마크 미확인

## 1차 출처 URL (공식 + 실전/커뮤니티)
- https://example.com/spec

## 검증 메타데이터
- AUDIT_COUNTS: R1_search=3, R1_read=4, R2_search=2, R2_read=4, blocked_replaced=0
- AUDIT_R2_VERIFIED: 데드락 반증 후 설계 수정
- AUDIT_UNVERIFIED_DROPPED: 없음
"""
rs_sum, rs_omit = w._extract_summary(reason_report)
assert "## 3줄 핵심 결론" in rs_sum
assert "## 미확인 / 출처 간 충돌 / 벤더 주장 분리" in rs_sum
assert "## 검증 메타데이터" in rs_sum
assert "def solve" not in rs_sum and len(rs_omit) == 4

# 5. Fallback when report has no standard headings
fallback, fb_omitted = w._extract_summary("plain text " * 300)
assert len(fallback) <= 2060 and "truncated" in fallback and fb_omitted == []

print("OK")
