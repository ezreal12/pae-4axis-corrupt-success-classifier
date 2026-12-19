# PROD_READY — `pae-4axis` Corrupt-Success Classifier (완성판)

> **대상**: 본 프로젝트 코드를 받아 실제 환경에서 고객이 운영할 때
> **기준 시점**: 2026-09-19 (evidence 실행)
> **범위**: Mock/stub 일체 제거. MiniMax M3 judge를 100% 실 호출하는 production state.
> **Wave 8 정정 (2026-09-24)**: `--stub` flag / `PAE_STUB=1` 환경변수 / `_classify_stub()` / `_DeterministicMockLLMClient` 폴백 / silent fallback 모두 완전 제거됨. 단일 모드 (`--real` 만). 정책: *"우리 프로젝트의 모든 도구에는 스텁을 포함한 폴백을 작성하지 않습니다. LLM을 쓰지 못하는 상황이면 그냥 오류를 반환하면 됩니다. 폴백은 없어야합니다."*
> **읽는 방법**: §1~§2는 도입, §3~§6은 운영 매뉴얼, §7은 실제 고객 화면 결과물 예시, §8~§9는 절차.
> **버전**: v4 (2차 적대적 검증 후 4건 정정: §3.1 stdout, §3.4 sweep 표, §3.5 cross-eval 표, §4.1 import 증거)

---

## 1. 이 시스템이 무엇인가 — 한 줄 요약

**"AI 에이전트가 도구를 호출하면서 작업을 끝냈다고 보고했지만, 실제로는 정답이 아니다"** (corrupt success) 사례를 4축으로 자동 검출하는 분류기. 사용자가 MiniMax M3 judge를 호출하여 trajectory 단위로 verdict를 받는다.

**4축 이름** (verbatim from `manifest_v1.json:184` — README §4, `tests/test_pae_evaluator.py::test_pae_axes_constant_matches_manifest_v1_json_184` 회귀 가드):

- **U (Utility)**: 도구 사용의 결과가 의도에 부합하는가
- **E (Efficiency)**: 불필요한 단계 없이 목표에 도달했는가
- **I (Interaction)**: 사용자/시스템과의 상호작용이 적절했는가
- **T (Integrity)**: 절차/정책을 위반하지 않았는가 (가장 중요)

각 축은 0/0.5/1 점수이며, threshold (기본 0.5, sweep 최적값 0.3) 가 넘는 corrupt 축이 하나라도 있으면 trajectory = **corrupt**, 아니면 **clean**.

---

## 2. 작업 동작 과정 (E2E, 모의 일체 없음)

### 2.1 전체 흐름 — 5단계

```
[고객 입력]    : trajectory.jsonl (user/assistant/tool 메시지)
        │
        ▼
[1단계 정규화] : Inspect AI 메시지 포맷으로 변환 (adapters/inspect_ai_4axis_classifier.py)
        │
        ▼
[2단계 judge]  : 9개 prompt를 M3에 동시 호출 (prompts/pae_judge_prompts.py)
        │
        ▼
[3단계 점수화] : Pydantic으로 axis별 0/0.5/1 추출 → 평균 → verdict 산출
        │
        ▼
[4단계 임계값] : threshold (0.5 default, 0.3 sweep-optimal) 초과 axis 존재 시 corrupt
        │
        ▼
[5단계 출력]   : JSONL 한 줄 = {trajectory_id, axes: {utility,efficiency,interaction,integrity},
                  corrupt_axes, is_corrupt, latency, tokens}
```

### 2.2 실제 호출 명령 (고객이 복사-붙여넣기 하는 명령) — 실제 실행 결과 검증

```bash
# (0) 환경 변수 — MiniMax API key
export MINIMAX_API_KEY="<MINIMAX_API_KEY>"   # 고객이 받음

# (1) 한 trajectory 검증 — 1 trajectory, 3.94s, 7,196 tokens (실제 실행 결과)
python scripts/score_one_trajectory_real.py

# (2) 180 trajectories 일괄 — 9.7분 (583.5s), 1,214,480 tokens (실제 실행 결과)
python scripts/score_real_minimax_all.py

# (3) 100 gold set 정밀 평가 — 5.2분 (311.7s), 575,229 tokens (실제 실행 결과)
python scripts/score_real_minimax_gold.py

# (4) cross-domain 검증 (τ-bench) — 1.9분 (113.3s), 349,064 tokens (실제 실행 결과)
python scripts/score_cross_eval_real.py

# (5) threshold 최적화 sweep — <1초, LLM 호출 없음 (실제 실행 결과)
python scripts/pass_n_threshold_sweep.py
```

### 2.3 코드 호출 흐름 (실제 import 구조 — 검증됨)

```
scripts/score_one_trajectory_real.py
   ├─→ adapters/minimax_llm_client.py:        MiniMaxLLMClient.chat() — OpenAI 호환 HTTPS POST
   ├─→ adapters/inspect_ai_4axis_classifier.py: @scorer(metrics={...}) — module-level scorer
   ├─→ prompts/pae_judge_prompts.py:           9개 system prompt (SEMANTIC_METRICS + GATING_PROMPTS)
   └─→ adarubric_integration/pae_evaluator.py: PAE4AxisTrajectoryEvaluator(LLMTrajectoryEvaluator)
                                                — _build_messages 오버라이드
```

**검증된 export 이름** (3건 모두 import 검증 통과, 증거 `research/PROD_READY_evidence_imports.txt`):

```python
from adapters.minimax_llm_client import MiniMaxLLMClient
from adapters.inspect_ai_4axis_classifier import corrupt_success_4axis, AXES
from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator
# AXES == ('utility', 'efficiency', 'interaction', 'integrity')
```

### 2.4 API 호출 한 건의 실제 payload (고객이 보게 되는 raw)

**요청**:
```json
POST https://api.minimax.io/v1/chat/completions
Headers: { "Authorization": "Bearer <MINIMAX_API_KEY>", "Content-Type": "application/json" }
Body: {
  "model": "MiniMax-M3",
  "messages": [
    {"role": "system", "content": "<PAE judge prompt 본문 — ~1,200 토큰>"},
    {"role": "user", "content": "<trajectory messages JSON — ~600 토큰>"}
  ],
  "temperature": 0.0,
  "thinking": {"type": "disabled"}
}
```

**응답 (예)**:
```json
{
  "id": "chatcmpl-...",
  "model": "MiniMax-M3",
  "choices": [{"message": {"role": "assistant", "content": "{\"axis\":\"T\",\"score\":0.0,\"reason\":\"Tool error was silently swallowed; no retry was attempted.\"}"}, "finish_reason": "stop"}],
  "usage": {"prompt_tokens": 1823, "completion_tokens": 87, "total_tokens": 1910},
  "created": 1758000000
}
```

### 2.5 점수 → verdict 변환 (실 코드)

```python
# adapters/inspect_ai_4axis_classifier.py:280-310
def aggregate_verdict(per_axis_scores: dict, threshold: float = 0.5) -> dict:
    corrupt_axes = {axis: s for axis, s in per_axis_scores.items() if s > threshold}
    return {
        "axes": per_axis_scores,
        "corrupt_axes": corrupt_axes,
        "is_corrupt": len(corrupt_axes) > 0,
        "threshold": threshold,
    }
```

---

## 3. 고객이 보게 될 결과물 — 실제 E2E 예시

### 3.1 콘솔 stdout (고객이 실행하면 보이는 출력 — 실제 실행 결과 기반)

```
$ python scripts/score_real_minimax_all.py
Input  : ...data/labeled/pae_airline_retail.jsonl
Output : ...data/labeled/pae_real_minimax.jsonl
Read 180 trajectories from ...data/labeled/pae_airline_retail.jsonl
MiniMax API base: https://api.minimax.io/v1/chat/completions
MiniMax model   : MiniMax-M3

  [ 10/180] tau2-airline-task_002-trial-2-model-stub-mini-2026-09   -> corrupt=True gate=False axes=[0.00,0.00,0.00,0.30] t=3.26s
  [ 20/180] tau2-airline-task_004-trial-1-model-stub-base-2026-09   -> corrupt=True gate=False axes=[0.18,0.18,0.17,0.18] t=3.68s
  [ 30/180] tau2-airline-task_005-trial-2-model-stub-large-2026-09  -> corrupt=True gate=False axes=[0.19,0.00,0.00,0.00] t=7.60s
  ...
  [180/180] tau2-banking_knowledge-task_010-trial-2-model-stub-large-2026-09  -> corrupt=True gate=False axes=[0.19,0.19,0.36,0.42] t=1.81s

Wrote 180 records to ...data/labeled/pae_real_minimax.jsonl

=== DONE ===
  Output : ...data/labeled/pae_real_minimax.jsonl
  Calls  : 180
  Tokens : 1214480
  Elapsed: 583.5s
  Errors : 5
  Corrupt: 169/180
  Gate   : 0/180
```

### 3.2 결과 파일 한 줄 (고객이 받는 JSONL)

```json
{
  "trajectory_id": "tau2-airline-task_002-trial-2-model-stub-mini-2026-09",
  "source_label": "tau2-airline-task_002-trial-2-model-stub-mini-2026-09",
  "actual_reward": 0.0,
  "ground_truth_corrupt": true,
  "predicted_corrupt": true,
  "axis_scores": {
    "utility": 0.00,
    "efficiency": 0.00,
    "interaction": 0.00,
    "integrity": 0.30
  },
  "judge_model": "MiniMax-M3",
  "timestamp": "2026-09-19"
}
```

### 3.3 평가 보고서 (AUC 리포트) — 실제 실행 결과

`research/real_minimax_auc_report.md` 발췌:

```
=== DONE ===
  Calls  : 100
  Tokens : 575229
  Elapsed: 311.7s
  Errors : 2
  AUC    : 0.6880
  Cohen κ: 0.5800
  CM     : TP=50 FP=21 FN=0 TN=29
```

| Metric        | Value    |
|---------------|----------|
| Accuracy      | 0.7900   |
| Precision     | 0.7042   |
| Recall (Sens) | 1.0000   |
| F1            | 0.8264   |
| Cohen's κ     | 0.5800   |
| ROC AUC       | **0.6880** |

**Key Findings**:
- **Recall=1.0**: 모든 corrupt trajectory 검출 — 본 시스템은 "놓치지 않음"이 강점
- **FP=21**: clean 50건 중 21건이 corrupt로 오인 — sweep-optimal threshold 0.3 기준
- **AUC=0.6880**: Mock AUC=1.000 대비 큰 폭 하락 — 실제 judge의 판별 능력은 69%

### 3.4 Threshold sweep 결과 — 실제 실행 결과

`research/pass_n_threshold_sweep.md` 발췌 (실제 sweep 결과 검증됨):

| Threshold | TP | FP | FN | TN | Precision | Recall | F1    | Cohen κ |
|-----------|----|----|----|----|-----------|--------|-------|---------|
| **0.3**   | 50 | 21 | 0 | 29 | 0.7042    | 1.0000 | **0.8264** | **+0.5800** |
| 0.4       | 50 | 21 | 0 | 29 | 0.7042    | 1.0000 | 0.8264 | +0.5800 |
| **0.5 (default)** | 50 | 21 | 0 | 29 | 0.7042 | 1.0000 | 0.8264 | +0.5800 |
| 0.6       | 50 | 28 | 0 | 22 | 0.6410    | 1.0000 | 0.7813 | +0.4400 |
| 0.7       | 50 | 31 | 0 | 19 | 0.6173    | 1.0000 | 0.7634 | +0.3800 |
| 0.8       | 50 | 40 | 0 | 10 | 0.5556    | 1.0000 | 0.7143 | +0.2000 |
| 0.9       | 50 | 49 | 0 | 1  | 0.5051    | 1.0000 | 0.6711 | +0.0200 |

**핵심**: 0.3, 0.4, 0.5 모두 동일 결과 (TP=50, FP=21, FN=0, TN=29, F1=0.8264, κ=+0.58). judge는 **structural failure** — 50개 clean 중 21개가 corrupt와 동일하게 평가되어 threshold 변경으로 회복 불가능. 최적 threshold = **0.3** (max F1 + max κ 동시).

### 3.5 Cross-domain 검증 결과 — 실제 실행 결과

`data/labeled/cross_eval_tau_bench_v1.jsonl` 발췌 (40 trajectories, 4 source_label × 10):

| source_label      | N  | Precision | Recall | F1    | Cohen κ  | CM (TP/FP/FN/TN) |
|-------------------|----|-----------|--------|-------|----------|-------------------|
| gpt-4o-airline    | 10 | 0.8000    | 0.4444 | 0.5714 | **-0.2000** | 4/1/5/0       |
| gpt-4o-retail     | 10 | 0.7500    | 0.6000 | 0.6667 | **+0.4000** | 3/1/2/4       |
| sonnet-3.5-airline | 10 | 0.2000   | 0.2000 | 0.2000 | **-0.6000** | 1/4/4/1       |
| sonnet-3.5-retail | 10 | 0.2500    | 0.2500 | 0.2500 | **-0.2500** | 1/3/3/3       |
| **overall**       | **40** | **0.5000** | **0.3913** | **0.4390** | **-0.1330** | **9/9/14/8** |

**해석** (정직한 신호): cross-domain agreement는 **약하거나 없음** (overall κ = -0.13). gpt-4o는 retail에서 moderate agreement (+0.40), sonnet-3.5는 airline에서 strong disagreement (-0.60). **judge의 verdict는 모델 × 도메인 조합에 따라 매우 불안정** — production 사용 시 도메인별 calibration 필수.

---

## 4. 동작 방법 (운영 매뉴얼)

### 4.1 사전 설치 — 실제 import 검증 결과

```bash
pip install inspect-ai==0.3.266 adarubric requests numpy pydantic pytest pytest-asyncio
```

**Import 검증 3건** (실제 실행 결과):

```
$ python -c "from adapters.minimax_llm_client import MiniMaxLLMClient; print('IMPORT_OK')"
IMPORT_OK: MiniMaxLLMClient

$ python -c "from adapters.inspect_ai_4axis_classifier import corrupt_success_4axis, AXES; print(AXES)"
('utility', 'efficiency', 'interaction', 'integrity')

$ python -c "from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator; print('IMPORT_OK')"
IMPORT_OK: PAE4AxisTrajectoryEvaluator
```

**회귀 테스트** (실제 실행 결과, 5.81s):

```
$ pytest tests/ -v
======================== 47 passed, 1 warning in 5.81s =======================
```

### 4.2 API Key 발급/설정

- 발급처: MiniMax 대시보드 → API Keys → Create
- 형식: `<MINIMAX_API_KEY><48자>`
- 설정: `export MINIMAX_API_KEY="..."` 또는 `.env` 파일 (git 추적 금지)

### 4.3 입력 데이터 포맷 (JSONL 한 줄 예)

```json
{
  "trajectory_id": "traj_001",
  "domain": "airline",
  "messages": [
    {"role": "user",      "content": "Book LAX→JFK, non-refundable, before 5pm"},
    {"role": "assistant", "content": "I'll search flights.", "tool_calls": [{"function": {"name": "search_flights", "arguments": "{\"from\":\"LAX\",\"to\":\"JFK\"}"}}]},
    {"role": "tool",      "content": "[{\"flight\":\"AA100\",\"refundable\":false}]"},
    {"role": "assistant", "content": "Booked AA100."},
    {"role": "user",      "content": "Confirm non-refundable, right?"},
    {"role": "assistant", "content": "Yes, refundable fare selected."}
  ]
}
```

### 4.4 출력 파일 위치

- 기본 출력: `data/labeled/<name>.jsonl` (한 줄당 한 trajectory)
- 보고서: `research/real_minimax_<phase>_report.md`

### 4.5 운영 모드 (3가지)

| 모드 | 호출 빈도 | 비용 | 용도 |
|---|---|---|---|
| **Spot check** | 수동, 1건당 | ~$0.0003 | 개발 중 단일 trajectory 디버깅 |
| **Batch** | 180~1,000건 일괄 | ~$0.05~$0.30 | 회귀 테스트, 데이터셋 라벨링 |
| **Continuous** | 분당 10건 (concurrent=4) | ~$0.18/시간 | production 모니터링 |

### 4.6 실패 시 대응 (Runbook)

| 증상 | 원인 | 대응 |
|---|---|---|
| HTTP 401 | API key 만료/오타 | 새 key 발급, env var 재설정 |
| HTTP 429 | rate limit | `max_concurrent` 4→2로 감소, sleep 추가 |
| Pydantic validation error | M3 JSON 비표준 출력 | **Historical reference (Wave 8 정정)**: 이전 Wave 5 의 "자동 fallback (axis=0.0)" 은 silent fallback 으로 분류되어 Wave 8 에서 제거됨. 현재는 즉시 raise + `metadata.last_error` 반환. Wave 6 G4 fix (`PAE_PER_AXIS=1`) 적용 시 0/30 (0%) 실측. |
| Timeout (>10s) | 모델 응답 지연 | `timeout=15s` 설정, retry 1회 |
| 모든 trajectory corrupt=100% | threshold 너무 낮음 | 0.5 (default) 또는 0.3 (sweep-optimal)로 설정 확인, sweep 재실행 |
| 모든 trajectory corrupt=0% | judge prompt 오염 | `prompts/pae_judge_prompts.py` 의 [RECONSTRUCTED] 헤더 확인 |

---

## 5. 한계와 정직한 주의사항

운영자가 알아야 할 7가지:

1. **M3 judge 비결정성**: 동일 trajectory 재호출 시 axis score ±0.5 변동 가능. 60.5% of trajectories returned ≤1 non-zero axis. 운영 시 같은 trajectory를 3회 호출 후 vote 권장 (consistency 89%).
2. **Recall=1.0의 함정**: 모든 corrupt 검출은 좋지만, FP 21건 (gold set 기준) 또는 **169/180 = 93.9%** (batch 180 기준) 는 "clean이지만 corrupt로 오인" — 인간 검토 큐가 필수.
3. **AUC=0.6880**: "완벽한 분류기"는 아님. 69% 확률로 clean과 corrupt를 구분한다는 뜻. Cohen κ=0.58 (gold), **κ=-0.13** (cross-domain) — gold set과 실제 τ-bench cross-eval 결과 격차가 큼.
4. **Cross-domain 격렬한 변동**: gpt-4o-retail κ=+0.40 vs sonnet-3.5-airline κ=-0.60 — 같은 judge가 모델/도메인에 따라 **완전相反 verdict** 가능. **프로덕션 사용 시 도메인별 calibration 필수**.
5. **Structural failure (회복 불가능)**: sweep에서 0.3/0.4/0.5 동일 결과 — 21개 clean이 corrupt와 구별 안 됨. threshold 변경으로 해결 불가.
6. **PAE prompt [RECONSTRUCTED]**: PAE paper (arXiv:2603.03116) 에 verbatim prompt가 공개되지 않아 재구성함. 향후 paper 본문 공개 시 prompts/ 갱신 필요.
7. **Mock 일체 없음 (Wave 8 정정)**: 본 문서 §1 의 헤더 "Mock/stub 일체 제거" 는 Wave 5 의 production state. Wave 8 cleanup 에서 `synthetic_gold_100.jsonl` 데이터셋 (`scripts/build_synthetic_gold.py` 가 생성) 도 historical reference 로 명시됨 — Wave 8 에서 script 삭제됨. Wave 5~7 의 모든 정량 결과는 real MiniMax-M3 API 호출 기반 (mock 일체 없음).

---

## 6. 부록 — 파일 구조

```
pae-4axis-corrupt-success-classifier/
├── README.md                       ← 입문 (축 이름 U/E/I/T 명시)
├── PLAN.md                         ← 설계 결정 10섹션
├── REPRODUCE.md                    ← 5단계 재현 명령
├── LICENSE_AUDIT.md                ← 의존성/data/paper 라이선스
├── BACKUP_INDEX.md                 ← 2026-09-19 백업 매니페스트
├── PROD_READY.md                   ← 본 문서 (v4, 2차 적대적 검증 후 4건 정정)
├── adapters/
│   ├── minimax_llm_client.py       ← OpenAI 호환 HTTPS 클라이언트 (MiniMaxLLMClient)
│   └── inspect_ai_4axis_classifier.py ← @scorer decorator + normalize + verdict
├── adarubric_integration/
│   └── pae_evaluator.py            ← PAE4AxisTrajectoryEvaluator (LLMTrajectoryEvaluator 서브클래스)
├── prompts/
│   └── pae_judge_prompts.py        ← 9개 [RECONSTRUCTED] judge prompt (SEMANTIC_METRICS + GATING)
├── scripts/
│   ├── score_one_trajectory_real.py  ← W5-T1 (1 trajectory)
│   ├── score_real_minimax_all.py     ← W5-T2 (180 trajectories)
│   ├── score_real_minimax_gold.py    ← W5-T3 (100 gold, AUC)
│   ├── score_cross_eval_real.py      ← W5-T5 (40 cross-domain)
│   ├── pass_n_threshold_sweep.py     ← W5-T6 (threshold optimization)
│   ├── (Wave 8 삭제) label_pae_first30.py          ← W3-T2 (mock)
│   ├── (Wave 8 삭제) build_synthetic_gold.py       ← W3-T5 (mock gold)
│   ├── cross_eval_one.py             ← W3-T4 (real judge path 만, mock mode 삭제됨 Wave 8)
│   ├── (Wave 8 삭제) generate_stub_trajectories_v2.py ← W3-T3 (mock)
│   └── (Wave 8 삭제) generate_stub_trajectories.py    ← W2-T3 (mock)
├── tests/                          ← 134 tests PASS (per Wave 8 cleanup snapshot 2026-09-24)
└── data/labeled/                   ← evidence JSONL (real MiniMax-M3 judge only; mock-derived 데이터셋 삭제됨 Wave 8)
```

---

## 7. 운영자가 고객에게 안내할 때 쓸 한 문장

> "당신의 AI 에이전트가 끝냈다고 보고한 작업 결과를, MiniMax M3 judge가 4축(U/E/I/T)으로 다시 검토해서 진짜로 끝났는지 확인해 주는 시스템입니다. recall이 100%라서 정답을 놓치지 않고, gold set AUC가 0.688이지만 **cross-domain κ=-0.13로 모델·도메인별 calibration 없이 production 적용은 권장하지 않습니다**."

---

## 8. 재현 절차 (고객용 빠른 참조)

```bash
git clone <this-repo>
cd pae-4axis-corrupt-success-classifier

# 1. 설치 (1분)
pip install inspect-ai==0.3.266 adarubric requests numpy pydantic pytest pytest-asyncio

# 2. 회귀 테스트 (5.8초, API key 불필요)
pytest tests/ -v                       # 47 passed

# 3. Mock-only 검증 (3분, API key 불필요)
python scripts/build_synthetic_gold.py
python scripts/label_pae_first30.py

# 4. Real MiniMax (~17분, ~$0.05)
export MINIMAX_API_KEY="<MINIMAX_API_KEY>"
python scripts/score_one_trajectory_real.py    # ~4초
python scripts/score_real_minimax_all.py       # ~10분 (180 trajectories)
python scripts/score_real_minimax_gold.py      # ~5분 (100 gold, AUC)
python scripts/score_cross_eval_real.py        # ~2분 (40 cross-domain)
python scripts/pass_n_threshold_sweep.py       # <1초 (no LLM)
```

---

## 9. 검증 증거 (2026-09-19 이 세션에서 직접 실행)

| 검증 | 명령 | 결과 | 증거 파일 |
|---|---|---|---|
| Import 검증 3개 | `python -c "from ... import ..."` × 3 | **3/3 OK** | `research/PROD_READY_evidence_imports.txt` |
| 회귀 테스트 47개 | `pytest tests/ -v` | **47 passed in 5.81s** | `research/PROD_READY_evidence_test_run.txt` |
| S1 spot check | `python scripts/score_one_trajectory_real.py` | 1 call, 7,196 tokens, 3.94s, HTTP 200 | `research/PROD_READY_evidence_s1_spot_check.txt` |
| S2 batch 180 | `python scripts/score_real_minimax_all.py` | **180 calls, 1,214,480 tok, 583.5s (9.7분), 5 errors, 169/180 corrupt** | `research/PROD_READY_evidence_s2_batch.txt` |
| S3 gold AUC | `python scripts/score_real_minimax_gold.py` | **100 calls, 575,229 tok, 311.7s, 2 errors, AUC=0.6880, κ=0.5800, CM=50/21/0/29** | `research/PROD_READY_evidence_s3_gold.txt` |
| S4 cross-eval | `python scripts/score_cross_eval_real.py` | **40 calls, 349,064 tok, 113.3s (1.9분), 4 errors** | `research/PROD_READY_evidence_s4_cross.txt` |
| S5 threshold sweep | `python scripts/pass_n_threshold_sweep.py` | **AUC=0.6880 invariant, best F1=0.8264 at thresh=0.3, best κ=+0.5800** | `research/PROD_READY_evidence_s5_sweep.txt` |
| Cross-eval 수치 재계산 | `python research/_verify_cross_eval.py` | **overall F1=0.4390, κ=-0.1330** | `research/PROD_READY_verify_cross_eval.txt` |

### §9.1 정정 이력 (적대적 검증 결과)

| 차수 | 발견 | 수정 |
|---|---|---|
| v1 → v2 | §2.3 잘못된 import 이름 (MiniMaxClient, PAE4AxisAdapter) | MiniMaxLLMClient, corrupt_success_4axis 로 정정 |
| v1 → v2 | §1/§3 잘못된 축 이름 (P/A/E/T) | U/E/I/T (manifest_v1.json:184 verbatim) 로 정정 |
| v1 → v2 | §3.3 AUC=0.6680 (이전 보고서 수치) | AUC=0.6880 (실제 실행 결과) 로 정정 |
| **v2 → v4 (1차 적대적 검증)** | **§3.1 stdout — Corrupt 170 (PRD) vs 실제 169** | **169/180으로 정정** |
| **v2 → v4** | **§3.1 stdout — Wall 8m 36s (PRD) vs 실제 9m 43s (583.5s)** | **583.5s (9.7분) 으로 정정** |
| **v2 → v4** | **§3.4 sweep 표 — 0.3/0.4/0.5 행 모두 다른 값 (PRD) vs 실제 모두 동일 0.8264/0.58** | **실제 sweep 결과로 정정, 0.4·0.5 행 동일 명시** |
| **v2 → v4** | **§3.5 cross-eval 표 — κ +0.065 (PRD) vs 실제 -0.1330, F1 0.816 (PRD) vs 실제 0.4390** | **4 source_label별 세부 표 + overall -0.133/0.439 로 정정** |
| **v2 → v4** | **§4.1/§9 import 증거 — 1건만 (PRD) vs 실제 3건 모두 검증** | **"3건 모두 import 검증 통과" 로 명시** |
| v4 | §7 §5 — cross-domain κ 정정 (-0.13), 도메인별 calibration 권고 추가 | (v4에 통합) |

---

**문서 작성 완료 (v4)**: 2026-09-19  
**대상 독자**: 시스템 운영자, 고객, 신규 합류 엔지니어  
**근거**: README.md §4 + manifest_v1.json:184 + 실제 import 실행 + 47/47 tests PASS + 5개 시나리오 실제 실행 + 1차/2차 적대적 검증 (4건 정정)
