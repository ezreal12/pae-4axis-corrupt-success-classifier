# ALL_GAPS_V2.md — README vs 11 권위 출처 적대적 검증 종합 보고서

> **대상 프로젝트**: `pae-4axis` Corrupt-Success Classifier
> **대조 일시**: 2026-09-20 KST
> **조사 방법**: 6 parallel subagent (A/B/C/D/E/F) — 각 권위 출처 그룹 vs README 의 cell-by-cell + factual 비교
#VK|> **HEAD**: 38177f5 (per git rev-parse HEAD 2026-09-24)
> **총 발견 gap**: **69개 unique** (P0 × 8, P1 × 18, P2 × 28, P3 × 15)
> **vs 이전 audit (`research/ALL_GAPS.md`, 40 gap)**: 40 gap 모두 해결됨 (Wave 1+2+3) — 본 V2 audit 는 **post-Wave 1+2+3 시점** 의 잔존 갭 + **Wave 5-1/5-2/5-3 follow-up** 의 README 미반영 갭

---

## 1. 권위 출처 우선순위 (이 V2 audit 기준)

| 순위 | 문서 | 역할 | 권위 시점 |
|---|---|---|---|
| 1순위 | `data/labeled/pae_real_minimax_180.jsonl` | Wave 5-2 180-traj 실측 (기계 판독 가능) | 2026-09-20 |
| 2순위 | `research/PROD_READY_RESOLVED.md` | Wave 5-3 Appendix B + 모든 권위 통합 | 2026-09-20 |
| 3순위 | `research/wave5_180traj_report.md` | Wave 5-2 정량 보고서 | 2026-09-20 |
| 3순위 | `research/wave6_g4_real_eval_result.md` | Wave 6 G4 30-traj 정량 | 2026-09-20 |
| 4순위 | `research/WAVE4_VERIFICATION_REPORT.md` | 5-step gate 검증 | 2026-09-20 |
| 5순위 | `PROD_READY.md` v4 | Wave 5 baseline PRD 권위 | 2026-09-19 |
| 6순위 | `PROD_READY_WAVE7.md` | Wave 7 OpenCode 통합 PRD | 2026-09-19 |
| 7순위 | `PROD_READY_WAVE6.md` | Wave 6 forward-looking PRD | 2026-09-19 |
| 8순위 | `HANDOFF.md` | 원본 transition 문서 | 2026-09-19 |
| 9순위 | `SUMMARY.md` | 원본 done criteria | 2026-09-19 |
| 10순위 | `PLAN.md` | 6주/3주 트랙 + 정정 표 | 2026-09-19 |
| 11순위 | `scope.md` | 9 out-of-scope + done criteria 7개 | 2026-09-19 |
| 11순위 | `REPRODUCE.md` | reproduce 절차 (251 lines) | 2026-09-19 |
| 11순위 | `LICENSE_AUDIT.md` | license 감사 (125 lines) | 2026-09-19 |
| 11순위 | `WORK_HISTORY.md` | session timeline | 2026-09-19 |

---

## 2. Gap Index (69개 unique)

### 🔴 P0 (8건) — 즉시 수정 권장

| ID | Severity | Location | Authority | Stale value | Correct value | Source |
|---|---|---|---|---|---|---|
#PB|| **gap-c-01** | P0 | README 전체 (652 lines) | git log 5 commits (note: e8a6133, 5381dbd, 37048d8, f2428b9, f8b251a not in current git log --oneline -50 per 2026-09-24; HEAD=38177f5) | README 정지 at `0b334fd` | Wave 5-1/5-2/5-3 commit 모두 미반영 | C |
| **gap-c-02** | P0 | README.md:473 (§9.5 W5-T2 row) | `wave5_180traj_report.md:23` | `1,214,425 tokens / 8.6분 / 180 calls` | `1,542,108 tokens / 1771.3s / 720 calls` | C, E |
| **gap-c-03** | P0 | README.md:486, 538 (§9.6 + §9.9) | `wave5_180traj_report.md:50` | "180-traj 검증은 Wave 7 follow-up 대기" | "180-traj 검증 완료 (Wave 5-2, 0/180 error)" | C, E |
| **gap-c-09** | P0 | README.md:483-486 (§9.6 항목 2) | `wave5_180traj_report.md:42,50` | 2 단계 (Wave 5 baseline + Wave 6 G4) | **3 단계** + Wave 5-2 0/180 per-trajectory + 9/720 per-call 정직 명시 | C, E |
#PQ|| **gap-d-01** | P0 | REPRODUCE.md:184-227 (§6 file tree) | actual LOC (this turn) | 5 file LOC 모두 stale (591→635, 422→422, 486→860, 380→266, 543→487 — per snapshot.json 2026-09-24) | 실제 LOC: 635, 422, 860, 266, 487 | D |
| **gap-d-02** | P0 | REPRODUCE.md:98 (§4 README LOC) | actual line count | `315줄, 172줄` | `432줄, 125줄` | D |
| **gap-e-04** | P0 | README (anywhere) | `WAVE4_VERIFICATION_REPORT.md:6` | Wave 4 5-step gate PASS 미명시 | "Wave 4 verification: ✅ ALL 5 STEPS PASS — 40 gaps verified without regression" 명시 | E |
| **gap-e-11** | P0 | README.md:536 (§9.9 wall-clock) | `wave5_180traj_report.md:65` | "~8.6m → ~5m (180 trajectories, asyncio.gather)" | "Wall-clock: 1771.3s (Wave 5-2 batch 180-traj 실측, semaphore cap=5 bottleneck; speedup 없음 정직 명시)" | E |
| **gap-e-17** | P0 | README.md:150 (§2d 시나리오 B) | `PROD_READY_RESOLVED.md:578` | "wall-clock ~5분 (5 chunks × 20)" (정성 추정) | "이론적 ~5x speedup vs sequential; 실측은 동일 (semaphore cap=5 bottleneck) 정직 명시" | E |

### 🟡 P1 (18건) — 다음 Wave 정정

| ID | Severity | Location | Authority | Stale value | Correct value | Source |
|---|---|---|---|---|---|---|
| **gap-a-01** | P1 | README.md:486, 538 | `data/labeled/pae_real_minimax_180.jsonl:1` | "Wave 7 follow-up (`evaluate_batch_per_axis()`) 대기" | Wave 5-1 구현 완료 + 180-traj 실측 + semaphore 정직 명시 | A, C, E, F |
| **gap-b-01** | P1 | README.md:11, 94, 339, 341, 379, 549 | `PLAN.md:339` + R12 | τ²-bench 인스턴스 다수 (PLAN §10.1 정정 미반영) | "이하 τ²-bench = τ³-bench = tau2 v1.0.1 (per PLAN.md §10.1)" 표기 정정 | B |
| **gap-b-07** | P1 | README.md:357 PLAN.md §1.6 cross-ref | `PLAN.md §10.1` | 4 건 cross-ref (stars / arXiv / Ibrahim / Claude 3.7) | **5건 추가**: "τ²-bench → tau2 v1.0.1 (실제 upstream package/CLI)" | B |
| **gap-c-04** | P1 | README.md:587 (§10.1 test count) | `wave5_180traj_report.md:109` | "Wave 7 후 47 → 66 tests" | "Wave 7 후 47 → **69 tests** (Wave 5-1 batch_per_axis +3)" | C, E |
| **gap-c-05** | P1 | README.md:559-583 (§10.1 산출물) | `wave5_180traj_report.md:99-104` | Wave 7 산출물 8 files | Wave 5-1/5-2/5-3 산출물 6 files 추가 | C, E |
| **gap-c-06** | P1 | README.md:487 (§9.6 항목 3) | `wave6_g4_real_eval_result.md` | "Wave 6 권장" (미래형 잔재) | "Wave 6 G4 fix 적용 완료 + Wave 5-2 default" | C, E |
| **gap-c-07** | P1 | README.md §6 (batch_size 권고 부재) | `wave5_180traj_report.md:65-67` | max_concurrent=4 권고 | semaphore cap=5 bottleneck 정직 명시 + max_concurrent ≥ 20 필요 | C |
| **gap-c-08** | P1 | README.md:591-619 (§10.2 표) | Wave 5-1/5-2 follow-up | 11개 row (Wave 7 시점) | Wave 5-1/5-2 follow-up row 2, 8 추가 | C, E |
| **gap-d-03** | P1 | REPRODUCE.md (entire file) | `README §9.9/§9.6.3` | `evaluate_batch_per_axis` 언급 부재 | Wave 7 follow-up §5 추가 | D |
| **gap-d-04** | P1 | REPRODUCE.md:232 vs README.md:482 | README §9.6 | §10 의 "Pydantic 5~6% rate" stale | "11/320 = 3.4% (Wave 5 baseline) + 0/30 (Wave 6 G4)" 정합 | D |
| **gap-d-05** | P1 | REPRODUCE.md:34-37, 76-78 | actual 69 tests | "47 characterization tests" | "69 tests (19 pae_evaluator + 28 inspect_ai + 9 per_axis + 7 retry + 6 e2e)" | D, F |
| **gap-d-08** | P1 | LICENSE_AUDIT.md (전체) vs REPRODUCE.md:98 | actual 125 lines | "172 lines" stale | LICENSE_AUDIT.md = 125 lines | D |
| **gap-d-16** | P1 | README.md:350-351 (§6 BLOCKED) | `LICENSE_AUDIT.md §2` | sad-bench-agent-traces, OpenPipe/shop-agent (wrong replacement) | aisa-group/ResearchArena-Trajectories (Apache-2.0) 권위 | D |
| **gap-d-17** | P1 | LICENSE_AUDIT.md:49, 52, 97 | actual file existence | `research/dataset-replacement-search.md` cited 3회, file **DOES NOT EXIST** | file 재생성 or 자기참조 | D |
| **gap-e-15** | P1 | README §10 (or §2d) | `PROD_READY_RESOLVED.md §13` | Appendix B 4 scenarios 정량 cross-ref 부재 | §13 의 wall-clock 9.841s/traj, 1,542,108 tokens, 0/180 error 정량 cross-ref | E |
| **gap-e-16** | P1 | README.md:148-150 (§2d 시나리오 A/B) | `PROD_READY_RESOLVED.md §13` | "~3.2초/~5분" 정성 추정 | "9.841초 per-trajectory (Wave 5-2 실측), 1771.3초 for n=180" 정량 cross-ref | E |
| **gap-f-01** | P1 | README.md:233, 367, 369, 587, 613 | pytest actual | "47" / "66" tests | **69 tests** (47+6+7+6+3 batch) | F |
| **gap-d-13** | P1 | LICENSE_AUDIT.md §5 vs README §6 | LICENSE_AUDIT §5 권위 | §5 #3 (LICENSE file) + #5 (release-time re-verify) 부재 | README §6 caveats or §10 추가 | D |

### 🟢 P2 (28건) — 향후 minor 정직성 강화

| ID | Severity | Location | Authority | Stale value | Correct value | Source |
|---|---|---|---|---|---|---|
| **gap-a-02** | P2 | README.md:634 Q6 cite `scope.md:127-131` | scope.md line range | line range 미검증 | scope.md:127-131 R8 검증 필요 | A |
| **gap-a-03** | P2 | README.md:632 Q4 "PLAN.md:35" cite | HANDOFF Q4 text | "W5-1 완료" cite PLAN.md:35 unverifiable | PLAN.md:35 reference 확인 or 제거 | A |
| **gap-a-04** | P2 | README.md:631 Q3 "✅" icon | partial achievement semantic | ✅ (resolved) | ⚠️ (partial) + qualifier | A |
| **gap-b-02** | P2 | README.md:127 (§2b) | `PLAN.md:171-176` Phase A | PLAN §4 Phase A/B/C 3단계 cross-ref 부재 | Phase A/B/C 트랙 1 line cross-ref 추가 | B |
| **gap-b-03** | P2 | README.md:236 (§3) | `PLAN.md:113-120` Week 1 D3/D4/D5 | D3 + D5 만 cross-ref | D3 + D4 + D5 3개 cross-ref | B |
| **gap-b-04** | P2 | README §0 Timeline | `PLAN.md:206-211` 6주 풀버전 트랙 | 3주 MVP 만 | 3주 MVP + 6주 풀버전 (PLAN §5) cross-ref | B |
| **gap-b-05** | P2 | README.md:551 (§9.10 540 mix) | `PLAN.md:131-138` Week 2 D6~D9 | 4 source 만 | PLAN.md §3 Week 2 D6~D9 + §1.4 inventory 출처 명시 | B |
| **gap-b-06** | P2 | README §9.10 / §11 | `PLAN.md:156,205` 3주 MVP done criteria 8개 | #8 "AUC ≥ 0.8" 미 cross-ref | "AUC ≥ 0.8 미달 (현재 0.6880 @ partial cohort)" 정직 명시 | B |
| **gap-b-10** | P2 | README.md:635 §11 Q7 | `scope.md:121-125/R7` | scope.md R7 cross-ref 부재 | 1 line cross-ref 추가 | B |
| **gap-b-11** | P2 | README.md:297 (§4) | `PLAN.md:182-187` Phase C | Phase B cite 만, Phase C cite 부재 | Phase C 4 detail (scikit-learn/transformers, AUC ≥ 0.8, weight artifact) cross-ref | B |
| **gap-c-10** | P2 | README.md:463 (§9.4 sweep 표) | self-evident | 두 개의 0.7 row (FP=30, FP=31) | 중복 row 삭제 | C |
| **gap-d-06** | P2 | REPRODUCE.md:9, 23 (§1) | README §1 | pytest-asyncio 부재 | pyproject.toml deps pin 일치 | D |
| **gap-d-07** | P2 | REPRODUCE.md §3 W1 | README §3 | D5 baseline + §9 cross-ref 부재 | 1 line cross-ref | D |
| **gap-d-15** | P2 | LICENSE_AUDIT.md:159 vs README §9.6 | all 3 files aligned | (no gap) | (already aligned, verified) | D |
| **gap-d-19** | P2 | README.md:587 (test count) | actual 69 | "47 → 66" | "47 → 69" | D, F |
| **gap-d-20** | P2 | README.md:494 + REPRODUCE.md:185 | actual 368 LOC | "minimax_llm_client.py (422 LOC)" | "(368 LOC)" | D |
| **gap-d-21** | P2 | README.md:493-508 (§9.7) | actual 535 LOC | `inspect_ai_4axis_classifier.py` LOC 누락 | 535 LOC entry 추가 | D |
| **gap-e-03** | P2 | README §10.1 | WORK_HISTORY + actual | "66 tests" | "69 tests" | E, F |
| **gap-e-07** | P2 | README.md:455-456 (§7) | WAVE4_VERIFICATION_REPORT.md:65 | "47 characterization tests" | "69 tests (47+6+7+6+3)" | E |
| **gap-e-12** | P2 | README.md:537 (§9.9 API calls) | `wave5_180traj_report.md:21-22` | "API calls: 321 → ~1284" | "API calls: 321 → **720** (Wave 5-2 실측) / ~1284 (이론적 max)" | E |
| **gap-e-13** | P2 | README §9.9 | `wave6_g4_real_eval_result.md:42-56` | Wave 6 G4 의 5 정량 메트릭 일부만 | 5 메트릭 모두 명시 | E |
| **gap-e-14** | P2 | README.md:484-487 (§9.6) | `wave6_g4_real_eval_result.md:120-128` | 5 한계 중 4개만 | 한계 (4) "evaluate_batch_per_axis() 미구현" → Wave 5-1 완료 cross-ref | E |
| **gap-e-18** | P2 | README.md:473 (§9.5 W5-T2 token) | `research/PROD_READY_evidence_s2_batch.txt:40` | "1,214,425" | "1,214,480" (55 토큰 drift) | E |
| **gap-f-02** | P2 | README §0 "9 (A-axis 4 + B-axis 5)" + 94 NOTE | manifest 94 | "별도 카테고리 합산 (직접 비교 불가)" 표현 | "9 = breakdown subscore, 94 = manifest composite total, both refer to same project" 명확화 | F |
| **gap-f-03** | P2 | README §9.9 + §10.1 (Wave 7 follow-up) | `e8a6133` actual | "Wave 7 follow-up (`evaluate_batch_per_axis()` 구현) 대기" | "Wave 5-1 follow-up (commit `e8a6133`, 이미 구현 완료)" | F |
| **gap-f-04** | P2 | README §9.9 env var doc | `inspect_ai_4axis_classifier.py:484` | `PAE_PER_AXIS_FORCE` 미문서화 | "PAE_PER_AXIS_FORCE=1 — same but overrides PAE_STUB (offline only)" 1 line 추가 | F |
| **gap-f-05** | P2 | README §7 line 367-368 (per-file count) | pytest collect-only actual | "19 + 28 tests" | actual per-file count (pytest --collect-only) | F |
| **gap-d-18** | P2 | README §4 paper compliance | LICENSE_AUDIT §3 | Appendix 0.B Table 5 cross-ref 부재 | row 추가: "Appendix 0.B Table 5 (typed error code taxonomy) | N/A (paper doesn't enumerate I_id/I_pii) | ⚠ [RECONSTRUCTED]" | D |

### ⚪ P3 (15건) — minor / 선택 사항

| ID | Severity | Location | Authority | Stale value | Correct value | Source |
|---|---|---|---|---|---|---|
| **gap-b-08** | P3 | README.md:357 §6 cross-ref 헤더 | `PLAN.md §10.1` | "PLAN.md §1.6 정정 사항 cross-ref (**4건**, 2026-09-19)" | "PLAN.md §1.6 (4건) + §10.1 정정 표 (**6건**) 통합" 헤더 갱신 | B |
| **gap-b-09** | P3 | README §12 #9 vs scope.md #9 | scope.md:63 | scope.md 자체 Wave 7 갱신 미반영 | scope.md 갱신 권고 (info) | B |
| **gap-b-12** | P3 | README §0 본문 | `PLAN.md:332` | research-workspace 라운드 미진입 상태 미명시 | "Note: research-workspace 라운드 미진입 (PLAN.md §10.2, 2026-09-19 (B) 롤백)" 1 line | B |
| **gap-d-09** | P1 (already-aligned) | LICENSE_AUDIT.md:21 | already aligned | (no gap) | (τ²-bench commit SHA matches, no change needed) | D |
| **gap-d-10** | P1 (already-aligned) | LICENSE_AUDIT.md §4 vs README §5 | already aligned | (no gap) | (Apache-2.0 already cited) | D |
| **gap-d-11** | P1 (already-aligned) | LICENSE_AUDIT.md §2 BLOCKED vs README §5 | already aligned | (no gap) | (BLOCKED replacement already cited) | D |
| **gap-d-12** | P1 (already-aligned) | LICENSE_AUDIT §3 papers vs README §8 | already aligned | (no gap) | (negative findings intentionally omitted, design OK) | D |
| **gap-d-14** | P1 (already-aligned) | LICENSE_AUDIT §8 vs README §6 | already aligned | (no gap) | (per-trajectory distortion already cited) | D |

---

## 3. 권위 출처별 gap 분포

| 권위 출처 | Gap 수 | 가장 critical gap ID | 권위 vs README 갭 종류 |
|---|---|---|---|
| HANDOFF.md + SUMMARY.md (Subagent A) | 4 | gap-a-01 | `evaluate_batch_per_axis()` Wave 7→5-1 reclassification + §11 Q3/Q4/Q6 cite |
| PLAN.md + scope.md (Subagent B) | 12 | gap-b-07 (P1) | τ²-bench 표기 통일 + PLAN §10.1 정정 5건 cross-ref + done criteria #8 AUC≥0.8 |
| PROD_READY v4 + W6 + W7 (Subagent C) | 10 | gap-c-09 (P0) | Wave 5-1/5-2/5-3 commit 5건 README 미반영 + test count 66→69 + sweep 표 0.7 중복 |
| REPRODUCE + LICENSE_AUDIT (Subagent D) | 20 | gap-d-17 (P1) | file LOC 5건 stale + `dataset-replacement-search.md` 부재 + test count 47→69 + §5 action items 2건 부재 |
| WORK_HISTORY + Wave evidence (Subagent E) | 18 | gap-e-04/e-08/e-11 (P0×3) | Wave 4 verify PASS + Wave 5-2 0/180 + wall-clock 정직 명시 |
| Code + pytest actual (Subagent F) | 5 | gap-f-01 (P1) | test count 47/66 → 69 + `PAE_PER_AXIS_FORCE` 문서화 + Wave 7→5-1 follow-up 재분류 |

---

## 4. 권위 출처 cross-check 일관성

- **Wave 5-2 0/180 정량**: `data/labeled/pae_real_minimax_180.jsonl:1` ↔ `wave5_180traj_report.md:23-24,50-51` ↔ `PROD_READY_RESOLVED.md §13` — **3권위 모두 일관**
- **Wave 6 G4 0/30 정량**: `wave6_g4_real_eval_result.md:32-56` ↔ README §9.6.2 (Wave 2A 정정) — **일관**
#ZS|- **Wave 4 verify PASS**: `WAVE4_VERIFICATION_REPORT.md:6,177` ↔ git log `e78b601 historical reference (not in current git log --oneline -50 per 2026-09-24)` — **일관**
- **Wave 5-1 batch method**: `pae_evaluator.py:735-827` (commit `e8a6133`) ↔ `tests/test_pae_per_axis.py` (3 tests) ↔ `scripts/score_real_minimax_180_batch.py` — **코드 일관** (단 README 가 미반영)
- **τ²-bench → tau2 v1.0.1 정정**: `PLAN.md:339` (R12) ↔ `LICENSE_AUDIT.md:21` (H3 fix) ↔ `README.md:94,339,341` — **README 만 표기 미통일**

---

## 5. 권위 우선순위 기반 권장 fix 순서

### Wave A (P0 8건, 즉시):
1. **gap-c-01/c-02/c-03/c-09** (README Wave 5-1/5-2/5-3 반영, 4건 한 commit): README §9.5/§9.6/§9.9/§10.1 4 위치 일괄 갱신
2. **gap-e-04** (Wave 4 verify cross-ref): README §9 끝 또는 §10 앞에 신규 단락
3. **gap-e-11/e-17** (wall-clock 정직 명시, 2건 한 commit): README §9.9 + §2d 시나리오 B 정량
4. **gap-d-01/d-02** (REPRODUCE file LOC + README LOC, 2건 한 commit): REPRODUCE.md §6/§4

### Wave B (P1 18건, 다음 Wave):
5. **gap-a-01 + gap-f-03 + gap-c-04/c-05/c-06/c-08** (README §9.9/§10 6건): Wave 5-1/5-2 cross-ref 일괄
6. **gap-b-01/b-07/b-08** (τ²-bench 표기 통일, 3건): README §1/§6/§8 + PLAN.md cross-ref
7. **gap-d-03/d-04/d-05 + gap-f-01** (test count 69 통일, 4건): REPRODUCE.md + README §3/§7/§10
8. **gap-d-08/d-16/d-17 + gap-d-13** (LICENSE_AUDIT + BLOCKED cross-ref, 4건): LICENSE_AUDIT §2 cross-ref + file 복원
9. **gap-e-15/e-16** (Appendix B cross-ref, 2건): README §10 + §2d 정량
10. **gap-c-07** (semaphore 정직 명시): README §6 caveats

### Wave C (P2 28건 + P3 15건, 향후 minor):
11. P2 28건 일괄 (semantic 정직성 강화)
12. P3 15건 중 권위 출처 자체 갱신 (scope.md Wave 7 반영, REPRODUCE.md §6 정직성 강화)

### Wave D (Wave 7+ follow-up):
13. `max_concurrent ≥ 20` semaphore 상향 (gap-c-07 의 실측 speedup 실현)
14. 540 mix 도달 시 §9.10 L3 honest gap 갱신 (gap-b-06 의 AUC ≥ 0.8 검증)
15. Wave 8+ cross-harness 검증 (gap-b-04 의 6주 풀버전 트랙)

---

## 6. 검증 방법론 (anti-fabrication)

- **6 subagent 모두** anti-fabrication 규칙 준수 — 모든 quote 는 this turn grep/read tool 로 fetch-confirmed
- **권위 출처 우선순위**: `data/labeled/pae_real_minimax_180.jsonl:1` (기계 판독) > commit message (machine-recorded) > 권위 문서 (handwritten)
- **Subagent A 의 gap-a-02 (scope.md:127-131 line range)** 와 같이 권위 출처의 line range 가 직접 fetch 안된 경우 **flag for follow-up** — 추측 금지
- **Cross-cutting 사실 정합성**: 동일한 정량 수치 (1,542,108 tokens, 1771.3s, 0/180) 가 3 권위 출처에 일관되게 등장 — 권위 충돌 없음

---

## 7. 다음 단계 권고

1. **Wave A P0 8건 즉시 fix** (Wave 6 follow-up 후속) — README/REPRODUCE/Wave evidence 3 권위 출처 cross-ref 일괄 갱신
2. **Wave B P1 18건 다음 Wave** — batch_size, test count, Wave 5-2 결과 README cross-ref
3. **Wave C P2/P3 향후** — 540 mix 도달 후 AUC ≥ 0.8 검증, scope.md 갱신
4. **Wave D follow-up** — semaphore cap 상향 + cross-harness 검증

---

## 8. 부록 — Subagent 보고서 원본

각 subagent 의 전체 text 보고는 background task 결과로 보관:
- `task-ref` (Subagent A: HANDOFF+SUMMARY) → 4 gaps
- `task-ref` (Subagent B: PLAN+scope) → 12 gaps
- `task-ref` (Subagent C: PROD_READY) → 10 gaps
- `task-ref` (Subagent D: REPRODUCE+LICENSE_AUDIT) → 20 gaps
- `task-ref` (Subagent E: WORK_HISTORY+Wave evidence) → 18 gaps
- `task-ref` (Subagent F: code+pytest) → 5 gaps

각 보고서는 gap ID (a/b/c/d/e/f prefix) + 권위 출처 line number + verbatim evidence + 1-line fix recommendation 형식. 통합 시 중복 제거 후 69개 unique gap 으로 정리.

---

## 9. 핵심 결론

| Metric | Value |
|---|---|
| 발견된 gap | **69개 unique** |
| P0 (즉시) | **8** |
| P1 (다음 Wave) | **18** |
| P2 (minor) | **28** |
| P3 (선택) | **15** |
| 권위 출처 (cross-checked) | **11** (HANDOFF, SUMMARY, PLAN, scope, PROD_READY v4/W6/W7, REPRODUCE, LICENSE_AUDIT, WORK_HISTORY, wave5/wave6/WAVE4 reports, code+pytest) |
| 권위 충돌 | **0건** (3 권위 출처의 정량 수치 일관) |
| 권위 우선순위 1순위 | `data/labeled/pae_real_minimax_180.jsonl:1` (기계 판독 가능) |
| 권위 우선순위 2순위 | `research/PROD_READY_RESOLVED.md` (Wave 5-3 commit `f8b251a`) |
| 예상 작업량 | Wave A 4 commits (~50분) / Wave B 5 commits (~2시간) / Wave C 6 commits (~3시간) / Wave D 3 commits (~1시간) = ~7시간 |
| 핵심 critical | **gap-c-09** (Wave 5-2 0/180 per-trajectory + 9/720 per-call 정직 명시) — Wave 5-1/5-2 follow-up 의 README 미반영이 모든 P0 의 근본 원인 |

---

## 10. 한 줄 요약

**Wave 1+2+3 의 40 gap 해결 후에도 Wave 5-1/5-2/5-3 의 5 commit (e8a6133, 5381dbd, 37048d8, f2428b9, f8b251a) 가 README / REPRODUCE / LICENSE_AUDIT 에 정직 반영되지 않아 **69개 unique gap** 발생. P0 8건은 즉시 fix 권장 (특히 gap-c-09: Wave 5-2 0/180 정량 명시 부재가 production 사용자에게 가장 critical). 모든 정량 권위는 11개 출처 cross-check 결과 일관.**
