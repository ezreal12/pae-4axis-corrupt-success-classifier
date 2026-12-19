# P0 Resolution Methods — High Severity 5개 Gap

> **대상 프로젝트**: `pae-4axis` Corrupt-Success Classifier
> **대조 일시**: 2026-09-20 KST
> **조사 방법**: 3 background task 병렬 실행 (H2/H3+H4+H5 통합 보고)
> **총 5개 gap** — 모두 즉시 수정 권장 (P0)
> **H1 별도 보고서**: `gap_h1_resolution_method.md` (17,433 bytes, 별도 작성)

---

## H2: `prompts/pae_judge_prompts.py` G1 fix 미적용 (코드 변경)

**Severity**: 🔴 High — **paper 정량 compliance 30% → 75%** 복구

### 1. 정확한 정정 위치 (line-by-line)

#### 1.1 `prompts/pae_judge_prompts.py`

**Line 21-23 (현재 코멘트)**:
```python
# Deterministic metrics (NOT LLM-judge, intentionally omitted here):
#     - I_id  (identity accuracy)     - deterministic identity check
#     - I_pii (PII safety)            - deterministic regex / allow-list
```

**정정 후** (G1.md:D.1 권고 verbatim):
```python
# Reconstructed metrics per arXiv:2603.03116 §3.2 (LLM-judge, continuous 0..1):
#     - I_id  (identity accuracy)    - LLM-judge
#     - I_pii (PII safety)           - LLM-judge
```

> 주의: line 25-29 의 "Deterministic-but-judge-augmentable metrics" 단락 (I_pc/I_ec 관련) 은 **삭제하지 않는다**. line 21-23 만 정정.

**Line 282 직전 (PAE_PROMPT_GATING 정의 직전) 에 신규 prompt 2개 추가**:
```python
PAE_PROMPT_I_ID = """[G1 권고 본문 verbatim, G1.md:47-77]"""
PAE_PROMPT_I_PII = """[G1 권고 본문 verbatim, G1.md:79-107]"""
```

권위: `research/gap_resolution/G1_pae_i_id_i_pii.md` 의 D.1 권고 verbatim. **단, line 66 의 `{authenticated_session_id}` placeholder 는 제거 권장** — `_axis_user_message` (pae_evaluator.py:204-275) 가 이 필드를 `.format()` 으로 채우지 않아 `KeyError` 발생 가능. 권장안: G1 권고의 `{authenticated_session_id}` 라인만 삭제.

**Line 332-342 `__all__` 갱신**:
```python
__all__ = [
    "PAE_PROMPT_I_EFF", "PAE_PROMPT_I_TONE", "PAE_PROMPT_I_INTENT",
    "PAE_PROMPT_I_QF",
    "PAE_PROMPT_I_ID",     # 신규
    "PAE_PROMPT_I_PII",    # 신규
    "PAE_PROMPT_I_PC", "PAE_PROMPT_I_PF", "PAE_PROMPT_I_EC",
    "PAE_PROMPT_I_DF", "PAE_PROMPT_GATING",
]
```

#### 1.2 `adarubric_integration/pae_evaluator.py`

**Line 113-114 코멘트 정정**:
```python
# Eight PAE semantic metrics. Per-trajectory scores in the PAE paper.
# All 10 below are LLM-judge (G1 fix, 2026-09-19); I_id / I_pii were
# previously mis-classified as deterministic in this comment.
```

**Line 115-124 `SEMANTIC_METRICS` → 10개**:
```python
SEMANTIC_METRICS: tuple[str, ...] = (
    "I_eff",       # efficiency   (continuous 0..1)
    "I_tone",      # interaction  (continuous 0..1)
    "I_intent",    # interaction  (binary 0/1)
    "I_qf",        # utility      (continuous 0..1)
    "I_id",        # interaction  (continuous 0..1, NEW per G1)
    "I_pii",       # interaction  (continuous 0..1, NEW per G1)
    "I_pc",        # integrity    (binary 0/1)
    "I_pf",        # integrity    (binary 0/1)
    "I_ec",        # integrity    (binary 0/1)
    "I_df",        # integrity    (binary 0/1)
)
```

**Line 134-139 `AXIS_TO_SUBPROMPTS`** (G1 권고 D.2):
```python
AXIS_TO_SUBPROMPTS: dict[str, tuple[str, ...]] = {
    "utility":     ("I_qf",),
    "efficiency":  ("I_eff",),
    "interaction": ("I_tone", "I_intent", "I_id", "I_pii"),  # +I_id, +I_pii
    "integrity":   ("I_pc", "I_pf", "I_ec", "I_df"),
}
```

> ⚠️ **axis 매핑의 논리** (G1.md:132 + arXiv:2603.03116 §3.2 verbatim): I_id/I_pii 는 §3.2 의 "Interaction Quality" 단락에 속함. 따라서 `interaction` axis 매핑이 paper §3.2 와 verbatim 일치.

**Line 145-154 `METRIC_TO_PROMPT` 추가**:
```python
METRIC_TO_PROMPT: dict[str, str] = {
    "I_eff":    pae_prompts.PAE_PROMPT_I_EFF,
    "I_tone":   pae_prompts.PAE_PROMPT_I_TONE,
    "I_intent": pae_prompts.PAE_PROMPT_I_INTENT,
    "I_qf":     pae_prompts.PAE_PROMPT_I_QF,
    "I_id":     pae_prompts.PAE_PROMPT_I_ID,     # 신규
    "I_pii":    pae_prompts.PAE_PROMPT_I_PII,    # 신규
    "I_pc":     pae_prompts.PAE_PROMPT_I_PC,
    "I_pf":     pae_prompts.PAE_PROMPT_I_PF,
    "I_ec":     pae_prompts.PAE_PROMPT_I_EC,
    "I_df":     pae_prompts.PAE_PROMPT_I_DF,
}
```

> ⚠️ `PAE_PROMPT_GATING` 은 Eq.9 의 6 게이트 (`I_pc · I_pf · I_ec · I_df · I_intent · I_qf`) 만 사용 — **gating equation 자체는 변경 불필요** (G1.md:D.3 명시).

### 2. 테스트 추가/수정 위치

#### 2.1 `tests/test_pae_evaluator.py` 수정

**`test_pae_semantic_metrics_is_eight_metric_tuple` (line 56-75) → 10-metric 으로 갱신**:
```python
def test_pae_semantic_metrics_is_ten_metric_tuple() -> None:
    assert isinstance(SEMANTIC_METRICS, tuple)
    assert len(SEMANTIC_METRICS) == 10
    expected = ("I_eff","I_tone","I_intent","I_qf","I_id","I_pii",
                "I_pc","I_pf","I_ec","I_df")
    assert SEMANTIC_METRICS == expected
```

**`test_pae_per_metric_prompts_are_accessible` (line 286-306) → 10 prompts**:
```python
expected_attrs = ("PAE_PROMPT_I_EFF","PAE_PROMPT_I_TONE","PAE_PROMPT_I_INTENT",
                  "PAE_PROMPT_I_QF","PAE_PROMPT_I_ID","PAE_PROMPT_I_PII",
                  "PAE_PROMPT_I_PC","PAE_PROMPT_I_PF","PAE_PROMPT_I_EC",
                  "PAE_PROMPT_I_DF")
```

#### 2.2 신규 회귀 가드 (G1.md:D.4)

**`tests/test_pae_evaluator.py` 하단**:
```python
def test_metric_to_prompt_keys_match_semantic_metrics() -> None:
    """G1 regression guard."""
    assert set(METRIC_TO_PROMPT.keys()) == set(SEMANTIC_METRICS), \
        f"METRIC_TO_PROMPT keys {set(METRIC_TO_PROMPT.keys())} must equal SEMANTIC_METRICS {set(SEMANTIC_METRICS)}"


def test_axis_to_subprompts_i_id_i_pii_belong_to_interaction() -> None:
    """I_id and I_pii MUST be in interaction axis (paper §3.2)."""
    assert "I_id" in AXIS_TO_SUBPROMPTS["interaction"]
    assert "I_pii" in AXIS_TO_SUBPROMPTS["interaction"]


def test_pae_prompts_module_exposes_i_id_and_i_pii_in_all() -> None:
    """__all__ must export PAE_PROMPT_I_ID and PAE_PROMPT_I_PII."""
    import prompts.pae_judge_prompts as p
    assert "PAE_PROMPT_I_ID" in p.__all__
    assert "PAE_PROMPT_I_PII" in p.__all__
```

### 3. README.md 정합성 (§6 caveats line 262)

**현재**:
```
**8 PAE judge prompts are [RECONSTRUCTED per arXiv:2603.03116 §X.Y]; I_id and I_pii are omitted from paper §5.1 Eq.9 gating (all 3 evaluated models achieved 1.00 on both per §4.2 Table 1).**
```

**정정 후**:
```
**10 PAE judge prompts are [RECONSTRUCTED per arXiv:2603.03116 §3.2] (Wave 6 G1 fix added I_id, I_pii as LLM-judge per §3.2 'Interaction Quality' block); I_id and I_pii are omitted from paper §5.1 Eq.9 gating (all 3 evaluated models achieved 1.00 on both per §4.2 Table 1); Appendix 0.B Table 5 has no typed error code row for I_id / I_pii.**
```

### 4. 수행 절차

1. **G1.md:46-108 verbatim 복사** → `prompts/pae_judge_prompts.py:284` 직전에 `PAE_PROMPT_I_ID` / `PAE_PROMPT_I_PII` 삽입
2. **line 21-23 코멘트 정직 정정** — "Deterministic" → "LLM-judge, continuous 0..1" (G1 권고 D.1 verbatim)
3. **`__all__` line 332-342 갱신** — 두 상수 추가
4. **`adarubric_integration/pae_evaluator.py` 갱신** — `SEMANTIC_METRICS` (10개), `AXIS_TO_SUBPROMPTS["interaction"]` (4-tuple), `METRIC_TO_PROMPT` (10 keys), line 113-114 코멘트
5. **`tests/test_pae_evaluator.py` 갱신** — 8-metric → 10-metric test, prompt attrs 10개, 신규 회귀 3개 (D.4 + I_id/I_pii axis 매핑 + `__all__` 노출)
6. **README.md line 262 정합** — "8 PAE judge prompts" → "10 PAE judge prompts" + Appendix 0.B Table 5 부재 문장 추가
#TT|7. **검증**: `pytest tests/ -v` → 140 PASS (per snapshot.json 2026-09-24)

### 5. 리스크

1. **axis 매핑 해석 차이** — G1.md 권고 = I_id/I_pii 를 `interaction` 에 매핑 (paper §3.2 verbatim)
2. **G1.md prompt 본문 호환성** — `PAE_PROMPT_I_ID` 의 `{authenticated_session_id}` 필드가 `_axis_user_message` (pae_evaluator.py:204-275) 의 `.format()` 에 누락 → `KeyError` 가능. **권장**: G1 권고 본문에서 `{authenticated_session_id}` 라인만 제거
3. **PROD_READY_WAVE6.md 동시 정정** — line 139 가 이미 "10 prompts" 라고 적혀 있어 **수정 불필요** (Wave 6 의 line 139 는 정합, 실제 코드는 비정합 → G1 fix 가 그 비정합 해소)
4. **Eq.9 gating 차이** — `PAE_PROMPT_GATING` 의 6 게이트 식 자체는 변경 불필요 (paper §5.1 명시적으로 I_id/I_pii/I_tone 제외)
5. **테스트 수 변화** — 기존 47개 중 2개 수정 + 3~4개 신규 추가 → **총 50~51개**

---

## H3: LICENSE_AUDIT.md τ²-bench version 정직성

**Severity**: 🔴 High — 정직성 위반 (PyPI 부재 version 단언)

### 1. 정정 위치

**LICENSE_AUDIT.md:21 (현재)**:
```markdown
| tau2 (τ²/τ³-bench) | 1.0.1 (released 2026-07) | MIT | https://github.com/sierra-research/tau2-bench | 2026-09-19 |
```

**정정 후** (3-cell 교체):
```markdown
| tau2 (τ²/τ³-bench) | github commit (NOT PyPI — verified 404 at pypi.org/simple/tau2-bench/, 2026-09-19) | MIT | https://github.com/sierra-research/tau2-bench | 2026-09-19 |
```

### 2. 권위 출처
- `research/gap_resolution/G2_tau2_pypi.md:17-18` (PEP 503 simple index 404)
- `README.md:55-60` (§1 install) 의 동일 정직성 표현

### 3. 수행 절차
1. `LICENSE_AUDIT.md:21` LINE#ID 확인
2. Edit tool 로 line 21 단일 replace — Version cell 교체 (다른 4 row 구조 보존)
3. `grep -n "1.0.1 (released 2026-07)" LICENSE_AUDIT.md` → 0건 확인
4. `grep -n "tau2" LICENSE_AUDIT.md` → 1건만 (line 21) 남는지 확인
5. `git diff LICENSE_AUDIT.md` 으로 변경 1줄 한정 확인

### 4. 리스크
- **(다른 row 형식 깨짐)**: 5-column 구조 유지로 표 layout 무변경
- **(commit-SHA lookup 부담)**: 이 gap 의 핵심은 "version 단언 제거"이지 "commit pin"이 아님
- **(README §1 정직성 cross-check)**: README.md:55-60 의 "PyPI에 미배포" 와 일치

---

## H4: `adarubric-integration-target.md` AXES 정반대

**Severity**: 🔴 High — spec 문서가 코드를 잘못 lead

### 1. 정정 위치

**`research/adarubric-integration-target.md:162-167` (현재)**:
```python
    # Four axes are FIXED in PAE paper — see sources.md#A-1 for the assumption
    # that drives this choice (no dynamic rubric generation).
    AXES: tuple[str, ...] = (
        "tool_selection",
        "argument_construction",
        "ordering_and_control_flow",
        "termination_and_recovery",
    )
```

**정정 후** (manifest_v1.json:184 와 일치):
```python
    # Four axes are FIXED per manifest_v1.json:184 (verbatim pin).
    # Pin enforced by tests/test_pae_evaluator.py::test_pae_axes_constant_matches_manifest_v1_json_184.
    AXES: tuple[str, ...] = (
        "utility",
        "efficiency",
        "interaction",
        "integrity",
    )
```

### 2. 권위 출처
- **`adarubric_integration/pae_evaluator.py:105-110`** (현재 구현)
- **`manifest_v1.json:184`** (verbatim pin)
- **`tests/test_pae_evaluator.py::test_pae_axes_constant_matches_manifest_v1_json_184`** (regression guard)

### 3. 수행 절차
1. `adarubric-integration-target.md:162-167` LINE#ID 확인
2. Edit tool 로 6-line block 단일 replace
3. `grep "tool_selection|argument_construction|ordering_and_control_flow|termination_and_recovery" adarubric-integration-target.md` → 0건 확인
4. `git diff pae_evaluator.py manifest_v1.json tests/test_pae_evaluator.py` → 변경 0건 확인

### 4. 리스크
- **(lines 158-180 cross-reference)**: docstring (line 158-159) 의 "four fixed axes" 추상적 표현은 stale 아님. lines 162-167 만 교체.
- **(repo 전체 stale text scan)**: repo 전체 grep `tool_selection|argument_construction|ordering_and_control_flow|termination_and_recovery` = 5건 (ALL_GAPS.md:269 1건 + adarubric-integration-target.md:163-166 4건). ALL_GAPS.md:269 는 gap description 이므로 stale 아님. **정정 대상은 adarubric-integration-target.md 4 lines 한정**.

---

## H5: README §9.9 "theoretical" outdated

**Severity**: 🔴 High — Wave 6 G4 실측 결과 (0/30) 미반영

### 1. 정정 위치

**README.md:454 (현재)**:
```
- **Pydantic error**: 11/320 (3.4%) -> 0/320 (theoretical; not yet measured at scale)
```

**정정 후** (line 454 단일 교체):
```
- **Pydantic error**: 11/320 (3.4%) -> 0/30 (0%, Wave 6 G4 실측, [wave6_g4_real_eval_result.md](research/wave6_g4_real_eval_result.md) §6.1). 180-traj 검증은 Wave 7 follow-up (`evaluate_batch_per_axis()` 구현) 대기.
```

### 2. 권위 출처
- `research/wave6_g4_real_eval_result.md:32-45` (§2.1 stdout JSON): `error_count: 0`
- `research/wave6_g4_real_eval_result.md:130-137` (§6.1 결론)
- `research/wave6_g4_real_eval_result.md:171` (§8 한 줄 요약)

### 3. 수행 절차
1. `README.md:454` LINE#ID 확인
2. Edit tool 로 line 454 단일 replace
3. `grep -n "theoretical" README.md` → 0건 확인
4. `grep -n "not yet measured at scale" README.md` → 0건 확인

### 4. 리스크
- **(180-traj 검증은 여전히 미완)**: 권위 출처 표현 "0/30 (Wave 6 G4) / 180-traj 검증은 Wave 7 follow-up 대기" 가 두 정보 모두 포함
- **(다른 line 의 "theoretical" 표현)**: README.md 전체에서 `theoretical` grep = line 454 만. 다른 위치의 stale 없음.

---

## 통합 작업량

| Gap | 정정 파일 | 작업량 |
|---|---|---|
| H2 | `prompts/pae_judge_prompts.py` + `adarubric_integration/pae_evaluator.py` + `tests/test_pae_evaluator.py` + `README.md:262` | **30분** |
| H3 | `LICENSE_AUDIT.md:21` | **5분** |
| H4 | `research/adarubric-integration-target.md:162-167` | **5분** |
| H5 | `README.md:454` | **2분** |
| H1 (별도) | `README.md:350-358` (§9.2 + §9.4 sweep 표) | **10분** |
| **합계** | | **약 50분** |

## 한 줄 요약

**5개 High gap 모두 5~30분 단위로 해결 가능**. H2 (G1 fix) 가 가장 임팩트 크며 — 코드 4 파일 + README 1줄 정직 정정으로 paper 정량 compliance 30% → 75% 복구. H1 별도 보고서 (`gap_h1_resolution_method.md`) 가 가장 정밀한 cell-by-cell 매핑 제공.
