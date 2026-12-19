# ALL_RESOLUTION_METHODS_INDEX — Gap 수행 방법 통합 INDEX

> **대상 프로젝트**: `pae-4axis` Corrupt-Success Classifier
> **대조 일시**: 2026-09-20 KST
> **조사 방법**: 5 background task 병렬 실행 + 직접 read
> **총 40개 gap** (ALL_GAPS.md 보고서 권위)
> **조사 보고서 5개**:
> - `gap_h1_resolution_method.md` (H1 — 17,433 bytes, agent 자동 작성)
> - `P0_RESOLUTION_METHODS.md` (H2/H3/H4/H5 — 315 lines, 직접 작성)
> - `P1_RESOLUTION_METHODS.md` (M1~M12 — 407 lines, 직접 작성)
> - `P2_RESOLUTION_METHODS.md` (L1~L23 — 227 lines, 직접 작성)
> - 본 INDEX 문서

---

## 1. Priority Matrix (40개 gap)

### 🔴 P0 — 즉시 (5건, ~50분)

| # | Gap | 정정 파일 | 권위 출처 | 보고서 |
|---|---|---|---|---|
| H1 | §9.2 AUC/κ/CM 정정 | README.md:350-358 | PROD_READY.md v4 + evidence | `gap_h1_resolution_method.md` |
| H2 | `prompts/pae_judge_prompts.py` G1 fix 미적용 | 4 files (코드+테스트+README) | G1 보고서 | `P0_RESOLUTION_METHODS.md` |
| H3 | LICENSE_AUDIT.md τ²-bench version 정직성 | LICENSE_AUDIT.md:21 | G2 보고서 | `P0_RESOLUTION_METHODS.md` |
| H4 | spec AXES 정반대 | adarubric-integration-target.md:162-167 | pae_evaluator.py:105-110 + manifest_v1.json:184 | `P0_RESOLUTION_METHODS.md` |
| H5 | §9.9 "theoretical" outdated | README.md:454 | wave6_g4_real_eval_result.md | `P0_RESOLUTION_METHODS.md` |

### 🟡 P1 — 다음 Wave (12건, ~2시간)

| # | Gap | 정정 파일 | 권위 출처 | 보고서 |
|---|---|---|---|---|
| M1 | §9.6 Pydantic Wave 5 baseline 정지 | README.md:402 | PROD_READY.md + wave6_g4_real_eval_result.md | `P1_RESOLUTION_METHODS.md` |
| M2 | §9.6 항목 3 "Wave 6 권장" 갱신 | README.md:403 | wave6_g4_real_eval_result.md | `P1_RESOLUTION_METHODS.md` |
| M3 | §6 caveats "Artifact type 정정" cross-ref | README.md:280 | PROD_READY_WAVE7.md §6.2 | `P1_RESOLUTION_METHODS.md` |
| M4 | §1 τ²-bench "코드 import 무관" 추가 | README.md:97 | G2 보고서 권고 안 #2 | `P1_RESOLUTION_METHODS.md` |
| M5 | §9.10 Wave 7 신규 8개 파일 | README.md §9.10 신규 | PROD_READY_WAVE7.md §부록 A | `P1_RESOLUTION_METHODS.md` |
| M6 | §9.9 score_real_minimax_*.py 미 fix 경고 | README.md:454 끝 | wave6_g4_real_eval_result.md §5.2 | `P1_RESOLUTION_METHODS.md` |
| M7 | §2d PRD W7 §3 시나리오 4개 | README.md §2d 신규 | PROD_READY_WAVE7.md §3 | `P1_RESOLUTION_METHODS.md` |
| M8 | §2d USE WHEN/DO NOT USE 7개 | README.md §2d 신규 | PROD_READY_WAVE7.md §4.1 | `P1_RESOLUTION_METHODS.md` |
| M9 | §11 PRD W7 §6.2 11개 적대적 검증 | README.md §11 신규 | PROD_READY_WAVE7.md §6.2 | `P1_RESOLUTION_METHODS.md` |
| M10 | prompts docstring ↔ AXIS_TO_SUBPROMPTS mismatch | prompts/pae_judge_prompts.py:15-19 | pae_evaluator.py:134-139 | `P1_RESOLUTION_METHODS.md` |
| M11 | 4축 "Interaction Quality" 풀네임 명시 | README.md §4 끝 | HANDOFF.md:29 | `P1_RESOLUTION_METHODS.md` |
| M12 | 평가 모델 GPT-5 vs MiniMax-M3 명시 | README.md §6 끝 | G1 보고서 §A | `P1_RESOLUTION_METHODS.md` |

### 🟢 P2 — 향후 minor (23건, ~2시간)

| # | Gap | 정정 파일 | 권위 출처 | 보고서 |
|---|---|---|---|---|
| L1 | Output schema `corrupt_success_score: float` 명시 | README.md §0 메타데이터 | HANDOFF.md:71 | `P2_RESOLUTION_METHODS.md` |
| L2 | Timeline 6주 풀 트랙 5단계 | README.md §0 끝 | HANDOFF.md §다음 액션 | `P2_RESOLUTION_METHODS.md` |
| L3 | Wave 5 산출 vs HANDOFF 540 갭 보고 | README.md §9.7 끝 | HANDOFF.md:54 | `P2_RESOLUTION_METHODS.md` |
| L4 | 열린 질문 Q1~Q7 명시 | README.md §0 끝 | HANDOFF.md §Q1~Q7 | `P2_RESOLUTION_METHODS.md` |
| L5 | Out of scope 9개 섹션 | README.md §0 끝 | scope.md:47-63 | `P2_RESOLUTION_METHODS.md` |
| L6 | Wave 1 D3/D5 baseline 누락 | README.md §3 Wave 1 | PLAN.md:113-120 | `P2_RESOLUTION_METHODS.md` |
| L7 | 라벨 데이터 540 mix 명시 | README.md §3 끝 | PLAN.md:131 | `P2_RESOLUTION_METHODS.md` |
| L8 | Classifier model zero-shot 명시 | README.md §4 Architecture 끝 | PLAN.md:178-179 | `P2_RESOLUTION_METHODS.md` |
| L9 | PLAN §1.6 정정 4건 cross-ref | README.md §6 caveats 끝 | PLAN.md:84-88 | `P2_RESOLUTION_METHODS.md` |
| L10 | README §5 "TBD" → "Apache-2.0" | README.md:246 | LICENSE_AUDIT.md §4 | `P2_RESOLUTION_METHODS.md` |
| L11 | BLOCKED dataset 대체 후보 | README.md:246 / §6 | LICENSE_AUDIT.md §2 | `P2_RESOLUTION_METHODS.md` |
| L12 | REPRODUCE §8 README LOC "291" → "336" | REPRODUCE.md:98 | 실측 | `P2_RESOLUTION_METHODS.md` |
| L13 | REPRODUCE §6 evidence LOC "591" 명시 | REPRODUCE.md:184 | 실측 | `P2_RESOLUTION_METHODS.md` |
| L14 | REPRODUCE §7 "5/180, 6/40, 3/100" → "5/180, 4/40, 2/100" | REPRODUCE.md:158,232 + LICENSE_AUDIT.md:159 | README §9.6 | `P2_RESOLUTION_METHODS.md` |
| L15 | "94점" vs "9점" 차원 구분 | README.md:11 각주 | SUMMARY.md:8 | `P2_RESOLUTION_METHODS.md` |
| L16 | 양방향 dependency (pae-4axis ↔ related-baseline) | README.md:17-18 | SUMMARY.md:64-65 | `P2_RESOLUTION_METHODS.md` |
| L17 | Axis naming `interaction` 결정 명시 | README.md §0 끝 | SUMMARY.md:38 | `P2_RESOLUTION_METHODS.md` |
| L18 | Timeline 3주 MVP vs 6주 from-scratch | README.md:11 표 | PLAN.md:10 | `P2_RESOLUTION_METHODS.md` |
| L19 | pae_first30.jsonl source 키 + license 필드 | data/labeled/pae_first30.jsonl:1 | 현재 stub 정직성 | `P2_RESOLUTION_METHODS.md` |
| L20 | pae_airline_retail.jsonl license 정직성 | data/labeled/pae_airline_retail.jsonl:1 | 현재 stub 정직성 | `P2_RESOLUTION_METHODS.md` |
| L21 | pae_evaluator.py:61-64 docstring "Wave 2" → "Wave 6 G4" | pae_evaluator.py:61-64 (docstring) | README §9.9 + adapter 변경 이력 | `P2_RESOLUTION_METHODS.md` |
| L22 | Paper compliance 5-row 표 | README.md §4 끝 | PLAN.md §2 C4 + LICENSE_AUDIT.md §3 | `P2_RESOLUTION_METHODS.md` |
| L23 | Per-trajectory vs per-step distortion 정량화 | README.md §6 caveats 끝 | LICENSE_AUDIT.md §8.1 row 3 | `P2_RESOLUTION_METHODS.md` |

---

## 2. 권위 출처 인용 통계 (40개 gap)

| 출처 문서 | 인용된 gap 수 | 카테고리 |
|---|---|---|
| `PROD_READY.md` v4 | 1 (H1) | 🥇 권위 1순위 |
| `research/wave6_g4_real_eval_result.md` | 4 (H5, M1, M2, M6) | 🥉 권위 3순위 (실측) |
| `PROD_READY_WAVE7.md` | 6 (M3, M5, M7, M8, M9, L10) | 권위 |
| `LICENSE_AUDIT.md` | 6 (H3, L10, L11, L14, L22, L23) | 권위 |
| `HANDOFF.md` | 6 (M11, L1, L2, L3, L4, L5) | 🏅 원본 권위 |
| `SUMMARY.md` | 4 (L15, L16, L17, M11) | 🏅 원본 권위 |
| `PLAN.md` | 6 (L6, L7, L8, L9, L18, L22) | 🏅 원본 권위 |
| `REPRODUCE.md` | 3 (L12, L13, L14) | 🏅 원본 권위 |
| `scope.md` | 1 (L5) | 🏅 원본 권위 |
| `research/gap_resolution/G1_pae_i_id_i_pii.md` | 4 (H2, M10, M12, L21) | 🌐 권위 |
| `research/gap_resolution/G2_tau2_pypi.md` | 2 (H3, M4) | 🌐 권위 |
| `adarubric_integration/pae_evaluator.py` | 2 (H2, M10) | 🌐 코드 권위 |
| `manifest_v1.json:184` | 2 (H4, M11) | 🌐 권위 |
| PAE paper (arXiv:2603.03116) §3.2 | 3 (H2, M10, M11) | 🌐 paper 권위 |
| `data/labeled/pae_*.jsonl` (헤더) | 2 (L19, L20) | 데이터 정직성 |

---

## 3. 정정 파일별 통계

| 파일 | 영향 받는 gap 수 |
|---|---|
| `README.md` | **27** (H1, H5, M1, M2, M3, M4, M5, M6, M7, M8, M9, M11, M12, L1, L2, L3, L4, L5, L10, L11, L15, L16, L17, L18, L22, L23, H2 cross-ref) |
| `prompts/pae_judge_prompts.py` | 2 (H2, M10) |
| `adarubric_integration/pae_evaluator.py` | 2 (H2, L21) |
| `tests/test_pae_evaluator.py` | 1 (H2) |
| `LICENSE_AUDIT.md` | 2 (H3, L14) |
| `research/adarubric-integration-target.md` | 1 (H4) |
| `REPRODUCE.md` | 3 (L12, L13, L14) |
| `data/labeled/pae_first30.jsonl` | 1 (L19) |
| `data/labeled/pae_airline_retail.jsonl` | 1 (L20) |
| **합계 (고유 파일)** | **9개 파일** |

---

## 4. 통합 작업량 추정

| Priority | Gap 수 | 작업량 | 보고서 |
|---|---|---|---|
| **P0 (즉시)** | 5 | **~50분** | `gap_h1_resolution_method.md` + `P0_RESOLUTION_METHODS.md` |
| **P1 (다음 Wave)** | 12 | **~2시간** | `P1_RESOLUTION_METHODS.md` |
| **P2 (향후 minor)** | 23 | **~2시간** | `P2_RESOLUTION_METHODS.md` |
| **합계** | **40** | **약 4시간 50분** | (본 INDEX 문서) |

---

## 5. 권위 우선순위 결정 원칙

1. **1순위 권위 = PROD_READY.md v4** (Wave 5 PRD, 적대적 검증 3차 통과)
2. **2순위 권위 = PROD_READY_WAVE6.md** (forward-looking spec)
3. **3순위 권위 = wave6_g4_real_eval_result.md** (실측 결과)
4. **4순위 권위 = HANDOFF.md, SUMMARY.md, scope.md, PLAN.md, REPRODUCE.md, LICENSE_AUDIT.md** (원본 출처)
5. **외부 권위 = PAE paper, AdaRubrics API, τ-bench** (외부 라이브러리)

**권위 충돌 시**: 1순위가 2순위·3순위·4순위보다 권위 있음. 단, **3순위 (실측)** 가 1순위 (사양) 의 "이론적" 표현을 outdated 시킬 수 있음 (예: H5 §9.9 "theoretical" → 3순위 실측 "0/30" 으로 정정).

---

## 6. 조사 보고서 위치 (모두 `research/` 디렉토리)

```
research/
├── ALL_GAPS.md                                  ← 40개 gap 종합 분석 (31,210 bytes, 328 lines)
├── gap_h1_resolution_method.md                 ← H1 cell-by-cell 정정안 (17,433 bytes, agent 자동 작성)
├── P0_RESOLUTION_METHODS.md                     ← H2/H3/H4/H5 (315 lines, 직접 작성)
├── P1_RESOLUTION_METHODS.md                     ← M1~M12 (407 lines, 직접 작성)
├── P2_RESOLUTION_METHODS.md                     ← L1~L23 (227 lines, 직접 작성)
└── ALL_RESOLUTION_METHODS_INDEX.md             ← 본 INDEX (40개 gap 통합 매트릭스)
```

기존 `research/` 디렉토리 (변경 없음):
```
adarubric-integration-target.md (H4 권위 검증용)
cat-feasibility-verdict.md
cat-meta-snippet.md
concept-description.md
cross-eval-workflow.md
cross_eval_real_minimax.md
dataset-replacement-search.md
manifest-entry.md
pae_judge_latency.md
pass_n_threshold_sweep.md (H1 부수 발견 — sweep 표 정정안)
per-project-assessment.md
project-description.md
real_minimax_auc_report.md (H1 권위)
real_minimax_eval_summary.md
tau3-banking-knowledge-timing.md
W6_G4_VERIFICATION.md
wave6_g4_real_eval_result.md (H5/M1/M2/M6/L21 권위)
wave6_g4_real_eval_summary.md
wave6_g4_real_eval_summary_30.md
_wave6_g4_notepad.md
_wave7_notepad.md
```

---

## 7. 권장 실행 순서 (의존성 기반)

### Phase 1 — 즉시 (P0, ~50분)
1. **H1** (§9.2 AUC/κ/CM 정정) — README.md 단독, cell-by-cell 교체
2. **H2** (G1 fix) — 4 파일 변경 (코드+테스트+README), 가장 임팩트 큼 (paper compliance 30% → 75%)
3. **H3** (LICENSE_AUDIT.md τ² version) — 1줄 교체
4. **H4** (spec AXES) — 6-line block 교체
5. **H5** (README §9.9 "theoretical") — 1줄 교체

### Phase 2 — 다음 Wave (P1, ~2시간)
1. **M1 + M2** (§9.6 영역 동시)
2. **M3** (§6 caveats cross-ref)
3. **M4** (§1 τ²-bench)
4. **M5** (§9.10 신규)
5. **M6** (§9.9 opt-in 적용 범위)
6. **M7 + M8 + M9** (§2d·§11 신규 — 동시)
7. **M10** (prompts docstring)
8. **M11** (§4 끝 풀네임)
9. **M12** (§6 끝 GPT-5 vs MiniMax-M3)

### Phase 3 — 향후 (P2, ~2시간)
- Group A (LICENSE) → B (REPRODUCE) → C (README meta) → D (PLAN) → E (HANDOFF/SUMMARY) → F (코드 정직성)

---

## 8. 한 줄 요약

**40개 gap 모두 1줄~1paragraph 수준의 Edit 작업으로 해결 가능 (코드 변경은 H2 + M10 + L21 만, 4 파일에 한정). 권위 출처는 모두 local read 완료. 권위 충돌 없음. 봉인 파일 (`program.md`, `eval/run.ps1`) 미수정**. 약 **4시간 50분** 으로 모든 gap 해결 가능.
