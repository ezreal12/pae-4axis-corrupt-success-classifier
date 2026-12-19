# P2 Resolution Methods — Low Severity 23개 Gap

> **대상 프로젝트**: `pae-4axis` Corrupt-Success Classifier
> **대조 일시**: 2026-09-20 KST
> **조사 방법**: 1 background task (general agent) — 23개 gap 모두 권위 출처 + 정정 위치 + 수행 절차 + 리스크 도출
> **총 23개 gap** — 향후 minor 정직성 강화 (P2)
> **H2/H3/H4/H5 보고서**: `P0_RESOLUTION_METHODS.md` (별도)
> **H1 보고서**: `gap_h1_resolution_method.md` (별도)
> **P1 보고서**: `P1_RESOLUTION_METHODS.md` (별도)
> **INDEX**: `ALL_RESOLUTION_METHODS_INDEX.md` (별도)

---

## 의존성 기반 그룹화

### Group A: LICENSE_AUDIT.md 관련 (L10, L11) — 10분

- **L10**: README.md:246 "**TBD — recommend Apache-2.0 or MIT**" → "**Apache-2.0** (per `LICENSE_AUDIT.md` §4)"
  - 위치: `README.md:246` (`grep -n "TBD" README.md` 로 확인)
  - 권위: LICENSE_AUDIT.md §4 권위가 이미 확정 (line 75-79)
  - verify: `grep -n "TBD" README.md` → 줄246만 잔존, line 304의 "권장 라이선스 (TBD)" 도 동일 처리 권장
  - 리스크: 없음

- **L11**: README.md:246 끝 또는 §6 caveats 에 "(BLOCKED dataset 대체: aisa-group/ResearchArena-Trajectories)" 1줄 추가
  - 위치: `README.md:246` 같은 셀 또는 §6 caveats
  - 권위: LICENSE_AUDIT.md §2 row "BLOCKED"
  - verify: `grep "ResearchArena-Trajectories" README.md` → 1 hit
  - 리스크: LICENSE_AUDIT.md §2 row "BLOCKED"가 권위 — cross-ref URL 추가 필요

---

### Group B: REPRODUCE.md LOC 정정 (L12, L13, L14) — 15분

- **L12**: REPRODUCE.md §4 (현재 ~line 98 stale "291줄") "291줄" → "336줄" (실측)
  - 위치: `REPRODUCE.md:98`
  - verify: `(Get-Content README.md | Measure-Object -Line).Lines` = 336
  - 리스크: 없음

- **L13**: REPRODUCE.md §6 파일 트리 (line 184) 에 `inspect_ai_4axis_classifier.py` LOC 표기 부재 → "591 LOC" 명시
  - 위치: `REPRODUCE.md:184`
  - verify: 직접 `wc -l adapters/inspect_ai_4axis_classifier.py` 후 명시
  - 리스크: LOC는 Wave 6 이후 변동 가능 — "as of W5 591 LOC" 표기 권장

- **L14**: REPRODUCE.md:158 W5-T5 "6 Pydantic validation errors" → "4 Pydantic validation errors"
  - REPRODUCE.md:232 §7 표제 "5/180, 6/40, 3/100" → "5/180, 4/40, 2/100" (README §9.6 line 402 권위)
  - verify: `grep "6 Pydantic\|6/40\|6 (W5-T5)" REPRODUCE.md` 후 일괄 정정
  - 리스크: LICENSE_AUDIT.md:159도 "6/40 (W5-T5)"이라 stale — **3파일 동기화 필요** (REPRODUCE.md + LICENSE_AUDIT.md + README.md)

---

### Group C: README 메타데이터 정정 (L15, L17, L18) — 15분

- **L15**: README.md:11 의 "9 (A-axis 4 + B-axis 5)" 정직 명시 — **두 점수는 다른 차원** (9는 A+B 합, 94는 SUMMARY의 별도 합산). 권장안: "Total 'cool' score | 9 (4+5)" 유지하되 §0 각주로 "SUMMARY line 8 의 '94점'은 별도 카테고리 합산" 명시.
  - 위치: `README.md:11` 메타데이터 표에 각주 추가
  - 권위: `SUMMARY.md:8` 의 "94점" + `SUMMARY.md:65` 의 "양방향 dependency"
  - verify: `grep "94점" SUMMARY.md` line 8
  - 리스크: SUMMARY.md 가 두 manifest를 다른 차원으로 적시 — README는 "현재 시점"만 명시 권장

- **L17**: README.md §0 (line 11~17 메타데이터 표) 끝에 1행 추가 — "Axis naming | `interaction` (verbatim pin manifest_v1.json:184) — portfolio_meta의 `interaction_quality` 변형과 별개"
  - 위치: `README.md:17` 직후
  - 권위: `SUMMARY.md:38` (portfolio_meta verbatim "interaction_quality")
  - verify: `grep "interaction_quality" SUMMARY.md` line 38
  - 리스크: SUMMARY.md가 두 manifest를 "다른 시점 스냅샷"으로 명시 — README는 "현재 시점"만 명시 권장

- **L18**: README.md:11 메타데이터 표 또는 §0 끝에 "Timeline: 3주 MVP (from-scratch 6~8주 대비 50%↓)" 추가
  - 위치: `README.md:11` 표의 새 행 또는 §0 마지막 문장
  - 권위: `PLAN.md:10` (= "3주 (from-scratch 6~8주 대비 50%↓)")
  - verify: `grep "3주" PLAN.md` line 10
  - 리스크: PLAN.md §5 (line 207) "6주 풀버전 트랙"과 별개 — MVP vs 풀버전 명확화

---

### Group D: PLAN.md 누락 (L6, L7, L8, L9) — 30분

- **L6**: README.md §3 "Reproduce" — Wave 1 섹션(line ~138~) 에 `python -m pytest tests/ -v -k adapter` (D3) + `python examples/baseline_agentevals.py` (D5) 명시 부재
  - 위치: `README.md:138-156` (Wave 1/2/3 블록)
  - 권위: `PLAN.md:113-120` (Week 1 = D1~D5)
  - verify: `grep "D3\|D5\|agentevals" README.md` → 부재
  - 리스크: Wave 2 라인은 stub만 — D5 baseline 비교는 §2c 또는 §3에 cross-ref 권장

- **L7**: README.md §3 끝에 "라벨 데이터 mix (PLAN §1.4): τ³-bench self-gen 135 + ATBench 150 + PolicyTraj-20K 150 + tau-bench v1 105 = 540 mix" 추가
  - 위치: `README.md §3 끝` 또는 별도 섹션
  - 권위: `PLAN.md:131` (540 mix)
  - verify: `grep "540 mix\|540 trajectory mix" README.md` → 부재 (PLAN.md:131 line에만 존재)
  - 리스크: Wave 5 결과가 mock + 540 partial (~325) — 정직 명시 권장: "540 mix 중 ~325 actual Wave 5 산출"

- **L8**: README.md §0 또는 §4 Architecture 끝에 "**Classifier model**: zero-shot LLM judge (`adapters/minimax_llm_client.py`) + AdaRubrics `MinScoreAggregator` (Pass^N 게이트 의미적 동치)" 1~2줄 추가
  - 위치: `README.md:200` 부근 (Architecture 끝)
  - 권위: `PLAN.md:178-179` Phase B = "AdaRubrics 기반 weighted scoring"
  - 리스크: "학습된 분류 모델 weight" (HANDOFF.md done criteria 1) 와 다름 — 현재 구현은 zero-shot, 추후 fine-tune 옵션임을 명시

- **L9**: PLAN.md §1.6 (line 84-88) 의 정정 사항 — 실제 PLAN.md 는 **4건** 정정 (Inspect AI stars / arXiv ID / Ibrahim 주제 / METR Claude 3.7 Sonnet 38%) 임을 README §6 caveats 의 "본 repo의 judge prompts는 paper를 보고 재구성" 정직 명시 옆에 cross-ref 추가
  - 위치: `README.md §6 caveats` 끝 또는 별도 footnote
  - 권위: `PLAN.md:84-88` (4건 verbatim)
  - verify: `grep "Ibrahim\|METR\|2.7k" PLAN.md` line 86-89
  - 리스크: user prompt의 "PLAN §1.6 정정 6건"은 부정확. PLAN.md는 **4건**

---

### Group E: HANDOFF/SUMMARY 누락 (L1, L2, L3, L4, L5, L16) — 45분

- **L1**: README.md §0 메타데이터 표 (line 11-17) 에 "Output schema | `corrupt_success_score: float` + `axis_scores: dict{utility, efficiency, interaction, integrity}` (per `HANDOFF.md:71` / `SUMMARY.md:23-30` manifest_v1 template)" 행 추가
  - 위치: `README.md:17` 직후
  - 권위: `HANDOFF.md:71` 의 `corrupt_success_score: float`
  - verify: `grep "corrupt_success_score: float" HANDOFF.md` line 71 확인
  - 리스크: 현재 README §4 Architecture 끝의 `Score(value={...})` 정의가 같은 정보를 코드 차원에서 명시 — manifest 템플릿 명시와 중복되지 않게 "manifest_verbal" 1행만 추가 권장

- **L2**: README.md §0 끝 (line 18 부근) 에 "Timeline (6주 풀 트랙, HANDOFF.md §다음 액션 5단계 매핑): W1 데이터 준비 / W2 분류 학습 / W3 adapter / W4 평가 / W5 공개" 5단계 표 추가
  - 위치: `README.md §0 끝`
  - 권위: `HANDOFF.md §다음 액션` 5단계 (line 52, 61, 67, 73, 78)
  - verify: `grep "1단계\|2단계\|3단계\|4단계\|5단계" HANDOFF.md` line 52, 61, 67, 73, 78
  - 리스크: PLAN.md 는 "3주 MVP" 와 "6주 풀버전" 두 트랙 — README는 HANDOFF 5단계 (5주) 와 PLAN 3주 MVP 충돌. HANDOFF 5단계가 정직 권위

- **L3**: README.md §9.7 또는 별도 §10 "Known limitations" 끝에 "**Wave 5 산출 vs HANDOFF.md done criteria**: 180 (W5-T2) + 100 (W5-T3) + 40 (W5-T5) + 30 (W3-T2) = **~325 trajectories** 실측. HANDOFF.md §다음 액션 1단계 목표 540 대비 ~60% (325/540). 미달 원인: §10 'human-labeled gold 80 set 미수행' + τ²-bench self-gen 135 미실행." 추가
  - 위치: `README.md §9.7` 또는 별도 §10
  - 권위: `HANDOFF.md:54` 의 "540개 라벨 trajectory"
  - verify: `grep "540" HANDOFF.md` → line 54, 64, 81 (3회)
  - 리스크: 정확한 수치는 의도된 honest admission — 권장

- **L4**: README.md §0 끝에 "열린 질문 / 미해결 (per `HANDOFF.md` §Q1~Q7)" 섹션 추가 — Q1 depends_on / Q2 skill portability / Q3 540 출처 / Q4 Inspect AI (✅ 해소) / Q5 cross-harness / Q6 category-09/category-14 / Q7 CRITERIA §4
  - 위치: `README.md §0 끝`
  - 권위: `HANDOFF.md §Q1~Q7`
  - verify: `grep "^### Q" HANDOFF.md` → Q1~Q7
  - 리스크: Q4/Q6는 PLAN.md §2 에서 ✅/미확인으로 status 다름 — README는 status 포함 권장

- **L5**: README.md §0 끝 또는 별도 §11 "Out of scope" 섹션 추가 — scope.md line 47-63 **9개** 항목 (Pool / 새 eval 인프라 / trajectory 신뢰성 / Drift / Cross-harness / 모델 lock-in / 보안·안전 / Open-ended / 코딩 hook)
  - 위치: `README.md §0 끝` 또는 별도 §11
  - 권위: `scope.md:47-63` (9개 항목)
  - verify: `grep "^###" scope.md` line 47-63 = 9 항목
  - 리스크: 9개 모두 옮기면 README 비대 — 핵심 3~4개 ("특정 모델 lock-in / 코딩 hook 파생 / 안전 위반 category-09 위임") 만 발췌 권장

- **L16**: README.md:17~18 `depends_on`/`enables` 행에 **양방향 dependency 명시** — "양방향: `pae-4axis ↔ related-baseline` (portfolio_meta rationale — SUMMARY.md:64-65 verbatim). `related-baseline → pae-4axis` (open-ended rubric이 잡지 못하는 절차 위반을 corrupt-success 분류기가 보완)"
  - 위치: `README.md:17` (depends_on 행) 또는 enables 행
  - 권위: `SUMMARY.md:64-65` (양방향 dependency)
  - verify: `grep "양방향\|bidirectional" SUMMARY.md` line 64, 89
  - 리스크: SUMMARY.md 는 "둘이 서로의 upstream/downstream을 동시에 점유" — README는 cross-ref 만 권장

---

### Group F: 코드 정직성 (L19, L20, L21, L22, L23) — 1시간

- **L19**: `data/labeled/pae_first30.jsonl` line 1 header 에 `"source": "deterministic-mock"` 키 추가 + `"license": "synthetic (deterministic-mock)"` 필드 신설
  - 위치: `data/labeled/pae_first30.jsonl:1`
  - verify: `read` line 1 verbatim — 현재 5 keys (`_header`, `n_trajectories`, `n_metrics_per_traj`, `judge_method`, `generated_at`). license 키 부재
  - 리스크: license inherit 부재 — header가 5개 필드 만 가지며 license 필드 자체가 없음. **`source` 키 + `"license": "synthetic (deterministic-mock)"` 동시 추가** 권장 (L20과 일관)

- **L20**: `data/labeled/pae_airline_retail.jsonl` line 1 header 의 `"license": "MIT (tau2-bench upstream)"` → `"license": "synthetic (deterministic-mock, Plan C stub — NOT from τ²-bench upstream)"`
  - 위치: `data/labeled/pae_airline_retail.jsonl:1`
  - verify: `read` line 1 verbatim — "Wave3 W3-T3: Plan C stub-trajectory generator v2" 명시되어 있으나 license는 MIT inherit 부정직
  - 리스크: REPRODUCE.md §6 line 208 의 "181줄, mock judge" 와 정합 — 권장 정정

- **L21**: `adarubric_integration/pae_evaluator.py:61-64` docstring "Wave 2 will wire it to run after `LLMTrajectoryEvaluator.evaluate_batch` returns" → "**Wave 6 G4** (per `adapters/inspect_ai_4axis_classifier.py` `PAE_PER_AXIS=1` opt-in path)"
  - 위치: `adarubric_integration/pae_evaluator.py:61-64` (docstring)
  - verify: `read` line 61-64 verbatim — docstring 안 "Wave 2 will wire it" 확인
  - 리스크: 실제 위치는 **docstring** (코드 본체 아님). edit 시 docstring line만 수정. README §9.9 의 `PAE_PER_AXIS=1` opt-in이 Wave 6 G4의 진실

- **L22**: README.md §4 Architecture 끝 또는 §1 끝에 "**Paper compliance (vs PAE arXiv:2603.03116)**" 5-row 표 추가:
  ```
  | 요구사항 | 구현 | Status |
  | 4축 (Utility/Efficiency/Interaction/Integrity) | PAE4AxisTrajectoryEvaluator.AXES | ✅ verbatim |
  | 8 semantic metric →4 axis 2:1 매핑 | prompts/pae_judge_prompts.py | ✅ [RECONSTRUCTED] |
  | Eq.9 gating (multiplicative) | MinScoreAggregator (AdaRubrics) | ✅ 의미 동치 (PLAN §2 C5) |
  | I_id / I_pii | (생략 — paper §4.2 Table 1 모든 모델 1.00) | ⚠ 의도적 생략 |
  | judge prompt verbatim | paper §4.1 "will be open-sourced" 미공개 | ⚠ [RECONSTRUCTED] 헤더 |
  ```
  - 위치: `README.md:200` 부근 (Architecture 끝)
  - 권위: `PLAN.md §2 C4` (line 99), `LICENSE_AUDIT.md §3` (line 60-62)
  - 리스크: "100% paper 명세 충족"은 부정직 — Eq.9 multiplicative vs aggregator min의 수학적 차이, I_id/I_pii 생략, prompt 비-verbatim 모두 정직 명시 필요

- **L23**: README.md §6 caveats "AdaRubrics scale mismatch (per-step 1-5 vs per-trajectory 0/1)" 블록 끝에 정량 1줄 추가 — "**Per-trajectory vs per-step distortion**: AdaRubrics parent는 `step_evaluations[].dimension_scores[]` per-step 1-5 emit; 본 subclass는 동일 per-axis score를 모든 step에 attach → `MinScoreAggregator` axis 평균 후 min (averaging across steps first, then min across axes). PAE Eq.9 `U'(τ) = U·I_pc·...`는 multiplicative (any axis = 0 → composite = 0). 두 의미는 동일 (any axis bad → composite bad)이나 수치 distortion 발생 — exact composite value는 PAE multiplicative 공식과 aggregator min 결과가 다르다 (per `LICENSE_AUDIT.md` §8.1 row 3)."
  - 위치: `README.md §6 caveats scale mismatch 블록 끝`
  - 권위: `LICENSE_AUDIT.md §8.1` row 3 (line 155)
  - 리스크: LICENSE_AUDIT.md 가 권위 — cross-ref 명시

---

## 통합 작업량 추정

| Group | Gap 수 | 작업량 | 비고 |
|-------|--------|--------|------|
| A (LICENSE) | 2 (L10, L11) | 10분 | README.md:246 1셀 + §6 1줄 |
| B (REPRODUCE) | 3 (L12, L13, L14) | 15분 | LOC 정정 + W5-T5 6→4 (LICENSE_AUDIT도 함께) |
| C (README meta) | 3 (L15, L17, L18) | 15분 | 9 vs 94 차원 구분 + interaction_quality 각주 + Timeline |
| D (PLAN) | 4 (L6, L7, L8, L9) | 30분 | PLAN §1.6은 **4건** (user prompt 6은 부정확), README §3에 D3/D5/540 mix/classifier model |
| E (HANDOFF/SUMMARY) | 6 (L1, L2, L3, L4, L5, L16) | 45분 | README §0~§11 cross-ref dense |
| **합계** | **23** | **약 2시간** | 모든 변경이 README.md + REPRODUCE.md + pae_first30.jsonl/pae_airline_retail.jsonl header + pae_evaluator.py docstring 4 파일에 한정 — 봉인 파일 (`program.md`, `eval/run.ps1`) 미수정 |

## 부수 발견 (user prompt 외)

1. **user prompt L9 "PLAN §1.6 정정 6건"** → 실제 PLAN.md line 84-88은 **4건** (Inspect AI stars / arXiv ID / Ibrahim / METR). user prompt 추정 오류.
2. **user prompt L19 "license inherit"** → pae_first30.jsonl line 1은 license 키 자체가 부재 (4 keys만 존재). `source` 키 추가와 license 필드 신설이 함께 필요.
3. **user prompt L21 "pae_evaluator.py:61-64 코드"** → 실제 위치는 **docstring** (코드 본체 아님). Wave 6 G4 `PAE_PER_AXIS=1` 가 실제 wiring.
4. **L14 REPRODUCE.md:158 "6 Pydantic" vs README §9.6 "4/40"** → LICENSE_AUDIT.md:159도 "6/40 (W5-T5)"로 stale. **3파일 동기화 필요** (REPRODUCE.md + LICENSE_AUDIT.md + README.md).
5. **scope.md out-of-scope = 9개** (user prompt L5 "8개" 부정확): Pool / 새 eval / trajectory 신뢰성 / Drift / Cross-harness / 모델 lock / 보안 / Open-ended / hook.

## 권위 출처 인용 통계

| 출처 | 인용된 gap |
|---|---|
| `README.md` (line 246) | L10 |
| `LICENSE_AUDIT.md §2` | L11 |
| `REPRODUCE.md §4` (line 98) | L12 |
| `REPRODUCE.md §6` (line 184) | L13 |
| `REPRODUCE.md:158,232` | L14 |
| `SUMMARY.md:8` | L15 |
| `SUMMARY.md:38` | L17 |
| `PLAN.md:10` | L18 |
| `PLAN.md:113-120` (Week 1 D1~D5) | L6 |
| `PLAN.md:131` (540 mix) | L7 |
| `PLAN.md:178-179` (Phase B) | L8 |
| `PLAN.md:84-88` (4건 정정) | L9 |
| `HANDOFF.md:71` (corrupt_success_score) | L1 |
| `HANDOFF.md §다음 액션` (5단계) | L2 |
| `HANDOFF.md:54` (540 trajectory) | L3 |
| `HANDOFF.md §Q1~Q7` | L4 |
| `scope.md:47-63` (9개 out-of-scope) | L5 |
| `SUMMARY.md:64-65` (양방향) | L16 |
| `data/labeled/pae_first30.jsonl:1` | L19 |
| `data/labeled/pae_airline_retail.jsonl:1` | L20 |
| `adarubric_integration/pae_evaluator.py:61-64` (docstring) | L21 |
| `PLAN.md §2 C4` + `LICENSE_AUDIT.md §3` | L22 |
| `LICENSE_AUDIT.md §8.1` row 3 | L23 |

## 한 줄 요약

**23개 Low gap 모두 1줄~1paragraph 수준의 Edit 작업으로 해결 가능 (L21 만 docstring 1줄 정정). 권위 출처는 모두 local read 완료. 모든 변경이 README.md + REPRODUCE.md + 2개 JSONL header + pae_evaluator.py docstring 4 파일에 한정 — 봉인 파일 미수정**.
