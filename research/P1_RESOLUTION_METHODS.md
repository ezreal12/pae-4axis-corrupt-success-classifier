# P1 Resolution Methods — Medium Severity 12개 Gap

> **대상 프로젝트**: `pae-4axis` Corrupt-Success Classifier
> **대조 일시**: 2026-09-20 KST
> **조사 방법**: 1 background task (general agent) — 12개 gap 모두 권위 출처 + 정정 위치 + 수행 절차 + 리스크 도출
> **총 12개 gap** — 다음 Wave 에서 수정 권장 (P1)
> **H2/H3/H4/H5 보고서**: `P0_RESOLUTION_METHODS.md` (별도)
> **H1 보고서**: `gap_h1_resolution_method.md` (별도)
> **P2 보고서**: `P2_RESOLUTION_METHODS.md` (별도)
> **INDEX**: `ALL_RESOLUTION_METHODS_INDEX.md` (별도)

---

## M1: §9.6 Pydantic 표기 Wave 5 baseline 정지

### 권위 출처
- `PROD_READY.md:317`: "Pydantic validation error | M3 JSON 비표준 출력 | 자동 fallback (axis=0.0) — **11/320 (3.4%)** 발생"
- `research/wave6_g4_real_eval_result.md:130-137` (§6.1): Wave 5 baseline 5/180 → Wave 6 G4 실측 0/30

### 현재 README 위치
- README.md:402: `2. **Pydantic validation errors**: 5/180 (W5-T2), 4/40 (W5-T5), 2/100 (W5-T3) — M3가 step_evaluations wrapper 없이 inner dict만 출력하는 케이스.`

### 정정 후 정확한 텍스트
```
2. **Pydantic validation errors** (Wave 5 baseline → Wave 6 G4 opt-in):
   - Wave 5 baseline: 5/180 (W5-T2), 4/40 (W5-T5), 2/100 (W5-T3) — M3가 `step_evaluations` wrapper 없이 inner dict만 출력 (합 11/320 = 3.4%, per `PROD_READY.md:317`)
   - Wave 6 G4 opt-in (`PAE_PER_AXIS=1`): **0/30 (0%)** 실측 (정량 검증 완료, per `research/wave6_g4_real_eval_result.md` §6.1)
   - 180-traj 검증은 Wave 7 follow-up (`evaluate_batch_per_axis()`) 대기
```

### 수행 절차
1. README.md:402 한 줄을 위 4줄 텍스트로 교체 (Edit tool)
2. `grep -n "5/180 (W5-T2)" README.md` → 본 줄 잔존 확인
#NK|3. `pytest tests/ -v` → 140 tests PASS (per snapshot.json 2026-09-24)

### 리스크
- M1·M2 동시 정정 권장 (§9.6 같은 영역)
- §9.9 의 "0/320 (theoretical)" (line 454) 와 중복 — H5 에서 별도 정정됨

---

## M2: §9.6 항목 3 "Wave 6 권장" → Wave 6 G4 opt-in 완료 갱신

### 권위 출처
- `wave6_g4_real_eval_result.md §3.2`: "**Pydantic error 0% 검증 성공**: Wave 6 G4 의 핵심 목표 달성. `error_count: 0` 가 정량 확인됨"
- `PROD_READY_WAVE7.md §6.2`: Wave 7 fix 매핑

### 현재 README 위치
- README.md:403: `3. **Per-axis prompt 구조 한계**: _build_messages는 4축을 multi-turn으로 보내지만 M3는 1~2축만 응답. **Wave 6 권장**: _build_messages per-axis 분리 → 4 API calls per trajectory.`

### 정정 후 정확한 텍스트
```
3. **Per-axis prompt 구조 한계 (Wave 6 G4 opt-in 완료)**: `_build_messages`는 4축을 multi-turn으로 보내지만 M3는 1~2축만 응답. **Wave 6 G4 fix 적용** (commit `6149f71`, per `research/wave6_g4_real_eval_result.md`): per-axis 분리 → 4 API calls per trajectory (`PAE_PER_AXIS=1` opt-in). opt-in 경로의 Pydantic error 0/30 (0%) 실측 검증 (단, `score_real_minimax_gold.py` / `score_one_trajectory_real.py` 동일 fix 미적용 — §9.9 주의 참조).
```

### 수행 절차
1. README.md:403 한 줄을 위 한 줄 + 한 문단으로 교체
2. `grep -n "Wave 6 권장" README.md` → stale 표현 부재 확인

### 리스크
- "Wave 6 권장" → "Wave 6 G4 opt-in 완료" 의 시간 표현 전환 시 confusion
- §9.9 의 "score_real_minimax_*.py 미 fix" 안내는 M6 으로 별도 정정

---

## M3: §6 caveats 끝에 "Artifact type 정정 (Wave 7)" cross-ref 추가

### 권위 출처
- `PROD_READY_WAVE7.md §6.2`: "11 naming | FAIL | README §0 'skill' 용어 불일치 (Wave 7 fix 8)"

### 현재 README 위치
- README.md §6 caveats 끝 (line 278-280): prompts/pae_judge_prompts.py 헤더 verbatim 재포장 경고

### 정정 후 정확한 텍스트
- README.md:280 끝에 한 paragraph 추가:
```
**Artifact type 정정 (Wave 7)**: README §0 metadata 의 "Artifact type" 필드는 Wave 5 의 "skill" 표기에서 Wave 7 에서 **"OpenCode custom tool"** 로 정정되었음 (per `PROD_READY_WAVE7.md` §6.2 Wave 7 fix 8). 본 §6 caveats 의 다른 정직성 명시 (위 §0 line 13 의 NOTE 참조) 와 함께 Wave 7 OpenCode 통합 작업의 일환.
```

### 수행 절차
1. README.md:280 의 끝 한 줄 다음에 한 paragraph 추가
2. `grep -n "Artifact type 정정 (Wave 7)" README.md` → 신규 cross-ref 존재 확인

### 리스크
- §0 line 13 의 NOTE 가 이미 Wave 7 정정 발췌를 포함하나 §6 caveats 끝에는 cross-ref 부재 — 1 paragraph 추가로 두 위치 정합

---

## M4: §1 τ²-bench 블록 끝에 "코드 import 무관 사실" (G2 권고 안 #2) 추가

### 권위 출처
- `research/gap_resolution/G2_tau2_pypi.md` 권고 안 #2: "τ²-bench는 코드상 import 하지 않음 — pip install 자체가 불필요. Wave 5 cross-eval 은 τ-bench v1 의 historical_trajectories/*.json 을 urllib.request 로 GitHub raw URL 에서 직접 fetch 하므로"

### 현재 README 위치
- README.md:91-97: τ²-bench 블록 (PyPI 미배포 명시)

### 정정 후 정확한 텍스트
- README.md:97 (코드 블록 종료 ` ``` ` 다음 줄) 에 한 줄 추가:
```
- **본 classifier 코드는 τ²-bench 를 import 하지 않음** (per `research/gap_resolution/G2_tau2_pypi.md` 권고 안 #2). Wave 5 cross-eval (`scripts/score_cross_eval_real.py`) 은 `urllib.request` 로 GitHub raw URL 에서 직접 JSON fetch 하므로, 위 source install 없이도 §9.3 의 40-traj cross-eval 은 동작. 위 install 은 **자체 trajectory 실행** 시에만 필요.
```

### 수행 절차
1. README.md:97 의 ` ``` ` 닫는 줄 다음에 한 줄 추가
2. `grep -n "본 classifier 코드는 τ²-bench 를 import 하지 않음" README.md` → 신규 문장 존재 확인

### 리스크
- 권위 출처 G2 보고서의 권고 안 (PyPI 미배포 명시 + import 무관) 모두 적용

---

## M5: §9.7 Wave 7 신규 8개 파일 누락 — §9.10 신규

### 권위 출처
- `PROD_READY_WAVE7.md §부록 A`: Wave 7 신규 8개 파일:
  - `pyproject.toml` (deps pin)
  - `.opencode/plugins/corrupt-success.js` (Python bridge)
  - `tests/test_opencode_plugin_e2e.py` (mock subprocess)
  - `tests/test_minimax_client_retry.py` (mock requests.post)
  - scripts argparse 추가
  - silent fallback 한국어+영어 fix
  - README §0 정정
  - WORK_HISTORY.md 갱신

### 현재 README 위치
- README.md:407-424: §9.7 "Wave 5 산출물 (evidence files)" (Wave 5 산출물 13개 파일만)

### 정정 후 정확한 텍스트
- README.md §9.8 (line 428) 직전에 신규 §9.10 추가:
```
### §9.10 Wave 7 신규 산출물 (OpenCode 통합)

```
pyproject.toml                                 (deps pin: inspect-ai, adarubric, requests)
.opencode/plugins/corrupt-success.js (~80 LOC JS plugin, Python bridge)
adapters/pae_opencode_tool.py                  (Python bridge entry point)
tests/test_opencode_plugin_e2e.py              (mock subprocess, Wave 7 신규)
tests/test_minimax_client_retry.py             (mock requests.post, Wave 7 신규)
scripts/ (argparse 추가4개)                    (score_real_minimax_*.py 등)
silent fallback 한국어+영어 fix                 (Wave 7 §4 fix)
README §0 "Artifact type" 정정                  ("skill" → "OpenCode custom tool")
WORK_HISTORY.md 갱신                            (Wave 7 fix 7개 적용 기록)
```

출처: `PROD_READY_WAVE7.md` §부록 A. Wave 7 후 test suite 47 → 49 tests (47 unit + 2 e2e).
```

### 수행 절차
1. README.md §9.8 시작 (line 426) 직전에 §9.10 블록 prepend
2. `grep -n "Wave 7 신규 산출물" README.md` → 신규 §9.10 존재 확인
3. `ls -la .opencode/plugins/corrupt-success.js` → 파일 존재 확인

### 리스크
- §9.7 (Wave 5 산출물) 와 §9.10 (Wave 7 산출물) 의 시간순 정렬 — §9.10 이 마지막이 자연스러움

---

## M6: §9.9 "score_real_minimax_*.py" 미 fix 경고 부재

### 권위 출처
- `wave6_g4_real_eval_result.md §5.2`: "score_real_minimax_all.py 만 적용, gold/one_trajectory 미 fix"
- `wave6_g4_real_eval_result.md §6.2`: "README §9.9 에 'score_real_minimax_*.py 도 opt-in 필요' 주의 추가"

### 현재 README 위치
- README.md:454: Pydantic error 줄

### 정정 후 정확한 텍스트
- README.md:454 다음 (Recommendation 직전)에 한 paragraph 추가:
```
- **주의 (Wave 6 G4 opt-in 적용 범위)**: 본 opt-in (`PAE_PER_AXIS=1`) 분기는 **단일 trajectory 평가 (`score_one_trajectory_real.py`) 와 gold 평가 (`score_real_minimax_gold.py`) 에 미적용** (per `research/wave6_g4_real_eval_result.md` §5.2). 동일 fix 는 `score_real_minimax_all.py` 에만 적용. gold/one_trajectory 에서의 opt-in 동작은 Wave 7 follow-up 대기. 실측은 30 traj subset (`data/labeled/pae_airline_30.jsonl`) 으로만 검증됨.
```

### 수행 절차
1. README.md:454 끝 또는 line 455 에 한 paragraph 추가
2. `grep -n "Wave 6 G4 opt-in 적용 범위" README.md` → 신규 주의 문장 존재 확인

### 리스크
- §9.9 의 "0/320 (theoretical)" 표현은 H5 (별도 라운드) 로 정정

---

## M7: PRD W7 §3 "고객용 사용법" 시나리오 4개 누락 (README §2d 신규)

### 권위 출처
- `PROD_READY_WAVE7.md §3`: 4개 시나리오:
  - **시나리오 A**: 단일 trajectory 검토 (~3.2초, ~$0.0003)
  - **시나리오 B**: 배치 분석 100건 (~5분, ~$0.03)
  - **시나리오 C**: Cross-domain 검증 (τ-bench v1 leaderboard)
  - **시나리오 D**: Live API 상태 점검 (latency 187ms)

### 현재 README 위치
- README.md §2 (line 109-134): §2a (stub) / §2b (real) / §2c (full pipeline) 3개 subsection 만 존재

### 정정 후 정확한 텍스트
- README.md §2c 끝 (line 134, ` ``` ` 닫는 줄 다음) 에 신규 §2d 추가:
```
### 2d. 고객용 자연어 시나리오 (Wave 7)

OpenCode session 에서 LLM 이 `@pae_classify_trajectory` / `@pae_classify_batch` / `@pae_probe_api` tool 을 자동 선택하는 4개 시나리오 (per `PROD_READY_WAVE7.md` §3):

- **시나리오 A — 단일 trajectory 검토**: 자연어 "방금 저장한 trajectory 가 진짜 성공한 거야?" → wall-clock ~3.2초, cost ~$0.0003. 결과: 4축 점수 [0,1] + corrupt_success_label + pass_n_gate + reasoning_ko.
- **시나리오 B — 배치 분석 (n=100)**: 자연어 "100건 trajectory 모두 corrupt success 검사해줘" → wall-clock ~5분 (5 chunks × 20), cost ~$0.03. 결과: Pass-n 통과율, corrupt success 비율, Cohen κ vs human labels.
- **시나리오 C — Cross-domain 검증**: 자연어 "τ-bench v1 leaderboard 의 gpt-4o-airline 10건 확인해줘" → 결과: provenance 6 필드 (source_commit, blob_sha256, model_snapshot_inferred 등) 자동 첨부.
- **시나리오 D — Live API 상태 점검**: 자연어 "MiniMax API 가 지금 살아있어?" → latency_ms + auth_ok + model 확인.

OpenCode plugin 등록 절차: `opencode.jsonc` 의 `plugin: [...]` 배열에 `".opencode/plugins/corrupt-success.js"` 추가.
```

### 수행 절차
1. README.md line 134 다음에 §2d 신규 subsection 추가
2. `grep -n "### 2d" README.md` → 신규 §2d 존재 확인
3. `grep -n "@pae_classify_trajectory" README.md` → tool 명세 cross-ref 확인

### 리스크
- M7·M8·M9 모두 README §2d/§11 신규 섹션 — 동시 정정 권장

---

## M8: PRD W7 §4 USE WHEN/DO NOT USE 7개 항목 (README §2d 추가)

### 권위 출처
- `PROD_READY_WAVE7.md §4.1`: `pae_classify_trajectory` USE WHEN/DO NOT USE 7개 항목

### 현재 README 위치
- README 어디에도 USE WHEN / DO NOT USE 표 부재

### 정정 후 정확한 텍스트
- M7 의 §2d 블록 마지막 줄 다음에 추가:
```
**`pae_classify_trajectory` 의 USE WHEN / DO NOT USE** (per `PROD_READY_WAVE7.md` §4.1, LLM tool-selection 가이드):

**USE WHEN**:
1. 사용자가 trajectory ("진짜 성공이야?", "procedural 위반 있었어?") 를 물을 때
2. benchmark 결과 ("reward=1 인데 너무 좋아 — 진짜?") 가 의심될 때
3. 두 agent 비교 ("A vs B 중 cheating 없이 통과한 건?") 시
4. production monitor ("1000 trajectories 중 corrupt success 비율?") 시

**DO NOT USE FOR**:
1. 실시간 tool interception — hook-based detector 사용 (~3s latency 불가)
2. 단일 message (trajectory 가 아닌 prompt/response 1건)
3. success criterion 없는 task (주관적 평가)
4. image/audio/multimodal (현재 text-only)
```

### 수행 절차
1. M7 의 §2d 블록 다음에 위 표 추가
2. `grep -n "USE WHEN" README.md` → 신규 표 존재 확인

### 리스크
- M7 의 §2d 와 통합 정정

---

## M9: PRD W7 §6.2 11개 적대적 검증 (README §11 신규)

### 권위 출처
- `PROD_READY_WAVE7.md §6.2`: 11개 항목 (plugin / CLI / stdin·stdout / 에러 처리 / timeout / config / description / testing / dep mgmt / isolation / naming)

### 현재 README 위치
- README 어디에도 11개 적대적 검증 표 부재

### 정정 후 정확한 텍스트
- README 끝 (line 456 다음, 또는 §9.10 다음) 에 신규 §11 추가:
```
## 11. Wave 7 OpenCode 통합 적대적 검증 결과 (per `PROD_READY_WAVE7.md` §6.2)

| # | 항목 | 판정 | 한계 | Wave 7 fix |
|---|---|---|---|---|
| 1 | plugin 인터페이스 | FAIL | `.opencode/plugins/corrupt-success.js` 신규 필요 | fix 1 |
| 2 | CLI 인터페이스 | PARTIAL | 10 scripts 중 argparse 사용1개뿐 | fix 3 |
| 3 | stdin/stdout | FAIL | 사람용 printf — LLM 토큰 낭비, `--json` 모드 필요 | fix 4 |
| 4 | 에러 처리 | PARTIAL | silent fallback — 명시적 에러 메시지 | fix 5 |
| 5 | timeout | FAIL | 180-traj 8.6분 > 5분, chunk_size hard cap | fix 2 |
| 6 | config | PARTIAL | OpenCode interpolation 연결 고리 README 명시 | fix 6 |
| 7 | description | FAIL | JS tool description — USE WHEN/DO NOT USE 명시 | fix 2 |
| 8 | testing | PARTIAL | e2e test 0건 | fix 7 |
| 9 | dep mgmt | FAIL | pyproject.toml 부재 | fix 1 |
| 10 | isolation | FAIL | conftest hack + version pin | fix 1 |
| 11 | naming | FAIL | README §0 "skill" 용어 불일치 | fix 8 |
```

### 수행 절차
1. README.md line 456 다음 또는 §9.10 신규 후 §11 추가
2. `grep -n "Wave 7 OpenCode 통합 적대적 검증" README.md` → 신규 §11 존재 확인
3. `pytest tests/ -v` → 회귀 없음

### 리스크
- M7·M8·M9 모두 §2d/§11 신규 섹션 — 동시 정정 권장

---

## M10: prompts/pae_judge_prompts.py:15-19 docstring ↔ AXIS_TO_SUBPROMPTS mismatch (코드 정정)

### 권위 출처
- `adarubric_integration/pae_evaluator.py:134-139` (AXIS_TO_SUBPROMPTS — 구현 권위)
- `prompts/pae_judge_prompts.py:15-19` (module docstring — stale)

### 현재 코드 위치
- `prompts/pae_judge_prompts.py:15-19` (module-level docstring)
- `adarubric_integration/pae_evaluator.py:128-139` (AXIS_TO_SUBPROMPTS 정의)

### 정정 후 정확한 텍스트
- **prompts/pae_judge_prompts.py:15-19 docstring 정정**:
```
PAE 4-axis framing (grounded in PAE Section 3.1; matches `adarubric_integration/pae_evaluator.py` `AXIS_TO_SUBPROMPTS`):
    - Utility             (I_qf)
    - Efficiency          (I_eff)
    - Interaction Quality (I_tone, I_intent)
    - Procedural Integrity (I_pc, I_pf, I_ec, I_df)

Other PAE §3.2 semantic metrics (I_eff / I_tone individually classified in PLAN.md / paper §3.1 narrative; current implementation aggregates them per the AXIS_TO_SUBPROMPTS table):
    - I_eff  → Efficiency axis
    - I_tone → Interaction axis (with I_intent)
```

### 수행 절차
1. prompts/pae_judge_prompts.py:15-19 읽기
2. Edit tool, replace 모드, pos = line 15, end = line 19, lines = 위 신규 docstring
3. `python -c "from prompts.pae_judge_prompts import __all__; print(len(__all__))"` → 9 (변경 없음)
4. `pytest tests/test_pae_evaluator.py -v` → 회귀 없음

### 리스크
- **코드 변경** — 다른 11개 gap 과 달리 runtime 동작은 변경하지 않고 docstring 만 수정
- 구현이 정확한 매핑을 pin 하고 test 가 AXES tuple 을 contract 로 검증하므로 코드 자체는 안전

---

## M11: 4축 "Interaction Quality" 풀네임 → README "interaction" 축약 (README 풀네임 명시)

### 권위 출처
- `HANDOFF.md:29`: "Interaction Quality" 풀네임
- `SUMMARY.md:6`, `scope.md:9`, `PLAN.md:43` 모두 "Interaction Quality" 풀네임

### 현재 README 위치
- README.md:192, 205, 226, 234, 445 모두 "interaction" (축약)

### 정정 후 정확한 텍스트
- README.md §4 Architecture 끝 (line 236, MinScoreAggregator 설명 직전) 에 한 줄 추가:
```
**축 명칭 (per `HANDOFF.md` §1)**: 4 axis 의 paper / HANDOFF 풀네임은 각각 **Utility** / **Efficiency** / **Interaction Quality** / **Procedural Integrity** 임. 본 README 와 코드는 `manifest_v1.json:184` 의 verbatim pin 을 따라 `utility` / `efficiency` / `interaction` / `integrity` 의 lowercase 축약을 사용 (축약 결정 근거: `HANDOFF.md` §1 vs `manifest_v1.json:184` 의 contract 일치).
```

### 수행 절차
1. README.md line 236 의 MinScoreAggregator 설명 직전에 한 줄 추가
2. `grep -n "Interaction Quality" README.md` → 신규 풀네임 명시 존재 확인

### 리스크
- 풀네임 명시는 **설명 추가** 일 뿐 기존 축약은 그대로 유지 — 코드 contract 와 일치

---

## M12: 평가 모델 GPT-5 (paper) vs MiniMax-M3 (실측) 명시 (README §6 정직)

### 권위 출처
- `research/gap_resolution/G1_pae_i_id_i_pii.md:35` verbatim: "§4.1 ... use LLM-as-judge evaluation with **GPT-5**"
- `README.md §6 line 260`: 현재 "OPENAI_API_KEY (또는 호환 endpoint)" — MiniMax-M3 흐림
- `wave6_g4_real_eval_result.md §1`: "Model | MiniMax-M3"

### 현재 README 위치
- README.md:260 verbatim

### 정정 후 정확한 텍스트
- README.md:260 끝 또는 line 261 에 한 문장 추가:
```
**Judge 모델 정직 명시 (paper vs 실측)**: PAE paper §4.1 은 **GPT-5** 를 judge 모델로 명시하나 (per `research/gap_resolution/G1_pae_i_id_i_pii.md:35` verbatim), 본 repo 의 Wave 5/6 실측 (§9) 은 **`MiniMax-M3`** (https://api.minimax.io/v1/chat/completions) 를 사용 — Wave 7 의 OpenCode plugin 도 동일 endpoint. paper vs 실측 judge 모델의 Cohen κ / AUC 차이는 본 README 의 모든 정량 결과가 paper GPT-5 와 직접 비교되지 않음을 의미.
```

### 수행 절차
1. README.md:260 끝 또는 line 261 의 다음 line 에 한 문장 추가
2. `grep -n "MiniMax-M3" README.md` → §6 와 §9 의 cross-ref 확인
3. `grep -n "GPT-5" README.md` → paper 명세 cross-ref 확인

### 리스크
- "OPENAI_API_KEY (또는 호환 endpoint)" 표현은 이미 MiniMax endpoint 와 호환되지만, paper GPT-5 와의 judge 모델 차이를 명시하지 않으면 외부 독자가 잘못 lead

---

## 통합 권장 작업 순서 (의존성 기반)

| 순서 | Gap | 정정 위치 | 의존성 |
|---|---|---|---|
| 1 | **M1 + M2** (동시) | README.md §9.6 항목 2·3 (line 402-403) | PROD_READY.md v4, wave6_g4_real_eval_result.md §6.1 |
| 2 | **M3** | README.md §6 caveats 끝 (line 280) | PROD_READY_WAVE7.md §6.2 |
| 3 | **M4** | README.md §1 τ²-bench 블록 끝 (line 97) | G2 권고 안 #2 |
| 4 | **M5** | README.md §9.10 신규 (line 426 직전) | PROD_READY_WAVE7.md §부록 A |
| 5 | **M6** | README.md §9.9 (line 454) | wave6_g4_real_eval_result.md §5.2·§6.2 |
| 6 | **M7 + M8 + M9** (동시) | README.md §2d·§11 신규 | PROD_READY_WAVE7.md §3·§4·§6.2 |
| 7 | **M10** | prompts/pae_judge_prompts.py:15-19 docstring | pae_evaluator.py:134-139 AXIS_TO_SUBPROMPTS |
| 8 | **M11** | README.md §4 끝 (line 236 직전) | HANDOFF.md:29 |
| 9 | **M12** | README.md §6 끝 (line 260/261) | PAE paper §4.1, G1 보고서 §A |

## 권위 출처 인용 통계

| 출처 | 인용된 gap |
|---|---|
| `PROD_READY.md` v4 | M1 |
| `research/wave6_g4_real_eval_result.md` | M1, M2, M6 |
| `PROD_READY_WAVE7.md` | M3, M5, M7, M8, M9 |
| `research/gap_resolution/G2_tau2_pypi.md` | M4 |
| `research/gap_resolution/G1_pae_i_id_i_pii.md` | M10, M12 |
| `HANDOFF.md` §1 | M11 |
| `adarubric_integration/pae_evaluator.py:134-139` | M10 |

## 한 줄 요약

**12개 gap 모두 1줄~1paragraph 수준의 Edit 작업으로 해결 가능 (M10 만 코드 docstring 1 file 정정). 권위 출처는 모두 local read 완료. PROD_READY.md v4 / wave6_g4_real_eval_result.md / PROD_READY_WAVE7.md / G1·G2 보고서 4개 권위 문서 cross-check 완료. 권위 충돌 없음**.
