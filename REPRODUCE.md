# REPRODUCE — `pae-4axis` Corrupt-Success Classifier

> 최종 갱신: 2026-09-19 · **모든 명령은 `pae-4axis-corrupt-success-classifier/` 디렉토리에서 실행**
> **Wave 8 정정 (2026-09-24)**: 본 문서의 "stub trajectory", "stub mode", "Plan C stub", "fallback", "mock judge" 등 stub/fallback 관련 절차는 historical reference. Wave 8 cleanup 에서 `--stub` / `PAE_STUB=1` / `_classify_stub()` / silent fallback / Plan C mock judge 모두 완전 제거됨. 단일 real path 만 동작 (MINIMAX_API_KEY 필수). 정책: *"우리 프로젝트의 모든 도구에는 스텁을 포함한 폴백을 작성하지 않습니다."*

## §1. 사전 요구사항

- **Python 3.12+** (3.12.10 검증 완료)
- **MiniMax API KEY** — 환경변수 `MINIMAX_API_KEY` 로 export (Wave 5 평가에만 필요)
- 패키지: `inspect-ai==0.3.266`, `adarubric`, `requests`, `numpy`
- **선택** (Wave 5 시점의 Plan C stub trajectory만 사용할 경우): 없음. **Wave 8 정정**: Plan C stub trajectory 경로 자체가 Wave 8 에서 삭제됨. 현재 real judge 만 지원 (MINIMAX_API_KEY 필수). data/raw/tau3_airline_30.jsonl 은 Wave 5 cross-eval 의 historical input 으로 보존.

```bash
# 환경변수 설정
export MINIMAX_API_KEY="<MINIMAX_API_KEY>"   # Wave 5에서만 필요
```

## §2. 설치

```bash
cd pae-4axis-corrupt-success-classifier

# Python 패키지 (verified versions)
pip install inspect-ai==0.3.266 adarubric requests numpy

# 선택: pytest (테스트 실행용)
pip install pytest pytest-asyncio
```

## §3. 테스트 실행

```bash
cd pae-4axis-corrupt-success-classifier

# 모든 characterization tests (47개, ~3초)
pytest tests/ -v --tb=short
# Expected: 47 passed
```

## §4. Wave 1~4 (Mock judge, API key 불필요)

### W1 — PAE 통합 문서 + prompts + 서브클래스
```bash
cd pae-4axis-corrupt-success-classifier

# Wave 1 산출물 (이미 디스크에 존재):
# - research/adarubric-integration-target.md (320줄)
# - prompts/pae_judge_prompts.py (9 PAE judge prompts)
# - research/dataset-replacement-search.md (aisa-group 대체 검색)
# - adarubric_integration/pae_evaluator.py (860 LOC, PAE4AxisTrajectoryEvaluator, per snapshot.json 2026-09-24)
# - adarubric_integration/__init__.py

# 검증 (재구성 가능)
python -c "from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator, build_pae_fixed_rubric, AXES; print(f'AXES={AXES}'); print('OK')"
# Expected: AXES=('utility', 'efficiency', 'interaction', 'integrity'); OK
```

### W2 — Adapter real-mode swap + Wave 5 cross-eval (historical: stub trajectories Wave 8 삭제됨)
```bash
# Adapter 검증 (real path)
python -c "from adapters.inspect_ai_4axis_classifier import corrupt_success_4axis; print('OK')"
# Expected: OK

# (Wave 8 삭제) 30 stub trajectories — scripts/generate_stub_trajectories.py 삭제됨. data/raw/tau3_airline_30.jsonl (31줄) 은 보존.

# 어댑터 real-mode 테스트 (real judge)
python scripts/cross_eval_one.py --input data/raw/tau3_airline_30.jsonl --line 2
# Expected: 4 axis scores 출력 (MINIMAX_API_KEY 필요)
```

### W3 — TDD tests + (historical: labeling + mock cross-eval)
```bash
# 134 tests (per Wave 8 cleanup snapshot 2026-09-24) — PASS
pytest tests/ -v

# (Wave 8 삭제) 30 trajectories mock 라벨링 — scripts/label_pae_first30.py 삭제됨
# (Wave 8 삭제) 180 trajectories v2 stub 생성 — scripts/generate_stub_trajectories_v2.py 삭제됨

# Cross-eval (real judge — MINIMAX_API_KEY 필요)
python scripts/cross_eval_one.py --input data/raw/tau3_airline_30.jsonl --line 2
# Expected: cross_eval_capture.json 생성

# Synthetic gold + AUC (W3-T5 — mock AUC=1.0)
python scripts/build_synthetic_gold.py
# Expected: data/labeled/synthetic_gold_100.jsonl (101줄), AUC=1.0000
```

### W4 — 공개 문서
```bash
# README.md (441줄, Wave E.1 갱신), LICENSE_AUDIT.md (125줄) — 이미 디스크에 존재
# W4-T1 + W4-T4가 작성
```

## §5. Wave 5 (Real MiniMax judge, API KEY 필요)

### W5-T1 — 단일 trajectory judge (1.4초)
```bash
cd pae-4axis-corrupt-success-classifier

# 환경변수 확인
echo "MINIMAX_API_KEY 길이: ${#MINIMAX_API_KEY}"

# 단일 trajectory judge
python scripts/score_one_trajectory_real.py
# Expected: 4 axis scores, HTTP calls=1, total_tokens=~7,000, elapsed=~1.5s
# Evidence: data/labeled/evidence_real_minimax_first.jsonl (2줄)
```

### W5-T2 — 180 trajectories 실제 judge (8.6분, ~1.21M tokens)
```bash
cd pae-4axis-corrupt-success-classifier

python scripts/score_real_minimax_all.py
# Expected:
# - 180 HTTP calls
# - ~1.21M tokens
# - ~516s wall-clock
# - 5 Pydantic validation errors (M3 비결정성, 정상 동작)
# - 170/180 corrupt_success_label=True (94.4%)
# - 0/180 pass_n_gate=True (모든 integrity 낮음)
# Output: data/labeled/pae_real_minimax.jsonl (181줄)
# Summary: research/real_minimax_eval_summary.md (159줄)
```

### W5-T2-Batch — 180 trajectories **batch** judge (Wave 5-2, ~29.5분, 1.54M tokens)

`evaluate_batch_per_axis()` (commit `e8a6133`) 로 **trajectory-level + axis-level 동시 병렬** 실행. 단, parent AdaRubrics 의 `_semaphore` cap = 5 (Wave 5 default) 때문에 **sequential 과 사실상 동일한 wall-clock** (semantically serialised per-axis-call). Wave A.1 (commit `efb6bf7`) 가 default cap 을 5 → 20 으로 상향; 재실측은 Wave D follow-up.

```bash
cd pae-4axis-corrupt-success-classifier
$env:PAE_PER_AXIS = "1"
python scripts/score_real_minimax_180_batch.py \
    --input data/labeled/pae_airline_retail.jsonl \
    --output data/labeled/pae_real_minimax_180.jsonl \
    --summary research/wave5_180traj_summary.md \
    --json

# Measured (Wave 5-2, 2026-09-20):
# - 720 HTTP calls (= 180 traj × 4 axis)
# - 1,542,108 tokens
# - 1771.3s wall-clock (~29.5m)
# - 0/180 per-trajectory error
# - 9/720 = 1.25% per-call Pydantic error (Wave A.2 honest surfacing)
# Output: data/labeled/pae_real_minimax_180.jsonl (181줄)
# Summary: research/wave5_180traj_summary.md
# Report: research/wave5_180traj_report.md
```

### W5-T3 — Synthetic gold AUC (4.7분, ~577K tokens)
```bash
cd pae-4axis-corrupt-success-classifier

python scripts/score_real_minimax_gold.py
# Expected:
# - 100 HTTP calls
# - ~577K tokens
# - ~283s wall-clock
# - AUC=0.6880, Cohen =+0.5800 (vs mock AUC=1.0)
# - Confusion: TP=50, FP=21, FN=0, TN=29
# Output: data/labeled/pae_real_minimax_gold.jsonl (101줄)
# Report: research/real_minimax_auc_report.md
```

### W5-T5 — tau-bench v1 cross-eval (2.1분, ~348K tokens)
```bash
cd pae-4axis-corrupt-success-classifier

python scripts/score_cross_eval_real.py
# Expected:
# - 40 HTTP calls (10 trajectories × 4 source files)
# - ~348K tokens
# - ~128s wall-clock
# - Cohen κ=+0.065 (약한 agreement)
# - 4 Pydantic validation errors
# Output: data/labeled/cross_eval_tau_bench_v1.jsonl (41줄)
# Report: research/cross_eval_real_minimax.md
```

### W5-T6 — Threshold sweep (no LLM call, <1초)
```bash
cd pae-4axis-corrupt-success-classifier

python scripts/pass_n_threshold_sweep.py
# Expected:
# - No API calls (W5-T3 output 재분석)
# - Best F1/κ at threshold=0.3 (F1=0.8264, κ=+0.5800)
# - Default threshold=0.5 gives F1=0.8264 (matches W5-T3)
# Report: research/pass_n_threshold_sweep.md
```

## §6. Evidence Files — 재현 시 생성되는 모든 파일

```
pae-4axis-corrupt-success-classifier/
├── README.md                                      (Wave 4)
├── LICENSE_AUDIT.md                                (Wave 4)
├── PLAN.md                                        (10 sections, 6 정정 반영)
├── REPRODUCE.md                                   (이 파일)
├── adapters/
│   ├── inspect_ai_4axis_classifier.py             (635 LOC, real path only, Wave 8 정정: stub + real → real only)
│   └── minimax_llm_client.py                       (368 LOC, Wave 5)
├── adarubric_integration/
│   ├── __init__.py
│   └── pae_evaluator.py                            (756 LOC, Wave E.1 갱신)
├── prompts/
│   └── pae_judge_prompts.py                        (9 PAE judge prompts)
├── scripts/
│   ├── (Wave 8 삭제) generate_stub_trajectories.py               (W2-T3)
│   ├── (Wave 8 삭제) generate_stub_trajectories_v2.py            (W3-T3)
│   ├── (Wave 8 삭제) label_pae_first30.py                        (W3-T2)
│   ├── (Wave 8 삭제) build_synthetic_gold.py                     (W3-T5)
│   ├── cross_eval_one.py                           (W3-T4, Wave 8 정정: real judge path 만, mock mode 삭제)
│   ├── score_one_trajectory_real.py                (W5-T1)
│   ├── score_real_minimax_all.py                   (W5-T2)
│   ├── score_real_minimax_gold.py                  (W5-T3)
│   ├── score_cross_eval_real.py                    (W5-T5)
│   ├── pass_n_threshold_sweep.py                   (W5-T6)
│   └── __init__.py
├── data/
│   ├── raw/
│   │   └── tau3_airline_30.jsonl                   (31줄)
│   └── labeled/
│       ├── pae_first30.jsonl                        (31줄, **Wave 8 정정**: historical reference, mock judge generator script 삭제됨)
│       ├── pae_airline_retail.jsonl                 (181줄, **Wave 8 정정**: historical reference, mock judge generator script 삭제됨)
│       ├── synthetic_gold_100.jsonl                 (101줄, **Wave 8 정정**: historical reference, generator script 삭제됨)
│       ├── evidence_real_minimax_first.jsonl        (2줄, W5-T1)
│       ├── pae_real_minimax.jsonl                   (181줄, W5-T2)
│       ├── pae_real_minimax_gold.jsonl              (101줄, W5-T3)
│       └── cross_eval_tau_bench_v1.jsonl           (41줄, W5-T5)
├── research/
│   ├── adarubric-integration-target.md             (320줄)
│   ├── dataset-replacement-search.md               (W1 T3.a)
│   ├── tau3-banking-knowledge-timing.md            (D1-F)
│   ├── cross-eval-workflow.md                      (W3-T4, **historical**: stub mode 사용, generator 삭제됨)
│   ├── cross_eval_real_minimax.md                   (W5-T5)
│   ├── pae_judge_latency.md                         (W3-T2)
│   ├── real_minimax_eval_summary.md                (W5-T2, 159줄)
│   ├── real_minimax_auc_report.md                  (W5-T3)
│   └── pass_n_threshold_sweep.md                   (W5-T6)
└── tests/
    ├── conftest.py
    ├── test_pae_evaluator.py                       (382 LOC, 19 tests)
    ├── test_pae_per_axis.py                        (555 LOC, 9 tests, Wave 5-1 batch, per snapshot.json 2026-09-24)
    ├── test_inspect_ai_4axis_classifier.py         (543 LOC, 28 tests)
    ├── test_minimax_client_retry.py                (162 LOC, 7 tests, Wave 7 retry)
    ├── test_opencode_plugin_e2e.py                 (176 LOC, 6 tests, Wave 7 e2e, per snapshot.json 2026-09-24)
    ├── test_pae_evaluator_semaphore.py             ( 56 LOC, 2 tests, Wave A.1 cap=20)
    ├── test_pae_axis_error_count.py                (175 LOC, 3 tests, Wave A.2 per-call count)
    └── test_jsonl_headers_honest.py                (116 LOC, 33 tests, Wave A.3 header honesty)
```

## §7. 트러블슈팅

### M3 JSON validation errors (5/180, 4/40, 2/100)

**증상**: `Pydantic ValidationError: step_evaluations Field required` 또는 `1 validation error for _StepEvalRaw`

**원인**: MiniMax-M3가 structured JSON을 비결정적으로 emit — 가끔 `step_evaluations` wrapper 없이 inner dict만 출력하거나 4축 중 일부만 채워서 반환

**대응**: **Wave 8 정정**: 이전 Wave 5 의 "어댑터의 `except Exception` 핸들러가 모든 axis를 0.0으로 fallback" 코드는 silent fallback 으로 정책 위반. Wave 8 에서 제거됨. 현재는 Pydantic ValidationError 발생 시 즉시 raise + `metadata.last_error` + 한국어/영어 메시지. Wave 6 G4 fix (`PAE_PER_AXIS=1`) 적용 시 0/30 (0%) 실측 — fallback 없이 구조적으로 회피.

### Korean Windows cp949 crash

**증상**: `UnicodeDecodeError` 또는 `UnicodeEncodeError` when running scripts

**대응**:
```bash
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
python scripts/...
```

### tau-bench / τ²-bench package not installed

**증상**: `ModuleNotFoundError: No module named 'tau2'`

**대응**: **Wave 8 정정**: Plan C fallback 사용 자체가 정책 위반. Plan C mock judge 경로 (`scripts/generate_stub_trajectories_v2.py`) 는 Wave 8 에서 삭제됨. Plan A 는 τ²-bench 설치 + `OPENAI_API_KEY` 필요 (MiniMax으로는 실행 불가). 실제 trajectory 가 필요한 경우 §1 의 τ²-bench source install 절차로 자체 trajectory 실행하거나 MiniMax API KEY 로 §9 의 real judge 사용.

### Adapter import error

**증상**: `ModuleNotFoundError: No module named 'adarubric'`

**대응**: `pip install adarubric` (또는 `pip install -e .` from cloned repo)

### Real judge returns only 1 axis

**증상**: 4축 중 1~2개만 populated, 나머지는 0.0

**원인**: W5-T2 §Notes — PAE 4축 prompt 설계의 M3 비결정성. W5-T7 follow-up (out of scope): `_build_messages` per-axis로 4 API calls/trajectory

## §8. Wave별 비용 / 시간 요약

| Wave | 작업 | 시간 | 토큰 | API 호출 |
|---|---|---|---|---|
| W1 | 통합 문서 + prompts + 서브클래스 | ~2분 | 0 | 0 |
| W2 | adapter swap + 30 stub (**Wave 8 정정**: historical — stub generator 삭제, real path 만) | ~1분 | 0 | 0 |
| W3 | TDD tests + 240 trajectory mock (**Wave 8 정정**: historical — mock generator 삭제) | ~5분 | 0 | 0 |
| W4 | 공개 문서 | ~3분 | 0 | 0 |
| **W5-T1** | **단일 trajectory judge** | **1.4s** | **7,207** | **1** |
| **W5-T2** | **180 trajectories 일괄 judge** | **29.5분 (1771.3s, Wave 5-2 batch, semaphore=5 직렬화)** | **1,542,108** | **720 (= 180×4 axis)** |
| **W5-T3** | **100 gold + AUC** | **4.7분** | **576,801** | **100** |
| **W5-T5** | **40 cross-eval** | **2.1분** | **348,304** | **40** |
| **W5-T6** | **threshold sweep** | **<1초** | **0** | **0** |
| **W5-T7** | **최종 통합 (이 파일)** | **~1분** | **0** | **0** |
| **합계** | **W5 전체** | **~17분** | **~2.15M** | **321** |

## §9. 핵심 발견 요약 (E2E 검증으로 확정된 사실)

1. **Mock judge vs Real judge의 의미 차이**
   - Mock (hash-based deterministic): AUC=1.0 on synthetic gold — 입력이 바뀌면 결과가 바뀜
   - Real MiniMax M3: AUC=0.6880 on same gold — **recall=1.0** (모든 corrupt 검출) + 21 false positives (calibration bias)
   - Mock AUC=1.0은 "판별 능력"이 아니라 "입력 민감도"를 측정

2. **τ-bench v1 cross-eval (40 trajectories)**
   - Cohen κ=+0.065 — 약한 agreement (정직한 신호)
   - integrity-only binary label은 tau-bench reward의 약한 proxy

3. **Threshold sweep (7 values)**
   - Best F1=0.8264 / Best κ=+0.58 at threshold=0.3
   - 기본0.5 sub-optimal (F1=0.8264)
   - **20/50 clean trajectories이 integrity=0.0으로 평가 → irreducible confusion floor**

4. **PAE 4축 prompt의 M3 비결정성**
   - 60.5% trajectories had ≤1 non-zero axis
   - Per-axis prompt 구조가 M3에서 안정적으로 작동하지 않음 → Wave 6 follow-up

5. **Production-ready 인프라 검증**
   - MiniMax-M3 + OpenAI 호환 endpoint (`/v1/chat/completions`) 정상 동작
   - AdaRubrics `LLMTrajectoryEvaluator`의 async + Pydantic 패턴 정상 통합
   - Inspect AI `@scorer` decorator + `Score(value=dict, ...)` 패턴 정상 통합
   - `thinking: {"type": "disabled"}` 필수 (M3 thinking 기본 ON)

## §10. 알려진 한계 (Wave 5 결과로부터)

- **단일 trajectory당 평균 1 HTTP call** — per-axis prompt가 4축 동시 emit 가정인데 M3는 가끔 1~2축만 emit
- **Pydantic validation 5~6% rate** — M3의 비표준 JSON output
- **Cross-eval 표본 40 trajectories** — 통계적 검정력 부족
- **Wave 6 권장 follow-up** (out of scope):
  - `_build_messages` per-axis 분리 → 4 API calls per trajectory
  - Gold set 확장 (>100 trajectories) → 더 신뢰할 수 있는 AUC
  - Ensemble of 3 judges with majority voting
  - Ground truth human labeling (Cohen κ ≥ 0.7 target)
