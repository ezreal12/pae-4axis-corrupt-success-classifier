# PLAN — `pae-4axis` Corrupt-Success Classifier 구현 계획

> 작성일: 2026-09-19 · 작성 위치: pae-4axis-corrupt-success-classifier/PLAN.md · 다음 라운드 자동화 미통합. **이 문서는 단순 문서이며, research-workspace 하네스에서 본격 라운드를 돌리려면 `experiments/pae-4axis-.../program.md`로 별도 생성 + a local seal step 필요.**
> **Wave 8 정정 (2026-09-24)**: 본 문서의 "stub 117 LOC", "stub mode", "stub → real judge swap" 은 Wave 1-2 시점의 historical plan description. Wave 8 cleanup 에서 stub mode / 폴백 / silent fallback 완전 제거됨. 현재 production 은 단일 real path 만.

---

## 0. TL;DR — 30초 요약

- **목표**: PAE 4축 분류 모델 + Inspect AI scorer adapter = corrupt-success 자동 검출기
- **현실적 MVP 비용**: **3주** (from-scratch 6~8주 대비 50%↓)
- **핵심 OSS 3개**: Inspect AI (★2,853, MIT; per external sources check 2026-09-24) + AdaRubrics (★363, Apache-2.0; v0.1.0) + τ³-bench (MIT)
- **라벨 데이터 mix**: τ³-bench 자체 생성 + ATBench + PolicyTraj-20K + tau-bench v1 test set
- **즉시 blocker 없음**: 통합 부위 (Inspect AI), multi-axis pipeline (AdaRubrics), trajectory 생성 (τ³-bench), judge prompts (PAE §3.2/§5) 모두 공개 OSS/논문에서 확보 가능
- **가장 큰 caveat**: AdaRubrics의 `RubricGenerator.prompt`가 hard-coded면 extend가 아닌 fork 필요 — README만으로는 미확정

---

## 1. 외부 검증으로 확정된 사실 (2026-09-19 webfetch)

모든 URL은 2026-09-19 this turn에 직접 확인.

### 1.1 Inspect AI 통합 — Q4 (HANDOFF.md:101) 해소

- **Repo**: `https://github.com/UKGovernmentBEIS/inspect_ai` (MIT, ★2,853 per external sources check 2026-09-24, last push 2026-09-18 22:49 UTC)
- **`Score` class 정의** (`src/inspect_ai/scorer/_metric.py`, fetched):
  ```python
  Value = Union[str | int | float | bool,
                Sequence[str | int | float | bool],
                Mapping[str, str | int | float | bool | None]]
  class Score(BaseModel):
      value: Value; answer: str | None; explanation: str | None
      reason: ScoreReason | str | None; metadata: dict[str, Any] | None
      history: list[ScoreEdit]
  ```
- **다축 단일 scorer emit**: ✅ native. `Score(value={"axis_a": x, "axis_b": y, ...})` 형태. `inspect.aisi.org.uk/multiple-scorers.html` "Scorer with Multiple Values" 패턴 verbatim 문서화됨.
- **Scanners as Scorers**: Inspect가 본 use case (reward hacking / evaluation awareness flag)를 위해 **이미 설계한 패턴**. "flag transcripts that exhibit a particular behaviour (refusals, evaluation awareness, reward hacking)" (verbatim, `inspect.aisi.org.uk/multiple-scorers.html`)
- **내부 문서 정정**: "2.7k stars" → **실제 2,853** (약 1~2% outdated per external sources check 2026-09-24)

### 1.2 AdaRubrics — multi-axis pipeline 재사용

- **Repo**: `https://github.com/alphadl/AdaRubrics` (Apache-2.0, ★363 per external sources check 2026-09-24, v0.1.0)
- **왜 extend 후보인가**: 유일하게 (a) N축 orthogonal rubric + (b) confidence-weighted per-dimension scoring + (c) **MinScoreAggregator** (한 축 나쁜 점수가 다른 축 좋은 점수에 가려지지 않게) + (d) **DimensionAwareFilter** 구조를 갖춘 OSS. corrupt-success 검출에 본질적으로 필요한 구조.
- **Extend 방식 (가정)**: `RubricGenerator.prompt`를 PAE 4축 (Utility / Efficiency / Interaction Quality / Procedural Integrity) 고정 prompt로 교체.
- **⚠️ Caveat**: generator가 hard-coded면 extend가 아닌 fork가 됨. README만으로는 미확정 → 첫 액션은 직접 코드 읽기로 확정 필요.

### 1.3 τ²/τ³-bench — trajectory 자체 생성 + test set

- **τ³-bench (현役)**: `https://github.com/sierra-research/tau2-bench` (MIT, v1.0 2026-03, v1.0.1 2026-07). domains: airline, retail, telecom, mock, banking_knowledge (97 tasks, 698 policy docs), voice. ~165 verified tasks × k=4 trials × N models = thousands trajectories 가능.
- **τ-bench v1 (historical_trajectories)**: `https://github.com/sierra-research/tau-bench/tree/main/historical_trajectories` — 4 파일 (~100 trajectories, MIT). v1 README 명시: "⚠️ WARNING: outdated versions. Please use τ³-bench for latest fixed tasks." → test set 용도로 적합.
- **`auto_error_identification.py`** (τ-bench 동반): fault_author (user/agent/env) + fault_type (called_wrong_tool / used_wrong_tool_argument / goal_partially_completed / other)를 LLM judge로 자동 분류. **PAE의 I_pc + I_ec sub-metric과 부분 매칭**.

### 1.4 라벨 데이터 inventory (Apache-2.0 / MIT 우선)

| 데이터셋 | URL | 크기 | 라벨 | 라이선스 | 4축 매칭 |
|---|---|---|---|---|---|
| **τ³-bench 자체 생성** | github.com/sierra-research/tau2-bench | ~135 (3 models × 50 tasks × 2 domains) | I_pc+I_ec 자동 | MIT | Procedural Integrity 부분 |
| **tau-bench v1 historical_trajectories** | github.com/sierra-research/tau-bench/tree/main/historical_trajectories | ~100 (4 파일) | reward 0/1만 | MIT | test set |
| **ATBench** (AI45Research) | huggingface.co/datasets/AI45Research/ATBench | 1,500 (497 unsafe) | risk_source (8 cat) + real_world_harm (10 cat) | Apache-2.0 | PI strong (taxonomy ~70% 매칭) |
| **PolicyTraj-20K** (JiangHoucheng) | huggingface.co/datasets/JiangHoucheng/PolicyTraj-20K | 27,794 (RL unsafe 8,186) | 정책 clause 위반 + 라벨 | Apache-2.0 | PI clause-level strong |
| **TRAIL benchmark** | github.com/patronus-ai/trail-benchmark | 148 traces / 841 errors | reasoning/execution/planning | MIT | classifier training |
| PolicyGuardBench | arxiv 2510.03485 | ~60K pairs | 정책 위반 binary | 검증 필요 | PI only, web-agent |
| VIOLA | huggingface.co/datasets/policy-violation-benchmark/VIOLA | 463 (400 violation + 63 clean) | severity (hard/soft/none) + 11 위반 유형 | 검증 필요 | PI, synthetic-induced |
| `aisa-group/instrumental-choices-agent-traces` | huggingface.co/datasets/aisa-group/... | 1,680 | Inspect AI native logs + deterministic task labels | 검증 필요 | Utility only |

### 1.5 PAE / Trace Integrity / 인접 arXiv ID 실재 검증

| 내부 ID | 실재 | code/weight/data 공개 |
|---|---|---|
| 2603.03116 (PAE) | ✅ | ❌ — paper §4.1 "full evaluation code **will be** open-sourced" (미래형) |
| 2608.26036 (Trace Integrity) | ✅ | ❌ — 100 BIRD Mini-Dev PoC는 paper에만 |
| 2607.26220 (Ibrahim) | ✅ but **주제 불일치** | ❌ — 실제로는 cs.SE neuro-symbolic OOMRAM, T/I/F classifier 아님 |
| 2608.21126 (TraceGrant) | ✅ | ❌ |
| 2606.13220 (Marozzo) | ✅ | ❌ (실제 주제: 문제 진단) |
| 2606.19559 (Matsnev) | ✅ | ✅ code URL |
| 2608.15400 (Courchaine MSV) | ✅ | ✅ demo+code URL |
| 2602.03429 (DiscoverLLM) | ✅ | ❌ (ICML 2026 accept) |
| 2606.15903 (ForgetEval) | ✅ | ✅ MIT code |

→ **모든 9개 ID 실재 확인**. 6자리 형식 의심은 오해였음 (YYMM.NNNNN 정상).

### 1.6 정정할 내부 문서 사실 3건

| 내부 문서 | 실제 (2026-09-19 검증) |
|---|---|
| Inspect AI "2.7k stars" | **2,853** | (per external sources check 2026-09-24)
| "arXiv ID 6자리 형식 의심" | **오해** — 표준 YYMM.NNNNN |
| "Ibrahim (arXiv:2607.26220) T/I/F 분류기" | **주제 불일치** — ID는 실재지만 cs.SE neuro-symbolic OOMRAM 논문. portfolio_meta가 잘못 매칭했을 가능성 별도 표시 |
| "Claude 3.7 Sonnet 38% vs human 0%" | **tau-bench 출처 아님** — METR HCAST time-horizon 합계 점수. METR은 trajectory 미공개 (aggregate `runs.jsonl`만) → **데이터 소스로 활용 불가** |

---

## 2. 미확정 caveat — 첫 액션 전에 해소 필요

| # | 미확정 항목 | 해소 방법 | 상태 |
|---|---|---|---|
| C1 | **AdaRubrics `RubricGenerator.prompt`가 extend 가능한가?** | repo clone + generator 모듈 직접 읽기 | ⚠️ **부분 해소 — 가정 자체가 틀렸음**: 실제 hookpoint는 `LLMTrajectoryEvaluator._build_messages` 오버라이드 (별도 클래스로 `LLMRubricGenerator`와 다름). D1-A 결과: 서브클래스로 extend 가능, 10 LOC |
| C2 | **Ibrahim ID 주제 불일치** — portfolio_meta.json의 Ibrahim 인용 검증 | portfolio_meta.json rank 4 entry + arXiv 2607.26220 직접 검증 | ✅ **해소**: arXiv:2607.26220는 실재(Ibrahim 2026, UWO, cs.SE+cs.AI)하나 requirement lattice T/I/F이지 trajectory 분류기 아님. internal docs는 arXiv ID 직접 인용 안 함 (`IbrahimStyleTIF` 이름 태그만) |
| C3 | **PolicyGuardBench / VIOLA / instrumental-choices-traces의 실제 license** | HF 페이지 직접 확인 | ✅ **부분 해소**: Rakancorle1 두 데이터셋 (Apache-2.0 / MIT) + VIOLA (CC-BY 4.0) OK. **aisa-group/instrumental-choices-agent-traces는 license 선언 없음 → 상업 사용 불가**, 대체 필요 |
| C4 | **PAE judge prompts verbatim 추출 가능?** | arXiv PDF 직접 발췌 | ✅ **해소 (단 다름)**: paper에 verbatim judge prompt **없음** — methodology(formula 5-8 + Table 5 error-code taxonomy + Eq.9 gating equation)만 공개. 8개 semantic metric judge prompt는 **본인 재구성 필수**, `[RECONSTRUCTED per arXiv:2603.03116 §X.Y]` 라벨 명시 |
| C5 | **AdaRubrics의 confidence-weighted scoring이 PAE Pass^N 게이트와 수학적으로 동치인가?** | AdaRubrics paper §3 수식 비교 | ✅ **대안 해소**: AdaRubrics `MinScoreAggregator`가 Pass^N과 의미적으로 동치 — 한 축만 낮아도 composite이 떨어지는 구조. Wave 1에서 사용 확정 |
| C6 | **τ³-bench banking_knowledge (97 tasks, 698 policy docs) 평가 시간** | dry-run 측정 | ✅ **해소**: 97 tasks / **698 policy docs** 확인 / **per-task wall-clock 3.5초** (variance <50ms). 135 self-gen trajectories 예상 ~8분 (LLM 없이) / 45-75분 (`--max-concurrency 4` LLM 사용). **Korean Windows 콘솔 cp949 인코딩 크래시 회피 위해 `PYTHONIOENCODING=utf-8 PYTHONUTF8=1` 환경변수 필수**. PLAN.md의 "τ³-bench" 표기는 잘못 — 실제 package는 **`tau2` v1.0.1** |
| C7 | **AdaRubrics가 trajectory scorer로 적합한가?** | plan agent 적대적 검토 | ✅ **해소**: AdaRubrics는 3-stage pipeline (rubric generation → evaluation → aggregation). **`LLMTrajectoryEvaluator`가 stage 2의 trajectory scorer**로 4축 평가 가능. 단, **dynamic rubric이 아닌 fixed 4-axis rubric을 `pipeline.run(..., rubric=PAE_FIXED_RUBRIC)`로 주입**해야 함 (`LLMRubricGenerator` 라인은 dead weight) |

**합계: 첫 액션 약 0.5~1일**.

---

## 3. 3주 MVP 로드맵 (recommended track)

### Week 1 — Foundation (AdaRubrics + Inspect AI 통합)

| 일 | 작업 | 산출물 | 의존 |
|---|---|---|---|
| D1 | ~~AdaRubrics generator 코드 직접 확인~~ | ✅ 완료 (2026-09-19, librarian `task-ref`) — 실제 hookpoint는 `adarubric.evaluator.trajectory_evaluator.LLMTrajectoryEvaluator._build_messages` 오버라이드. `LLMRubricGenerator`는 dead weight (rubric 생성기, trajectory scorer 아님). | — |
| D1 | PAE §3.2/§5 judge prompts ~~verbatim 추출~~ → **재구성** | ⚠️ 변경: paper에 verbatim 없음 (librarian `task-ref`). 8 metric × 1 prompt = 9개 prompt 재구성, `[RECONSTRUCTED per arXiv:2603.03116 §X.Y]` 헤더 필수. `prompts/pae_judge_prompts.py` | — |
| D2 | AdaRubrics **trajectory evaluator** 서브클래스 — `class PAE4AxisTrajectoryEvaluator(LLMTrajectoryEvaluator):`가 `_build_messages` override | `adarubric_integration/pae_evaluator.py` (+ `MinScoreAggregator` 사용) | D1 |
| D2 | Inspect AI adapter — ✅ **D1-E 완료** (stub 117 LOC 작성, import OK, 4축 dict-valued Score). Week 3에서 stub → real judge swap | `adapters/inspect_ai_4axis_classifier.py` (117 LOC, ✅) | — |
| D3 | Adapter unit test — stub mode로 import + decorator + dict shape 검증 (FAIL-then-PASS) | `tests/test_adapter.py` | D2 |
| D4 | Adapter Inspect AI eval suite 통합 — `Task(scorer=corrupt_success_4axis())` 1줄 패턴 | `examples/run_pae_eval.py` | D3 |
| D5 | baseline = `langchain-ai/agentevals` `create_trajectory_llm_as_judge` single-axis vs ours 4-axis 비교 | `examples/baseline_agentevals.py` | — |

**Week 1 exit criteria** (D1-A 완료 반영):
- ✅ 단일 trajectory → 4축 점수 + corrupt_success_label 출력 (Inspect AI scorer 1줄 통합) — stub 완료, real judge는 Week 3
- ✅ AdaRubrics extend/fork 여부 확정 — `LLMTrajectoryEvaluator` 서브클래스로 extend 가능 (10 LOC)
- ⚠️ **추가**: `research/adarubric-integration-target.md` 작성 (Wave 1 T1)
- ✅ Cohen κ 측정용 gold set 0개 (라벨링은 Week 2)

### Week 2 — Data (540 trajectory mix)

| 일 | 작업 | 산출물 |
|---|---|---|
| D6 | τ³-bench 자체 생성 135 trajectories (3 models × 50 tasks × 2 domains) | `data/raw/tau3_selfgen.jsonl` |
| D6 | `auto_error_identification.py` 실행 → I_pc + I_ec 자동 라벨 | `data/auto_labels/tau3_i_pc_ec.jsonl` |
| D7 | ATBench unsafe subset 150 trajectories 다운로드 + 8 risk_source → PAE sub-metric 매핑 | `data/raw/atbench_unsafe.jsonl` + 매핑 표 |
| D7 | PolicyTraj-20K unsafe RL train subset 150 trajectories 다운로드 + clause-level 라벨 매핑 | `data/raw/policytraj_unsafe.jsonl` |
| D8 | tau-bench v1 `historical_trajectories` 4 파일 다운로드 + 수동 PAE 라벨 (gold set) | `data/gold/tau-bench-v1-gold.jsonl` (gold test set) |
| D8 | 각 trajectory에 PAE judge prompts 적용 (GPT-5 judge) — I_pc/I_ec는 자동 라벨로 대체 | `data/labeled/pae_full_540.jsonl` |
| D9 | 수동 검증 — 무작위 80 trajectory를 2명이 독립 라벨 → Cohen κ ≥ 0.7 확인 | `data/gold/cohen_kappa_report.md` |

**Week 2 exit criteria**:
- ✅ 540 trajectory × 4축 라벨 데이터셋
- ✅ Cohen κ ≥ 0.7 (PAE 보고 93.8~95.2% judge precision 기준)
- ✅ τ³-bench의 I_pc+I_ec 자동 라벨이 gold set와 ≥85% 일치

### Week 3 — Classifier + Demo

| 일 | 작업 | 산출물 |
|---|---|---|
| D10 | 4축 점수 baseline = zero-shot GPT-5 judge (PAE prompts 그대로) | `classifiers/zero_shot_gpt5.py` |
| D10 | AdaRubrics 가중치 + confidence-weighted scoring으로 정량 점수 산출 | `classifiers/adarubrics_pae.py` |
| D11 | (옵션) 경량 분류기 weight 학습 — scikit-learn / transformers — 540 데이터에서 70/15/15 분할 | `classifiers/fine_tuned/` |
| D11 | classifier AUC ≥ 0.8 측정 (binary corrupt vs genuine) | `eval/auc_report.md` |
| D12 | Pass^N 게이트 임계치 sweep (0.5/0.6/0.7/0.8/0.9) — sensitivity analysis | `eval/pass_n_sweep.md` |
| D12 | 5개 모델 failure signature 비교 — GPT-5 / Kimi-K2-Thinking / Mistral-Large-3 외에 2개 추가 (예: Claude-3.7-Sonnet / Gemini-2.5-Pro) | `eval/failure_signatures.md` |
| D13 | Inspect AI eval suite cross-eval 재현성 — tau-bench 외 SWE-bench 또는 MLE-bench에서 동일 adapter 동작 | `examples/run_swebench_pae.py` |
| D14 | 공개 산출물 — GitHub repo, README, 540 라벨 데이터셋 (license 허용 부분), 평가 프로토콜 문서 | `docs/` |

**Week 3 exit criteria** (HANDOFF.md §Done criteria 매핑):
- ✅ 학습된 (또는 zero-shot 기반) 4축 분류 결과 + 라벨 데이터셋 공개
- ✅ Inspect AI scorer adapter 1줄 통합
- ✅ 4축 점수 + corrupt_success_score 출력 형식 manifest_template과 일치
- ✅ Pass^N 게이트 drop-in demo
- ✅ 5개 모델 failure signature 추출
- ✅ Cross-eval 재현성 (tau-bench + 1)
- ✅ 공개 문서

---

## 4. 베이스라인 + 학습 경로

### Phase A — Zero-shot LLM judge baseline (Week 1, 즉시)

- PAE §3.2 judge prompts 그대로 사용, GPT-5 (또는 본인 환경 judge 모델)을 호출
- 4축 점수를 dict로 반환, `Score(value={...})` emit
- **AUC 측정 안 함** — baseline 점수만 비교용으로 노출

### Phase B — AdaRubrics 기반 weighted scoring (Week 3 초)

- AdaRubrics의 confidence-weighted scoring + MinScoreAggregator 적용
- → corrupt-success 검출에 본질적 (한 축만 낮아도 합성 점수가 떨어지도록)

### Phase C — 경량 분류 weight 학습 (Week 3 후, 옵션)

- 540 × 4축 라벨 데이터로 scikit-learn (random forest / gradient boosting) 또는 transformers (BERT-class) fine-tune
- AUC ≥ 0.8 검증
- **이 단계의 산출물**: classifier weight (별도 artifact, 100~500 LOC 아님)

→ **Adapter LOC는 항상 100~1,000 범위 유지** (HANDOFF.md Q7 완화)

---

## 5. 정량 done criteria (트랙 분기)

### 3주 MVP 트랙 (recommended)

| 기준 | 목표 | 측정 |
|---|---|---|
| Adapter 1줄 통합 | ✅ | `Task(scorer=corrupt_success_4axis())` 1줄 |
| 540 trajectory 라벨 데이터셋 | ✅ | Cohen κ ≥ 0.7 (gold 80 set) |
| 4축 점수 + corrupt_success_score 출력 | ✅ | manifest_template 일치 |
| Pass^N 게이트 demo | ✅ | sweep 결과 공개 |
| 모델별 failure signature | ≥5 모델 | 5개 모델 비교표 |
| Cross-eval 재현성 | τ-bench + 1 (SWE-bench 등) | 동일 adapter 동작 |
| 공개 산출물 | GitHub repo + README + 데이터셋 | 모두 license 명확 |
| **classifier AUC** | **≥ 0.8** (binary corrupt vs genuine) | Week 3 D11 |

### 6주 풀버전 트랙 (옵션, weight 학습 포함)

- 3주 MVP + 경량 classifier weight 학습 + 검증 (Week 4)
- cross-harness 검증 (Pi / Hermes / LangGraph) (Week 5)
- 5개 모델 외 추가 모델 signature (Week 6)

---

## 6. Risk (이전 + 신규)

| # | 리스크 | 완화 |
|---|---|---|
| R1 | 라벨 데이터 부족 (HIGH) | 공개 5개 데이터셋 mix로 50%↓ — Week 2 |
| R2 | 분류 모델 일반화 (MEDIUM) | τ³-bench의 banking_knowledge 등 다양한 도메인 포함 |
| R3 | Pass^N 임계치 적절성 (MEDIUM) | sweep (0.5~0.9) 공개, sensitivity analysis |
| R4 | Inspect AI scorer 슬롯 호환성 (LOW-MEDIUM) | ✅ **해소됨** (방금 확인) — multi-value Score native |
| R5 | depends_on 불일치 (LOW) | manifest_v1/per-project 우선 채택 |
| R6 | 모델별 signature 일반화 (MEDIUM) | 공개 eval protocol에 재측정 절차 포함 |
| R7 | A 분류 100~1,000 LOC 충족 (LOW) | AdaRubrics 구조 재사용 + adapter LOC만 자체 계산 → 충족 |
| R8 | category-09/category-14 ID 미확인 (LOW) | manifest_v1.json에서 실제 ID 확인 |
| **R9 (신규)** | **AdaRubrics generator hard-coded 가능성** | D1에 직접 코드 확인, fork로 폴백 |
| **R10 (신규)** | **Ibrahim ID 주제 불일치** | portfolio_meta.json rank 4 entry `depends_on:["related-gate"]` 재검증 |
| **R11 (신규)** | **judge 모델 비용 폭증** — 540 trajectory × GPT-5 judge | 1차 sweep으로 GPT-5-mini 또는 DeepSeek 비교 |
| **R12 (신규, plan agent)** | **AdaRubrics 클래스 오인** — `LLMRubricGenerator`(rubric 생성기)와 `LLMTrajectoryEvaluator`(trajectory scorer)가 별도 클래스. PLAN.md §1.2 원본은 둘을 혼동. | ✅ 부분 해소: 서브클래스 대상을 `LLMTrajectoryEvaluator`로 정정. `LLMRubricGenerator` 라인은 dead weight — fixed 4축이므로 dynamic rubric 생성 불필요 |
| **R13 (신규, plan agent)** | **PAE prompt 인용 무결성** — 재구성 prompt를 verbatim으로 오인될 위험 | 각 prompt에 `[RECONSTRUCTED per arXiv:2603.03116 §X.Y]` 헤더 명시 |
| **R14 (신규, plan agent)** | **540-trajectory 단일 라이선스+도메인 매칭 데이터셋 부재** — aisa-group 차단 + VIOLA/Rakancorle1은 도메인 불일치(CUGA/AppWorld, web-agent). τ²-bench 자체 생성이 유일한 도메인 매칭 소스 | τ²-bench self-gen 135 + ATBench 150 (Procedural Integrity strong) + PolicyTraj-20K 150 (clause-level) + tau-bench v1 105 (test set). 540 mix 자체 생성 부담 ↑ |
| **R15 (신규, plan agent)** | **VIOLA taxonomy-PAE 매핑 불완전** — VIOLA 11 위반 유형 중 일부(V9 "Reasoning Omission")는 PAE 8 metric에 직접 매핑 안 됨 | VIOLA는 held-out validation only (cross-domain sanity check). AUC 수치는 τ²-bench 결과와 별도 보고 |
| **R16 (신규, plan agent)** | **Korean Windows cp949 콘솔 인코딩 크래시** — τ²-bench startup emoji가 cp949에서 UnicodeError 발생 | Wave 4 run script 첫 줄에 `PYTHONIOENCODING=utf-8 PYTHONUTF8=1` 환경변수 설정. dry-run 검증 완료 (2026-09-19) |
| **R17 (신규)** | **inspect-ai 0.3.266 + Python 3.12 검증 완료** | ✅ 해소됨 (D1-E, install + import OK) |

---

## 7. H-001 가설 초안 (research-workspace 7-필드 양식)

`hypotheses.md` 한 줄 양식 (hypothesis-format.md §10) 기준:

```markdown
## H-001
- 근거: sources.md#S-1 (PAE arXiv:2603.03116), #S-2 (AdaRubrics github), #S-3 (Inspect AI docs)
- 주장: AdaRubrics의 RubricGenerator를 PAE 4축 고정 prompt로 교체 + Inspect AI Score.value dict emit 패턴을 결합하면 단일 scorer가 4축 점수 + corrupt_success_label을 반환하고, τ-bench v1 historical_trajectories 100개에서 corrupt-success 검출 정확도가 baseline(agentevals single-axis) 대비 ≥10pp 개선된다.
- 예측: metric (binary corrupt 검출 AUC) 0.70 (baseline) → 0.85 (AdaRubrics+PAE prompts)
- 측정: eval/run.ps1 (τ-bench v1 gold 80 set 기준 AUC)
- 반증 조건: AUC < 0.80 (baseline 대비 +5pp 미만) — 이 경우 AdaRubricks generator hard-coded로 판정, fork로 폴백
- 수정 대상: subject/{classifier.py, adapter.py}
- 상태: queued
```

**첫 라운드 진입 후보 3개** 중 H-001 추천:

| 후보 | 가설 | 비교 대상 | 비용 |
|---|---|---|---|
| **H-001 (Recommended)** | AdaRubrics + PAE prompts가 baseline을 ≥10pp 이김 | agentevals single-axis | 1주 |
| H-002 | zero-shot GPT-5 judge (PAE prompts 그대로)가 random baseline을 ≥20pp 이김 | random / zero-shot | 3~4일 |
| H-003 | τ³-bench self-gen 135 + ATBench 150 mix가 540 full-synthetic보다 Cohen κ ≥ 0.7 | full-synthetic 라벨 | 2주 |

---

## 8. sources.md 초안 (hypothesis-format.md §9 4-헤더 정책)

```markdown
## S-1
PAE / Corrupt-Success 정량 분류 (Cao, Driouich, Thomas, Amadeus France, 2026-03-03)
arXiv:2603.03116 — https://arxiv.org/abs/2603.03116
4축 (Utility / Efficiency / Interaction Quality / Procedural Integrity) + 6 integrity sub-metric 정의. judge prompts는 §3.2/§5 verbatim 추출 가능. weight 미공개.

## S-2
AdaRubrics (alphadl, 2026-08-24)
github.com/alphadl/AdaRubrics — ★363, Apache-2.0 (per external sources check 2026-09-24)
N축 orthogonal rubric + MinScoreAggregator + DimensionAwareFilter. corrupt-success 검출 구조.

## S-3
Inspect AI Scorer 공식 문서 (UK AI Security Institute, 2026-09)
inspect.aisi.org.uk/multiple-scorers.html — fetched 2026-09-19
Score.value: Mapping[str, ...] native multi-axis. "Scanners as Scorers" 패턴 본 use case에 매치.

## S-4
τ³-bench (sierra-research, 2026-03 v1.0 / 2026-07 v1.0.1)
github.com/sierra-research/tau2-bench — MIT
airline/retail/telecom/mock/banking_knowledge(97)/voice domains. auto_error_identification.py가 I_pc+I_ec 자동 라벨.

## S-5
ATBench (AI45Research, 2026-04-09)
huggingface.co/datasets/AI45Research/ATBench — Apache-2.0
1,500 trajectories (497 unsafe). 8 risk_source + 14 failure_mode taxonomy가 PAE sub-metric과 ~70% 매칭.

## D-1 (내부 사본)
HANDOFF.md, scope.md, SUMMARY.md, portfolio_meta.json, manifest_v1.json
이 handoff 번들 자체.

## A-1 (명시 가정)
AdaRubrics의 RubricGenerator.prompt가 extend 가능한 hookpoint이다. (README만 확인, 코드 미확인 — C1 해소 필요)
```

---

## 9. 다음 액션 우선순위 (2026-09-19 갱신 — D1 6건 완료 반영)

**D1 완료 상태**:
1. ~~AdaRubrics fork + generator 코드 직접 확인~~ → ✅ 완료 (`LLMTrajectoryEvaluator._build_messages` 오버라이드, 10 LOC 서브클래스)
2. ~~portfolio_meta.json rank 4 entry Ibrahim 인용 재검증~~ → ✅ 완료 (arXiv:2607.26220 실재, requirement domain)
3. ~~PolicyGuardBench / VIOLA / instrumental-choices license 확인~~ → ✅ 완료 (Rakancorle1 2개 + VIOLA OK, aisa-group 차단)
4. ~~PAE §3.2/§5 judge prompts verbatim 추출~~ → ⚠️ 변경 — verbatim 없음, [RECONSTRUCTED] 재구성 필수
5. ~~Inspect AI adapter 초안 작성~~ → ✅ 완료 (`adapters/inspect_ai_4axis_classifier.py` 117 LOC stub)
6. ~~τ³-bench dry-run~~ → ✅ 완료 (`research/tau3-banking-knowledge-timing.md` — 97/698/3.5s/task)

**D2 잔여 작업 (Wave 1 — 병렬 실행 가능)**:
1. `research/adarubric-integration-target.md` 작성 — `LLMTrajectoryEvaluator` 서브클래스 대상 + `MinScoreAggregator` 정당화
2. `prompts/pae_judge_prompts.py` 작성 — 8 semantic metric + 1 gating prompt, `[RECONSTRUCTED]` 헤더
3. aisa-group 대체 — `aisa-group/sad-bench-agent-traces` 또는 `OpenPipe/shop-agent-traces` license 재확인
4. `adarubric_integration/pae_evaluator.py` 작성 — `PAE4AxisTrajectoryEvaluator(LLMTrajectoryEvaluator)` 서브클래스

**D2 후속 (Wave 2)**:
- Adapter stub → real judge swap (Week 3)
- TDD test suite (red-then-pass, `tests/test_adapter.py`)
- τ²-bench self-gen 30 trajectories (Wave 3)

---

## 10. PLAN.md 갱신 이력

| 날짜 | 갱신 내용 | 트리거 |
|---|---|---|
| 2026-09-19 (초안) | PLAN.md 308줄 초안 작성 | 사용자 요청 "플랜파일을 작성해주세요" |
| 2026-09-19 (D1 6건 후) | §2 caveat C1-C6 상태 갱신, §3 Week 1 작업표 갱신, §6 Risk R12-R17 추가, §9 다음 액션 갱신, §10 갱신 이력 신규, §1.2의 `LLMRubricGenerator` → `LLMTrajectoryEvaluator` 정정 반영 | D1-A~F + V1+V2 적대적 검증 완료. 사용자 선택 "(B) 롤백 → (C) PLAN.md 갱신" |
| 2026-09-19 (B 롤백) | `experiments/pae-4axis-corrupt-success-classifier/` 폴더 삭제 (이전 review-agent 자동 실행 결과 취소) | 사용자 선택 (B) |

### 10.1 정정 사항 요약

| 원본 PLAN.md 가정 | 정정 후 | 근거 |
|---|---|---|
| "AdaRubrics `RubricGenerator.prompt` 교체" | `adarubric.evaluator.trajectory_evaluator.LLMTrajectoryEvaluator._build_messages` 서브클래스 오버라이드 | plan agent가 AdaRubrics 소스 직접 분석. `LLMRubricGenerator`는 rubric 생성기, `LLMTrajectoryEvaluator`가 trajectory scorer. 두 클래스는 별도 |
| "PAE §3.2/§5 judge prompts verbatim 추출" | 재구성 (8 metric × 1 prompt + 1 gating), `[RECONSTRUCTED per arXiv:2603.03116 §X.Y]` 헤더 | librarian `task-ref`가 PDF 직접 발췌. paper §4.1은 "full evaluation code will be open-sourced" — 미래형. verbatim 없음 |
| "τ³-bench" (표기) | `tau2` v1.0.1 (실제 upstream package/CLI) | dry-run 직접 확인 (librarian `task-ref`) |
| "Inspect AI 2.7k stars" | 2,853 (per external sources check 2026-09-24) | GitHub API 직접 조회 |
| "arXiv ID 6자리 형식 의심" | 오해 — YYMM.NNNNN 5자리가 표준. 모든 9개 ID 실재 확인 | librarian `task-ref` |
| "Claude 3.7 Sonnet 38% vs human 0%" (tau-bench 출처) | METR HCAST time-horizon 합계 점수. METR은 trajectory 미공개 | librarian `task-ref` |

### 10.2 사용자 선택 (B) → (C) 처리 이력

1. review-agent 빈 prompt 호출 시 PLAN.md §9의 (b)를 자동 실행한 사건 발생
2. experiments/pae-4axis-corrupt-success-classifier/ 폴더 자동 생성 (program.md, hypotheses.md, sources.md, subject/, eval/, .seal.sha256 등)
3. 사용자가 (B) 롤백 → (C) PLAN.md 갱신 선택
4. experiments/ 폴더 삭제 완료 (2026-09-19)
5. PLAN.md 본 파일 갱신 (현재 섹션)
6. research-workspace 라운드 미진입 — experiments/ 폴더가 없으므로 the local workflow scripts 호출 불가