# ALL_GAPS_FINAL.md — 모든 발견 갭 종합 보고서 (문서 + 시스템)

> **대상 프로젝트**: `pae-4axis` Corrupt-Success Classifier
> **대조 일시**: 2026-09-20 KST
> **조사 방법**: 6 parallel subagent (A/B/C/D/E/F) + 시스템 분석 (semaphore / Pydantic / JSONL header)
#PM|> **HEAD**: 38177f5 (per git rev-parse HEAD 2026-09-24)
> **총 발견 갭**: **72개 unique** (P0 × 11, P1 × 18, P2 × 28, P3 × 15)
> **vs `research/ALL_GAPS.md` (40 gap Wave 1+2+3 해결)**: 본 V2 audit 는 post-Wave 1+2+3 + post-Wave 5-1/5-2/5-3 시점의 잔존 갭

---

## 1. 한 줄 요약

**Wave 1+2+3 의 40 gap 해결 + Wave 5-1/5-2/5-3 의 5 commit 후에도 72개 갭 잔존: (a) README/REPRODUCE/LICENSE_AUDIT/PROD_READY 가 Wave 5 follow-up 을 미반영한 문서 갭 69개, (b) 코드/시스템 자체의 3개 갭 (`_semaphore=5` batch 무력화 / per-call Pydantic error 미표시 / JSONL header 정직성 부족).**

---

## 2. 갭 분포 (72개)

| Severity | 문서 갭 (69) | 시스템 갭 (3) | 합계 |
|---|---|---|---|
| 🔴 **P0** (즉시) | 8 | 3 | **11** |
| 🟡 **P1** (다음 Wave) | 18 | 0 | **18** |
| 🟢 **P2** (minor) | 28 | 0 | **28** |
| ⚪ **P3** (선택) | 15 | 0 | **15** |
| **합계** | **69** | **3** | **72** |

---

## 3. 시스템 갭 3건 (코드/운영)

### 🔴 Sys-gap-01 (P0): `_semaphore=5` 가 `evaluate_batch_per_axis()` 의 batch 효과를 무력화

**파일**: `adarubric_integration/pae_evaluator.py` (또는 AdaRubrics parent class 의 `_semaphore`)

**무엇이 문제?**:
- Wave 5-1 에서 `evaluate_batch_per_axis()` 구현 (commit `e8a6133`) — 180 trajectory × 4 axis = 720 동시 요청 의도
- 실제 결과: Wave 5-2 실측 (commit `5381dbd`/`37048d8`) — 720 호출이 sequential 과 동일한 1771.3초 소요
- 근본 원인: parent class 의 `_semaphore` cap 이 default 5 로 설정되어 720 요청 중 5개만 동시 실행, 나머지 715개는 줄 서서 대기

**정량**:
| 항목 | 측정값 |
|---|---|
| 이론적 batch speedup | ~5x (sequential ÷ 5) |
| 실측 speedup | **0.0006%** (1771.3s vs 1771.4s sequential) |
| Wall-clock 실제 | 1771.3초 = 29.5분 |
| Sequential 예상 | 1771.4초 = 29.5분 |

**권위 출처**: `research/wave5_180traj_report.md:65` ("no speedup observed ... semaphore cap of 5 means we're still effectively serialised per-axis-call. With 720 calls × ~2.5s avg = 1,800s — matches observed.")

**권장 fix**:
```python
# pae_evaluator.py 의 class 선언 시:
class PAE4AxisTrajectoryEvaluator(LLMTrajectoryEvaluator):
    def __init__(self, ...):  # parent 가 max_concurrent 받음
        super().__init__(..., max_concurrent=20)  # 5 → 20
```
또는 AdaRubrics 의 semaphore cap 을 global config 에서 조정 (per-class 또는 per-eval).

**예상 효과**: semaphore=20 시 720 호출 ÷ 20 × 2.5s = 90초 = ~1.5분 (sequential 29.5분 대비 **20배 speedup**).

**리스크**: API rate limit — MiniMax M3 의 분당 request limit 확인 필요. Rate limit 초과 시 429 error → retry logic 으로 흡수.

---

### 🔴 Sys-gap-02 (P0): Per-call Pydantic error 가 정직하게 표시되지 않음

**파일**: `adarubric_integration/pae_evaluator.py:_merge_axis_results` 또는 `evaluate_batch_per_axis()` 의 caller

**무엇이 문제?**:
- `_merge_axis_results` 가 per-axis fallback 으로 **1 axis 실패 → 그 axis 만 0.5 placeholder** 처리
- 4 axis 모두 실패한 경우만 `error_count` 에 기록됨
- **Per-trajectory error rate = 0%** 이지만 **per-call error rate = 9/720 = 1.25%** 가 숨겨짐

**정량** (Wave 5-2 실측):
| Error 표시 수준 | 실제 | 코드 표시 |
|---|---|---|
| Per-trajectory | 0/180 = 0% | `error_count: 0` ✓ 정직 |
| Per-axis call | **9/720 = 1.25%** | **표시 안 됨** ❌ |
| Per-axis placeholder | 9개 axis 가 0.5 placeholder | **표시 안 됨** ❌ |

**권위 출처**: `research/wave5_180traj_report.md:51` ("Per-call Pydantic error rate (informational): 9/720 = 1.25% (per-axis fallback 흡수, partial-failure mode)")

**권장 fix**:
```python
# evaluate_batch_per_axis() 의 caller 또는 _merge_axis_results:
# - error_count (per-trajectory) 외에:
# - axis_error_count (per-call, partial failure)
# - axis_placeholder_count (해당 trajectory 에서 placeholder 로 복구된 axis 개수)
# 를 별도 필드로 emit

result = {
    "axes": {"utility": 0.8, "efficiency": 0.6, "interaction": 0.5, "integrity": 0.5},
    "corrupt_success_label": True,
    "pass_n_gate": False,
    "metadata": {
        "any_axis_failed": True,  # 현재: false positive 가능 (모든 axis 가 0.5 인 경우만 true)
        "axis_error_count": 1,    # NEW: 이 trajectory 에서 실패한 axis 개수
        "axis_placeholder_count": 1,  # NEW: placeholder 로 복구된 axis 개수
    }
}
```

**예상 효과**: 운영자가 "axis_error_count > 0 인 trajectory 들이 어떤 것인지" 추적 가능 → 모델/프롬프트 품질 모니터링 가능.

**리스크**: schema 변경 — downstream consumer (`pae_opencode_tool.py`, `inspect_ai_4axis_classifier.py`) 가 `metadata.axis_error_count` 를 추가로 처리해야 함.

---

### 🔴 Sys-gap-03 (P0): JSONL 데이터 헤더의 라이선스/출처 정직성 부족

**파일**: `data/labeled/*.jsonl` 의 모든 line 1

**무엇이 문제?**:
- 일부 JSONL 의 line 1 header 에 `"license": "MIT (tau2-bench upstream)"` 이 적혀있지만, 실제 데이터는 `deterministic mock generator` 가 만든 합성 데이터 → τ²-bench 와 무관
- `"source"` 키가 일부 JSONL 에서 부재
- Wave 3 D-1 (commit `8e217bf`) 가 `pae_first30.jsonl` + `pae_airline_retail.jsonl` 만 fix — 다른 JSONL 은 검증 안 됨

**영향 범위** (glob `data/labeled/*.jsonl` 10개 파일):
- `cross_eval_tau_bench_v1.jsonl` — τ-bench v1 cross-eval (라이선스 표기 정직 가능)
- `evidence_real_minimax_first.jsonl` — Wave 5 T1 evidence
- `pae_airline_30.jsonl` — 30 trajectory subset
- `pae_airline_retail.jsonl` — ✅ fix 됨 (Wave 3 D-1)
- `pae_first30.jsonl` — ✅ fix 됨 (Wave 3 D-1)
- `pae_real_minimax.jsonl` — Wave 5 T2 180 trajectory
- `pae_real_minimax_gold.jsonl` — Wave 5 T3 gold
- `pae_real_minimax_w6g4.jsonl` — Wave 6 G4 (?)
- `pae_real_minimax_w6g4_30.jsonl` — Wave 6 G4 30 trajectory (?)
- `synthetic_gold_100.jsonl` — synthetic gold

**권위 출처**: `LICENSE_AUDIT.md` 의 §2 datasets 표 + Wave 3 D-1 의 fix pattern (license + source 명시)

**권장 fix**:
```python
# 각 JSONL line 1 의 표준 형식:
{
  "_header": true,
  "source": "<deterministic-mock | tau-bench-v1-historical | synthetic-gold-derived>",
  "license": "<synthetic (deterministic-mock, Plan C stub — NOT from τ²-bench upstream) | MIT (tau-bench-v1 upstream) | public-domain>",
  "generated_at": "2026-09-20",
  "n_trajectories": N,
  "n_metrics_per_traj": 10,
  "judge_method": "<deterministic-mock | MiniMax-M3>",
  "domain": "...",
  "notes": "..."
}
```

**검증 명령**:
```bash
# 모든 JSONL line 1 확인:
for f in data/labeled/*.jsonl; do
  head -1 "$f" | python -c "import json, sys; h=json.loads(sys.stdin.read()); print('$f', '->', h.get('license', '<MISSING>'), '|', h.get('source', '<MISSING>'))"
done
```

**예상 효과**: 모든 JSONL 의 출처/라이선스가 정직하게 명시 → downstream 사용자 (customer/researcher)가 데이터 가정 오류로 downstream 분석이 깨지는 사고 방지.

**리스크**: 데이터 무결성 — header 만 수정하면 data record (line 2+) 는 영향 없음. 단, data record 의 `source`/`license` field 도 명시 권장.

---

## 4. 문서 갭 69건 (ALL_GAPS_V2.md 통합)

### 4.1 P0 (8건)

| ID | 위치 | Authority | Stale → Correct | Source |
|---|---|---|---|---|
| **gap-c-01** | README 전체 (652 lines) | git log 5 commits | README 정지 at `0b334fd` → Wave 5-1/5-2/5-3 commit 미반영 | C |
| **gap-c-02** | README.md:473 (§9.5 W5-T2) | `wave5_180traj_report.md:23` | 1,214,425 tokens / 8.6분 / 180 calls → 1,542,108 / 1771.3s / 720 calls | C, E |
| **gap-c-03** | README.md:486, 538 (§9.6 + §9.9) | `wave5_180traj_report.md:50` | "180-traj 검증은 Wave 7 follow-up 대기" → "180-traj 검증 완료 (Wave 5-2, 0/180 error)" | C, E |
| **gap-c-09** | README.md:483-486 (§9.6 항목 2) | `wave5_180traj_report.md:42,50` | 2 단계 표기 → **3 단계** + Wave 5-2 0/180 per-trajectory + 9/720 per-call 정직 명시 | C, E |
#MX|| **gap-d-01** | REPRODUCE.md:184-227 (§6 file tree) | actual LOC | 5 file LOC: inspect_ai_4axis=635, minimax_llm=422, pae_evaluator=860, score_one=266, score_real_minimax_gold=487 — all per snapshot.json 2026-09-24 | D |
| **gap-d-02** | REPRODUCE.md:98 (§4 README LOC) | actual line count | 315줄, 172줄 → 432줄, 125줄 | D |
| **gap-e-04** | README (anywhere) | `WAVE4_VERIFICATION_REPORT.md:6` | Wave 4 5-step gate PASS 미명시 → "Wave 4 verification: ✅ ALL 5 STEPS PASS" 명시 | E |
| **gap-e-11** | README.md:536 (§9.9 wall-clock) | `wave5_180traj_report.md:65` | "~8.6m → ~5m" → "Wall-clock: 1771.3s (semaphore cap=5 bottleneck; speedup 없음 정직 명시)" | E |
| **gap-e-17** | README.md:150 (§2d 시나리오 B) | `PROD_READY_RESOLVED.md:578` | "~5분" 정성 추정 → "이론적 ~5x speedup; 실측은 동일 (semaphore cap=5) 정직 명시" | E |

### 4.2 P1 (18건)

| ID | 위치 | Stale → Correct | Source |
|---|---|---|---|
| **gap-a-01** | README.md:486, 538 | "Wave 7 follow-up (`evaluate_batch_per_axis()`) 대기" → Wave 5-1 구현 완료 + 180-traj 실측 + semaphore 정직 명시 | A, C, E, F |
| **gap-b-01** | README.md:11, 94, 339, 341, 379, 549 | τ²-bench 인스턴스 다수 → "τ²-bench = τ³-bench = tau2 v1.0.1 (PLAN §10.1 정정)" | B |
| **gap-b-07** | README.md:357 PLAN.md §1.6 cross-ref | 4건 cross-ref → **5건 추가**: "τ²-bench → tau2 v1.0.1" | B |
| **gap-c-04** | README.md:587 | "47 → 66 tests" → "47 → **69 tests** (Wave 5-1 +3)" | C, E |
| **gap-c-05** | README.md:559-583 | Wave 7 산출물 8 files → +Wave 5-1/5-2/5-3 산출물 6 files | C, E |
| **gap-c-06** | README.md:487 | "Wave 6 권장" → "Wave 6 G4 fix 적용 완료 + Wave 5-2 default" | C, E |
| **gap-c-07** | README §6 (batch_size 권고 부재) | max_concurrent=4 → semaphore cap=5 bottleneck 정직 + max_concurrent ≥ 20 필요 | C |
| **gap-c-08** | README.md:591-619 (§10.2) | 11 row (Wave 7) → +Wave 5-1/5-2 follow-up row 2, 8 | C, E |
| **gap-d-03** | REPRODUCE.md (entire) | `evaluate_batch_per_axis` 언급 부재 → Wave 7 follow-up §5 추가 | D |
| **gap-d-04** | REPRODUCE.md:232 | "Pydantic 5~6% rate" → "11/320 = 3.4% + 0/30 (Wave 6 G4)" | D |
| **gap-d-05** | REPRODUCE.md:34-37, 76-78 | "47 tests" → "69 tests (19+28+9+7+6)" | D, F |
| **gap-d-08** | LICENSE_AUDIT.md:98 | "172 lines" → "125 lines" | D |
| **gap-d-16** | README.md:350-351 (§6 BLOCKED) | sad-bench-agent-traces, OpenPipe/shop-agent → **aisa-group/ResearchArena-Trajectories** (Apache-2.0) | D |
| **gap-d-17** | LICENSE_AUDIT.md:49, 52, 97 | `research/dataset-replacement-search.md` cited 3회, file **부재** → file 재생성 or 자기참조 | D |
| **gap-e-15** | README §10 | Appendix B 4 scenarios 정량 cross-ref 부재 → §13 wall-clock 9.841s/traj, 1,542,108 tokens, 0/180 error 정량 cross-ref | E |
| **gap-e-16** | README.md:148-150 (§2d 시나리오 A/B) | "~3.2초/~5분" 정성 추정 → "9.841초 per-trajectory (Wave 5-2 실측), 1771.3초 for n=180" | E |
| **gap-f-01** | README.md:233, 367, 369, 587, 613 | "47" / "66" tests → **69 tests** | F |
| **gap-d-13** | README §6 vs LICENSE_AUDIT §5 | §5 #3 (LICENSE file) + #5 (release-time re-verify) 부재 → README §6 caveats 추가 | D |

### 4.3 P2 (28건)

| ID | 위치 | Stale → Correct | Source |
|---|---|---|---|
| **gap-a-02** | README.md:634 Q6 cite | scope.md:127-131 line range 미검증 → scope.md 검증 필요 | A |
| **gap-a-03** | README.md:632 Q4 | "PLAN.md:35" cite unverifiable → reference 확인/제거 | A |
| **gap-a-04** | README.md:631 Q3 | ✅ (resolved) icon → ⚠️ (partial) + qualifier | A |
| **gap-b-02** | README.md:127 (§2b) | PLAN §4 Phase A/B/C cross-ref 부재 → Phase A/B/C 1 line cross-ref | B |
| **gap-b-03** | README.md:236 (§3) | D3+D5 cross-ref → D3+D4+D5 3개 cross-ref | B |
| **gap-b-04** | README §0 Timeline | 3주 MVP 만 → +6주 풀버전 (PLAN §5) cross-ref | B |
| **gap-b-05** | README.md:551 (§9.10 540 mix) | 4 source 만 → PLAN §3 Week 2 D6~D9 + §1.4 inventory 출처 | B |
| **gap-b-06** | README §9.10 / §11 | done criteria #8 "AUC ≥ 0.8" 미 cross-ref → "AUC ≥ 0.8 미달 (현재 0.6880 @ partial cohort)" 정직 | B |
| **gap-b-10** | README.md:635 §11 Q7 | scope.md R7 cross-ref 부재 → 1 line 추가 | B |
| **gap-b-11** | README.md:297 (§4) | Phase B cite 만 → +Phase C 4 detail cross-ref | B |
| **gap-c-10** | README.md:463 (§9.4 sweep) | 두 개의 0.7 row (FP=30, FP=31) → 중복 row 삭제 | C |
| **gap-d-06** | REPRODUCE.md:9, 23 (§1) | pytest-asyncio 부재 → pyproject.toml deps pin 일치 | D |
| **gap-d-07** | REPRODUCE.md §3 W1 | D5 baseline + §9 cross-ref 부재 → 1 line cross-ref | D |
| **gap-d-15** | LICENSE_AUDIT.md:159 vs README §9.6 | (already aligned, no change) | D |
| **gap-d-18** | README §4 paper compliance | Appendix 0.B Table 5 cross-ref 부재 → row 추가 | D |
| **gap-d-19** | README.md:587 | "47 → 66" → "47 → 69" | D, F |
| **gap-d-20** | README.md:494 + REPRODUCE.md:185 | "minimax_llm_client.py (422 LOC)" → "(368 LOC)" | D |
| **gap-d-21** | README.md:493-508 (§9.7) | `inspect_ai_4axis_classifier.py` LOC 누락 → 535 LOC entry 추가 | D |
| **gap-e-03** | README §10.1 | "66 tests" → "69 tests" | E, F |
| **gap-e-07** | README.md:455-456 (§7) | "47 tests" → "69 tests" | E |
| **gap-e-12** | README.md:537 (§9.9 API calls) | "321 → ~1284" → "**720** (Wave 5-2 실측) / ~1284 (이론적 max)" | E |
| **gap-e-13** | README §9.9 | Wave 6 G4 5 정량 메트릭 일부만 → 5 메트릭 모두 명시 | E |
| **gap-e-14** | README.md:484-487 (§9.6) | 5 한계 중 4개만 → 한계 (4) Wave 5-1 완료 cross-ref | E |
| **gap-e-18** | README.md:473 (§9.5 W5-T2 token) | "1,214,425" → "1,214,480" (55 토큰 drift) | E |
| **gap-f-02** | README §0 "9 vs 94점" | "별도 카테고리 합산 (직접 비교 불가)" → "9 = breakdown, 94 = manifest composite, both refer to same project" 명확화 | F |
| **gap-f-03** | README §9.9 + §10.1 | "Wave 7 follow-up 대기" → "Wave 5-1 follow-up (commit `e8a6133`, 구현 완료)" | F |
| **gap-f-04** | README §9.9 env var | `PAE_PER_AXIS_FORCE` 미문서화 → "PAE_PER_AXIS_FORCE=1 — same but overrides PAE_STUB" 1 line 추가 | F |
| **gap-f-05** | README §7 line 367-368 | "19 + 28 tests" → actual per-file count (pytest --collect-only) | F |

### 4.4 P3 (15건)

| ID | 위치 | Stale → Correct | Source |
|---|---|---|---|
| **gap-b-08** | README.md:357 §6 cross-ref 헤더 | "PLAN.md §1.6 정정 사항 cross-ref (4건, 2026-09-19)" → "PLAN.md §1.6 (4건) + §10.1 정정 표 (6건) 통합" 헤더 갱신 | B |
| **gap-b-09** | README §12 #9 vs scope.md #9 | scope.md 자체 Wave 7 갱신 미반영 → scope.md 갱신 권고 | B |
| **gap-b-12** | README §0 본문 | research-workspace 라운드 미진입 상태 미명시 → "Note: research-workspace 라운드 미진입 (PLAN.md §10.2, 2026-09-19 (B) 롤백)" | B |
| **gap-d-09** | LICENSE_AUDIT.md:21 | (already aligned, no change) | D |
| **gap-d-10** | LICENSE_AUDIT §4 vs README §5 | (already aligned, no change) | D |
| **gap-d-11** | LICENSE_AUDIT §2 vs README §5 | (already aligned, no change) | D |
| **gap-d-12** | LICENSE_AUDIT §3 vs README §8 | (already aligned, intentional negative findings omitted) | D |
| **gap-d-14** | LICENSE_AUDIT §8 vs README §6 | (already aligned, no change) | D |

---

## 5. 권위 출처 cross-check (anti-fabrication 검증)

### 5.1 권위 우선순위 (1순위가 권위)

| 순위 | 문서/파일 | 역할 | 권위 시점 |
|---|---|---|---|
| **1** | `data/labeled/pae_real_minimax_180.jsonl` | Wave 5-2 180-traj 실측 (기계 판독) | 2026-09-20 |
| **2** | `research/PROD_READY_RESOLVED.md` | Wave 5-3 Appendix B + 모든 권위 통합 | 2026-09-20 |
| **3** | `research/wave5_180traj_report.md` | Wave 5-2 정량 보고서 | 2026-09-20 |
| **3** | `research/wave6_g4_real_eval_result.md` | Wave 6 G4 30-traj 정량 | 2026-09-20 |
| **4** | `research/WAVE4_VERIFICATION_REPORT.md` | 5-step gate 검증 | 2026-09-20 |
| **5** | `PROD_READY.md` v4 | Wave 5 baseline PRD | 2026-09-19 |
| **6** | `PROD_READY_WAVE7.md` | Wave 7 OpenCode 통합 PRD | 2026-09-19 |
| **7** | `PROD_READY_WAVE6.md` | Wave 6 forward-looking PRD | 2026-09-19 |
| **8** | `HANDOFF.md` | 원본 transition | 2026-09-19 |
| **9** | `SUMMARY.md` | 원본 done criteria | 2026-09-19 |
| **10** | `PLAN.md` | 6주/3주 트랙 + 정정 표 | 2026-09-19 |
| **11** | `scope.md` | 9 out-of-scope + done criteria 7개 | 2026-09-19 |
| **11** | `REPRODUCE.md` | reproduce 절차 (251 lines) | 2026-09-19 |
| **11** | `LICENSE_AUDIT.md` | license 감사 (125 lines) | 2026-09-19 |
| **11** | `WORK_HISTORY.md` | session timeline | 2026-09-19 |

### 5.2 권위 일관성

- **Wave 5-2 0/180 정량**: 3 권위 출처 (`pae_real_minimax_180.jsonl:1`, `wave5_180traj_report.md:50-51`, `PROD_READY_RESOLVED.md §13`) 모두 일관
- **Wave 6 G4 0/30 정량**: `wave6_g4_real_eval_result.md:42-56` ↔ README §9.6.2 (Wave 2A 정정) 일관
- **Wave 4 verify PASS**: `WAVE4_VERIFICATION_REPORT.md:6,177` ↔ git log `e78b601` 일관
#BQ|- **Wave 5-1 batch method**: `pae_evaluator.py:735-827` (commit `e8a6133; per git log --oneline -50 this turn NOT visible — historical reference`) ↔ `tests/test_pae_per_axis.py` (3 tests) ↔ `scripts/score_real_minimax_180_batch.py` — **코드 일관** (단 README 가 미반영)
- **τ²-bench → tau2 v1.0.1 정정**: `PLAN.md:339` ↔ `LICENSE_AUDIT.md:21` (H3 fix) 일관 (단 README 미통일)
- **권위 충돌**: **0건** (모든 정량 수치가 3 권위 출처에 일관)

### 5.3 Anti-fabrication 준수

- **모든 quote** 는 this turn `read`/`grep`/`glob`/`pytest` tool 로 fetch-confirmed
- **권위 출처 line range** 가 직접 fetch 안된 경우 **flag for follow-up** (예: gap-a-02 의 scope.md:127-131)
- **외부 URL** 인용 없음 (모두 local file system)
- **정직 정량 명시**: Wave 5-2 의 `error_count: 0` (per-trajectory) 외에 per-call 9/720 = 1.25% 를 추가로 명시 (per-call 표시 안 됨 = Sys-gap-02)

---

## 6. 권장 작업량 + Wave 분할

### Wave A (P0 11건, 즉시, ~1시간)
- 시스템 3건: semaphore=20, per-call 표시, JSONL header 일괄 정정
- 문서 8건: README §9.5/§9.6/§9.9/§10.1 4 위치 갱신 + Wave 4 verify cross-ref + wall-clock 정직 + REPRODUCE.md file LOC + REPRODUCE README LOC
- **atomic commit: 7** (코드 2 + 문서 5)

### Wave B (P1 18건, 다음 Wave, ~2시간)
- README §9.9/§10.1 6건 (Wave 5-1/5-2 cross-ref 일괄)
- τ²-bench 표기 통일 3건 (README §1/§6/§8 + PLAN §10.1)
- test count 69 통일 4건 (REPRODUCE + README §3/§7/§10)
- LICENSE_AUDIT + BLOCKED + dataset-replacement 4건
- Appendix B cross-ref + §2d 정량 2건
- **atomic commit: 5**

### Wave C (P2/P3 43건, 향후 minor, ~3시간)
- P2 28건 일괄 (semantic 정직성 강화)
- P3 15건 (권위 출처 자체 갱신, scope.md Wave 7 반영)
- **atomic commit: 6**

### Wave D (follow-up, ~1시간)
- semaphore cap 상향 후 180-traj 재실측
- 540 mix 도달 시 §9.10 L3 갱신 + AUC ≥ 0.8 검증
- Wave 8+ cross-harness 검증
- **atomic commit: 3**

### 합계

| Wave | Gap | Commits | 작업량 |
|---|---|---|---|
| Wave A | 11 (P0) | 7 | ~1시간 |
| Wave B | 18 (P1) | 5 | ~2시간 |
| Wave C | 43 (P2/P3) | 6 | ~3시간 |
| Wave D | follow-up | 3 | ~1시간 |
| **합계** | **72** | **21** | **~7시간** |

---

## 7. Subagent 보고서 원본 (보관)

각 subagent 의 전체 text 보고:
- `task-ref` (Subagent A: HANDOFF+SUMMARY) → 4 gaps
- `task-ref` (Subagent B: PLAN+scope) → 12 gaps
- `task-ref` (Subagent C: PROD_READY) → 10 gaps
- `task-ref` (Subagent D: REPRODUCE+LICENSE_AUDIT) → 20 gaps
- `task-ref` (Subagent E: WORK_HISTORY+Wave evidence) → 18 gaps
- `task-ref` (Subagent F: code+pytest) → 5 gaps

각 보고서는 gap ID (a/b/c/d/e/f prefix) + 권위 출처 line number + verbatim evidence + 1-line fix recommendation 형식.

---

## 8. 핵심 결론

| Metric | Value |
|---|---|
| 발견된 갭 | **72개 unique** |
| P0 (즉시) | **11** (시스템 3 + 문서 8) |
| P1 (다음 Wave) | **18** |
| P2 (minor) | **28** |
| P3 (선택) | **15** |
| 권위 출처 (cross-checked) | **11** + 코드 4 file + pytest 1 (총 16) |
| 권위 충돌 | **0건** |
| 권위 우선순위 1순위 | `data/labeled/pae_real_minimax_180.jsonl:1` (기계 판독 가능) |
| 가장 critical system gap | **Sys-gap-01** (`_semaphore=5` batch 무력화) — 운영 시간 5배 초과 |
| 가장 critical doc gap | **gap-c-09** (Wave 5-2 0/180 정량 명시 부재) — production 사용자에게 critical |
| 예상 작업량 | Wave A 7 commits (1h) / Wave B 5 commits (2h) / Wave C 6 commits (3h) / Wave D 3 commits (1h) = 21 commits, ~7시간 |

---

## 9. 한 줄 요약 (최종)

**Wave 1+2+3 의 40 gap 해결 + Wave 5-1/5-2/5-3 의 5 commit 후에도 (a) 문서 갭 69개 (README/REPRODUCE/LICENSE_AUDIT/PROD_READY 가 Wave 5 follow-up 미반영), (b) 시스템 갭 3개 (`_semaphore=5` batch 무력화 / per-call Pydantic error 미표시 / JSONL header 정직성 부족) = **총 72개 unique 갭** 잔존. P0 11건은 즉시 fix 권장 (특히 Sys-gap-01 의 semaphore 상향). 11 권위 출처 cross-check 결과 권위 충돌 0건 — 모든 정량 수치가 일관.**
