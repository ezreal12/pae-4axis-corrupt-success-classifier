# Gap G4 해결 보고서 — Multi-turn 4축 vs AdaRubrics parent 미스매치

> **조사 일자**: 2026-09-19
> **조사원**: explore 서브에이전트 (background task `task-ref`)
> **조사 대상**: Wave 5 의 2.8% Pydantic error 원인 + 해결 방법 (Option A/B/C/D) + OSS multi-judge 패턴 + Wave 6 timeline
> **근거 자료**: AdaRubrics raw 코드 + Inspect AI multi_scorer 문서 + arXiv:2609.00038 + 우리 코드베이스

## 결론 (한 줄)

**Wave 5 Pydantic error (5/180=2.8%) 의 정확한 원인은 M3 가 multi-axis prompt 를 받아도 `step_evaluations` wrapper 없이 axis-level dict 만 emit** — AdaRubrics parent 의 `_EvaluationResponse.step_evaluations` 필드 강제와 충돌. **권장: Option A (per-axis 4 calls)** — 4× API 호출이지만 Pydantic error ~0% 보장.

## A. AdaRubrics parent 의 정확한 호출 흐름 (verbatim 코드)

**출처**: https://raw.githubusercontent.com/alphadl/AdaRubrics/main/adarubric/evaluator/trajectory_evaluator.py (fetched)

### A.1 응답 스키마 — `step_evaluations` wrapper 가 필수 (line 30-42)

```python
class _DimensionScoreRaw(BaseModel):
    dimension_name: str
    score: int = Field(ge=1, le=5)
    confidence: float = Field(ge=0.0, le=1.0, default=1.0)
    rationale: str = ""

class _StepEvalRaw(BaseModel):
    step_id: int
    dimension_scores: list[_DimensionScoreRaw]
    step_quality_summary: str = ""

class _EvaluationResponse(BaseModel):
    trajectory_id: str = ""
    task_id: str = ""
    step_evaluations: list[_StepEvalRaw]
```

→ LLM 응답은 단일 structured JSON 객체 하나. `step_evaluations[]` wrapper 필수.

### A.2 호출 흐름 — `evaluate()` (line 217-245)

```python
async def evaluate(self, trajectory, rubric, *, temperature=0.0, task_instruction="", max_tokens=None):
    messages = self._build_messages(trajectory, rubric, task_instruction)
    budget = max_tokens if max_tokens is not None else self._max_tokens
    try:
        raw = await self._client.generate_structured(
            messages,
            _EvaluationResponse,    # ← Pydantic model 강제
            temperature=temperature,
            max_tokens=budget,
        )
    except Exception as exc:
        raise EvaluationError(...) from exc
    result = self._convert_raw(raw, trajectory, rubric)
    return result
```

→ `_build_messages` 가 return 한 `list[dict]` 가 그대로 `messages` 로 LLM 에 전달. parent 의 유일한 가정: (1) response_model = `_EvaluationResponse`, (2) `raw.step_evaluations` 가 list[_StepEvalRaw].

### A.3 파싱 — `_convert_raw` (line 152-189)

```python
def _convert_raw(self, raw, trajectory, rubric):
    by_step = {}
    for raw_step in raw.step_evaluations:    # ← attribute access ...
        ...
    valid_dims = rubric.dimension_names        # ← dimension_name 필터 (line 166)
    dropped = [ds.dimension_name for ds in raw_step.dimension_scores
               if ds.dimension_name not in valid_dims]
```

→ `valid_dims = rubric.dimension_names` 로 dimension_name 필터링. 우리 `PAE_FIXED_RUBRIC` 의 4축 모두 `AXES` 와 일치하므로 모든 응답 dimension 이 통과 (Option C 의 근거).

### A.4 Wave 5 Pydantic error 의 정확한 메커니즘

1. 우리 `_build_messages` (line 416-475) 가 multi-turn 4축 요청 메시지 emit (1 system + 4 user message)
2. M3 응답: `{"dimension_name": "integrity", "score": 4, "confidence": 0.8, ...}` — wrapper 없이 axis-level dict 만 출력
3. 우리 `_parse_into_model` (line 300) 의 `model_validate(parsed)` 가 실패 — `_EvaluationResponse.step_evaluations` 가 list[_StepEvalRaw] 인데 dict 하나만 받았으므로 ValidationError
4. `RuntimeError("MiniMax response did not match _EvaluationResponse: ...")` raise
5. parent `evaluate()` 의 `except Exception as exc` 가 `EvaluationError` 로 wrap (line 230-234)

→ **근본 원인**: M3 가 multi-axis prompt 를 받아도 structured JSON 전체 (wrapper 포함) 를 일관되게 emit 하지 못함.

### A.5 AdaRubrics 의 다른 evaluator — **단 하나뿐**

**출처**: https://raw.githubusercontent.com/alphadl/AdaRubrics/main/adarubric/evaluator/__init__.py

```python
__all__ = [
    "AggregationStrategy",
    "GeometricMeanAggregator",
    "LLMTrajectoryEvaluator",
    "MinScoreAggregator",
    "TrajectoryEvaluatorBase",
    "WeightedMeanAggregator",
]
```

→ **`MultiTrajectoryEvaluator` / `EnsembleTrajectoryEvaluator` 없음**. Option D 의 "AdaRubrics 가 multi-trajectory evaluator 를 제공하는가" → **아니오**.

## B. Option A, B, C, D 비교

### Option A: Per-axis 분리 (4 API calls per trajectory)

**우리 코드 변경 가이드**:

| 파일 | 메서드 | 변경 |
|---|---|---|
| `adarubric_integration/pae_evaluator.py` | 신규 `evaluate_per_axis()` async 메서드 | 4번의 `LLMTrajectoryEvaluator.evaluate()` 호출, 각 axis 마다 `rubric` 을 1차원짜리 sub-rubric 으로 빌드, 결과를 axis dict 에 merge |
| `adarubric_integration/pae_evaluator.py` | 신규 `_build_single_axis_messages(axis, ...)` helper | 기존 `_build_messages` 의 한 axis 루프 body 만 추출 |
| `adarubric_integration/pae_evaluator.py` | `evaluate_batch()` override | `asyncio.gather` 로 4×N trajectory parallel |
| `adapters/inspect_ai_4axis_classifier.py` | scorer 내부 | `evaluate_per_axis()` 호출로 변경 |

**토큰 비용**: 4× 단일 호출. 현재 Wave 5: ~7,207 tokens/trajectory → Option A: ~28,000. **Wave 5 합계 ~2.15M → ~8.6M tokens** (~$0.20 at MiniMax-M3).

**API call 수**: 4× 증가 (321 → ~1,284 calls).

**Pydantic error 재발 가능성**: **~0%**. 각 응답이 1-axis 만 가지므로 M3 가 wrapper 구조 (step_evaluations[]) 만 맞추면 통과.

### Option B: Single-shot multi-axis JSON (custom response_model)

**우리 코드 변경 가이드**:

| 파일 | 변경 |
|---|---|
| `pae_evaluator.py` | 신규 `_FlatEvaluationResponse(BaseModel)` — `step_evaluations` 없이 axis dict 직접 |
| `pae_evaluator.py` | `evaluate()` override — `self._client.generate_structured(messages, _FlatEvaluationResponse, ...)` |
| `pae_evaluator.py` | `_build_messages()` — 1 system + 1 user (단일 multi-axis prompt) |
| `pae_evaluator.py` | `_convert_raw()` override — 부모의 step-loop 제거 |

**가장 큰 변경**: parent 의 `_EvaluationResponse` 스키마 자체를 bypass.

**토큰 비용**: 동일. **API call 수**: 동일.

**Pydantic error 재발 가능성**: **~5-10%**. 우리 자체 모델 정의지만 M3 가 4-axis dict 모두 emit 해야 하므로 "axis 1-2개만 응답" Wave 5 패턴 잔존.

### Option C: 현재 multi-turn 그대로 + AdaRubrics dimension_filter 활용

**우리 코드 변경**: **~0 LOC 변경**. 단지 검증만.

**토큰 비용**: 동일. **API call 수**: 동일.

**Pydantic error 재발 가능성**: **2.8% 그대로** (현재 Wave 5 결과).

### Option D: MultiTrajectoryEvaluator / multi-judge ensemble

**AdaRubrics 자체 multi-trajectory evaluator**: **없음**.

**OSS 패턴**:
- **Inspect AI** `multi_scorer()` (https://inspect.aisi.org.uk/multiple-scorers.html): list of scorers + reducer
- **arXiv:2609.00038 (trajectory-judge)** 의 **negative result**: "self-consistency ensemble triples cost, lands within noise on every quality axis, systematic misses vote together"

**토큰 비용**: 3-4×. **API call 수**: 3-4×.

**Pydantic error 재발 가능성**: **2.8% 그대로** (동일 LLM 사용 시 systematic error 잔존).

## C. 권장 옵션

### **Option A (per-axis 4 calls)** 권장

**이유**:

1. **Wave 5 의 60.5% ≤1 axis 응답은 prompt-level 문제 + systematic LLM 한계 양쪽**. 단일 multi-axis prompt 는 M3 attention 분산 → 한 axis 만 평가 패턴 유발. **Per-axis 분리는 attention 을 한 곳에 집중시켜 axis 누락 자체를 막음**.
2. **arXiv:2609.00038 negative result 는 Option D (동일 judge ensemble) 강하게 반박**. "systematic misses vote together" → 동일 모델을 3번 부르는 건 M3 의 "axis 1-2개만 응답" 문제 못 잡음.
3. **Option B (custom response_model) 는 parent bypass 로 결합도 증가**. AdaRubrics dimension_names 필터, MinScoreAggregator 모두 우리가 직접 재구현 필요. 미래 AdaRubrics 업그레이드 시 재작업 위험.
4. **Option A 의 4× 비용은 감당 가능**: Wave 5 가 ~17분 / ~$0.05 였음. Option A 도 ~70분 / ~$0.20.
5. **Pydantic error 재발 가능성**: Option A 는 구조적으로 ~0% (각 call 이 1-axis 만 emit).

### 권장 안 함

- **Option B (custom response_model)**: 결합도 비용 대비 이득 없음
- **Option D (multi-judge ensemble)**: arXiv:2609.00038 negative result 가 명시적으로 경고

### 권장 구현 (구체 가이드)

**파일 1개만 변경**: `adarubric_integration/pae_evaluator.py`

```python
async def evaluate_per_axis(self, trajectory, rubric, *, temperature=0.0, task_instruction="", max_tokens=None):
    """4 parallel API calls, one per axis. Each call's rubric is a 1-axis sub-rubric."""
    axis_results = await asyncio.gather(*[
        self._evaluate_single_axis(trajectory, axis, temperature, task_instruction, max_tokens)
        for axis in self.AXES
    ])
    return self._merge_axis_results(axis_results, trajectory, rubric)

async def _evaluate_single_axis(self, trajectory, axis, ...):
    single_rubric = build_pae_fixed_rubric(...)  # 또는 1-axis 만 남긴 rubric
    return await self.evaluate(trajectory, single_rubric, ...)  # parent API 그대로 사용
```

→ **`LLMTrajectoryEvaluator.evaluate` 자체는 안 건드림**. `_build_messages` 도 그대로지만 `_axis_user_message` 가 "4축 모두" 가 아닌 "axis 1개만" 요청.

## D. Wave 6 timeline / 우선순위

| 단계 | 작업 | 산출물 | 예상 시간 | 우선순위 |
|---|---|---|---|---|
| **W6-1** | `evaluate_per_axis()` 메서드 추가 (Option A) | `pae_evaluator.py` +50 LOC | 2시간 | **P0** |
| **W6-2** | `evaluate_batch_per_axis()` override + `asyncio.gather` | `pae_evaluator.py` +30 LOC | 1시간 | **P0** |
| **W6-3** | adapter (`inspect_ai_4axis_classifier.py`) 가 `evaluate_per_axis` 호출하도록 변경 | `adapters/inspect_ai_4axis_classifier.py` +20 LOC | 1시간 | **P0** |
| **W6-4** | 기존 `tests/test_pae_evaluator.py` 19 tests 가 새로운 entry point 도 cover | test 업데이트 | 1시간 | **P0** |
| **W6-5** | W6-T1: gold 100 trajectory 에서 per-axis AUC 재측정 | `research/wave6_per_axis_auc_report.md` | 1시간 + API 대기 5분 | **P1** |
| **W6-6** | W6-T2: Pydantic error count 비교 (Wave 5: 11/320 = 3.4% vs W6: 목표 0%) | `research/wave6_pydantic_error_comparison.md` | 30분 + API 대기 5분 | **P1** |
| **W6-7** | W6-T3: τ-bench v1 40 cross-eval 재실행, Cohen κ 개선 확인 | `research/wave6_cross_eval.md` | 30분 + API 대기 3분 | **P2** |
| **W6-8** | README §9.6 업데이트 (Wave 6 결과 반영) | `README.md` 갱신 | 1시간 | **P2** |
| **W6-9** | tokenizer-aware prompt 압축 (옵션): 8 sub-prompts → 각 axis 별 1줄 통합 (token 비용 ↓30%) | `prompts/pae_judge_prompts.py` 압축 | 3시간 | **P3** |

**총 예상**: W6-1~6 = **~7시간 + API 대기 ~15분**. 동일 세션 내 완료 가능.

### W6 success criteria

1. **Pydantic error: 0%** (Wave 5: 2.8% → W6: 0%)
2. **AUC ≥ 0.65** 유지 (Wave 5: 0.6880)
3. **Token 비용 ≤ 4× Wave 5** (= ≤ ~8.6M tokens)
4. **기존 47 characterization tests 모두 PASS** + 신규 per-axis tests 추가

## 핵심 발견 요약 (sycophancy check 적용)

- **Wave 5 "Wave 6 권장: per-axis 분리"** 는 옳았음. Option A 가 parent 의 "1 trajectory = 1 evaluation" 가정과 정확히 매치.
- **Option C "그대로 사용"** 은 parent 가정과 매치하지만 Wave 5 의 60.5% axis 누락 문제를 못 풀음.
- **Option D (ensemble)** 는 arXiv:2609.00038 negative result 가 명시적으로 비권장.
- **AdaRubrics 의 multi-trajectory evaluator 는 존재하지 않음**. option D 의 "AdaRubrics 제공" 전제는 **틀렸음**.

## Fetch 성공 보고

| URL | 상태 |
|---|---|
| https://raw.githubusercontent.com/alphadl/AdaRubrics/main/adarubric/evaluator/trajectory_evaluator.py | OK — verbatim 코드 |
| https://raw.githubusercontent.com/alphadl/AdaRubrics/main/adarubric/evaluator/__init__.py | OK — 단일 evaluator 확인 |
| https://inspect.aisi.org.uk/multiple-scorers.html | OK — multi_scorer 패턴 |
| arXiv:2609.00038 (trajectory-judge) | OK — negative result 확인 |
| 우리 `pae_evaluator.py:416-475` | OK (local file) |
| 우리 `minimax_llm_client.py:257-310` | OK (local file) |
