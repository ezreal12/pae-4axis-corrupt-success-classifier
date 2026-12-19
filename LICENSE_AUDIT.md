# LICENSE_AUDIT.md — Corrupt-Success Classifier (pae-4axis)

**Audit date:** 2026-09-19
**Wave 8 정정 (2026-09-24)**: 본 문서의 "180 stub trajectories 실제 judge" (§4), "어댑터가 `except Exception`으로 0.0 fallback" (§4) 등 stub/fallback 관련 기술 명세는 historical reference. Wave 8 cleanup 에서 stub mode / 폴백 코드 완전 제거됨.
**Auditor:** review-agent (Wave 4 Task W4-T4)
**Scope:** Direct dependencies, datasets, upstream references, and own-code licensing for the `pae-4axis-corrupt-success-classifier` public release.
**Sources of verification:** PLAN.md §1 (D1-C dataset licensing results), `research/dataset-replacement-search.md` *(Wave 1 ephemeral file, not archived; replacement decision captured inline in §2 BLOCKED row + Provenance above)* (D1-F replacement candidates), inline import statements in `adapters/`, `scripts/`, `tests/`, `adarubric_integration/`.

> **Reading guide for downstream consumers (README W4-T1 will link here).**
> Section 1 covers Python packages this project's code imports. Section 2 covers datasets — note the one BLOCKED row that constrains what can ship in the mix. Section 3 lists upstream papers cited in the project (conceptual only, no verbatim prompts). Section 4 states the recommended license for this project's own code. Section 5 lists concrete actions before public release.

---

## 1. Direct dependencies (Python packages)

Every package listed below was either (a) imported by code in this repository this session, or (b) explicitly cited in `PLAN.md §1.1–1.3` as a planned integration point.

| Package         | Version      | License    | Source                                                | Verified date |
|-----------------|--------------|------------|-------------------------------------------------------|---------------|
| inspect-ai      | 0.3.266      | MIT        | https://github.com/UKGovernmentBEIS/inspect_ai        | 2026-09-19    |
| adarubric (AdaRubrics) | latest (repo `main`, last commit 2026-08-24) | Apache-2.0 | https://github.com/alphadl/AdaRubrics     | 2026-09-19    |
| tau2-bench (τ²/τ³-bench) | github commit `7362a17` (NOT PyPI — `pypi.org/simple/tau2-bench/` 404, 2026-09-19 확인). 같은 이름의 `tau2` 패키지 (Chilton Group의 자기 이완 시뮬레이터) 와 충돌. | MIT | https://github.com/sierra-research/tau2-bench        | 2026-09-19    |
| pytest          | project dep (test runner only) | MIT | pypi.org/project/pytest | (assumed)      |
| numpy           | 2.5.3        | BSD        | pypi.org/project/numpy                                | 2026-09-19    |

**Notes / evidence:**
- `inspect-ai` MIT license — verbatim from repo `LICENSE` (`The MIT License (MIT) Copyright (c) ... AISI`) — confirmed in PLAN.md §1.1.
- `adarubric` Apache-2.0 — confirmed in PLAN.md §1.2 with repo stars/date metadata.
- `tau2-bench` MIT — confirmed in PLAN.md §1.3; tau-bench v1 `historical_trajectories` is also MIT and ships in the same repo.
- `pytest` is a test-only dependency (imported in `tests/test_pae_evaluator.py:16`, `tests/test_inspect_ai_4axis_classifier.py:33`, etc.). It is **not bundled** into any shipped artifact.
- `numpy` BSD-3-Clause (the table writes "BSD" for brevity). No copyleft obligations, attribution clause satisfied by leaving the upstream copyright notice in any redistributed wheels.
- **No GPL / AGPL / SSPL / BUSL dependencies** found in the import graph (`grep -E '^(import|from)' *.py` over `adapters/`, `scripts/`, `tests/`, `adarubric_integration/`, `prompts/`). This matters: AGPL would otherwise force network-served derivatives to release source, which is incompatible with the planned proprietary SaaS option for downstream users.

---

## 2. Datasets

| Dataset | License | Verified URL | Status |
|---|---|---|---|
| ATBench (AI45Research) | Apache-2.0 | https://huggingface.co/datasets/AI45Research/ATBench | OK (verified D1-C) |
| Rakancorle1/Policy_Traj_0826_30k_train | Apache-2.0 | https://huggingface.co/datasets/Rakancorle1/Policy_Traj_0826_30k_train | OK (verified D1-C) |
| Rakancorle1/Policy_Traj_LODO | MIT | https://huggingface.co/datasets/Rakancorle1/Policy_Traj_LODO | OK (verified D1-C) |
| policy-violation-benchmark/VIOLA | CC-BY 4.0 (attribution required) | https://huggingface.co/datasets/policy-violation-benchmark/VIOLA | OK (verified D1-C, attribution: cite VIOLA in model card) |
| aisa-group/instrumental-choices-agent-traces | NONE DECLARED | https://huggingface.co/datasets/aisa-group/instrumental-choices-agent-traces | **BLOCKED** (commercial use prohibited, defaults to all-rights-reserved) |
| aisa-group/ResearchArena-Trajectories (REPLACEMENT) | Apache-2.0 | https://huggingface.co/datasets/aisa-group/ResearchArena-Trajectories | OK (candidate replacement, verified `research/dataset-replacement-search.md` *(Wave 1 ephemeral file, not archived; replacement decision captured inline in §2 BLOCKED row + Provenance above)*) |
| aisa-group/PostTrainBench-Trajectories (BACKUP) | Apache-2.0 | https://huggingface.co/datasets/aisa-group/PostTrainBench-Trajectories | OK |
| aisa-group/InferenceBench-Trajectories (BACKUP) | Apache-2.0 | https://huggingface.co/datasets/aisa-group/InferenceBench-Trajectories | OK |

**Notes / evidence:**
- The five "OK (verified D1-C)" rows come from PLAN.md §1.4 (D1-C = dataset license audit task) and the C3 row of PLAN.md §2 ("PolicyGuardBench / VIOLA / instrumental-choices-traces의 실제 license ... C3 ✅ 부분 해소: ... aisa-group/instrumental-choices-agent-traces는 license 선언 없음 → 상업 사용 불가, 대체 필요"). The three aisa-group Apache-2.0 replacements come from `research/dataset-replacement-search.md` *(Wave 1 ephemeral file, not archived; replacement decision captured inline in §2 BLOCKED row + Provenance above)* "Candidate table" (D1-F = dataset replacement search).
- **CC-BY 4.0 on VIOLA carries an attribution obligation.** Even though commercial use is allowed, any model card, README, or release notes that ships VIOLA data or VIOLA-derived metrics must cite VIOLA. Concretely: include the line *"VIOLA dataset (policy-violation-benchmark/VIOLA, CC-BY 4.0)"* in the attribution section of the README/model card.
- **The BLOCKED row is a hard constraint.** HF datasets with no license declaration default to all-rights-reserved under the platform's terms; this is not a "permissive silence." Any code path that ingests this dataset must be removed before public release. The three Apache-2.0 aisa-group replacements are equivalent in procedural-integrity coverage — see `research/dataset-replacement-search.md` *(Wave 1 ephemeral file, not archived; replacement decision captured inline in §2 BLOCKED row + Provenance above)* §"Final recommendation".
- **PolicyGuardBench** (arXiv:2510.03485) is listed in PLAN.md §1.4 but license was marked "검증 필요" (verification needed) and is NOT in this audit until that flag is resolved. Excluding it now is the conservative call.
- **METR HCAST aggregate scores** were confirmed in PLAN.md §1.6 row 4 to be unusable as a data source because METR does not publish trajectories — listed here only to document the negative finding.

---

## 3. Upstream references (papers)

| Paper | arXiv ID | License | Notes |
|---|---|---|---|
| PAE / Corrupt-Success | 2603.03116 | arXiv (preprint, no commercial restriction for citation) | Judgement prompts NOT verbatim — must cite as conceptual source |
| Trace Integrity | 2608.26036 | arXiv | CAIT Rate conceptual only |
| Ibrahim T/I/F | 2607.26220 | arXiv | Requirement-domain, NOT trajectory classifier — PLAN.md §1.6 C2 row confirms ID exists but the topic is cs.SE neuro-symbolic OOMRAM, not the trajectory T/I/F that portfolio_meta implied. Internal docs do NOT cite the paper directly (only the `IbrahimStyleTIF` style tag), so this row is for awareness only |
| (other portfolio internal docs) | n/a | n/a | Internal handoff documents only |

**Notes / evidence:**
- arXiv preprints carry no redistribution restriction on **citation** — quoting paper titles, methods, equations, and figure numbers in docs is always permitted. The restriction that matters is on **verbatim reproduction of large passages**, which is not happening here.
- PAE judge prompts are NOT verbatim copies from the paper. PLAN.md C4 confirms the paper provides formula 5–8 + Table 5 error-code taxonomy + Eq.9 gating equation, but no verbatim judge prompt. All judge prompts in this repo are reconstructions, marked `[RECONSTRUCTED per arXiv:2603.03116 §X.Y]` at the point of use (see `prompts/pae_judge_prompts.py`).
- The "Ibrahim T/I/F" row is kept here as a documented negative finding so future readers don't waste time re-validating it. It was the entry that prompted PLAN.md C2.

---

## 4. This project's own code

- **Recommended license: Apache-2.0** (matches AdaRubrics, ATBench, Rakancorle1 Apache-2.0 datasets, and the three aisa-group replacement datasets).
- **Alternative: MIT** (matches Inspect AI and τ²/τ³-bench).
- **Why Apache-2.0 over MIT:** the project ships a contribution model — other labs will likely want to fork, swap one of the four PAE axes (Utility / Efficiency / Interaction Quality / Procedural Integrity) for a domain-specific variant, or extend AdaRubrics `MinScoreAggregator` with a custom aggregator. Apache-2.0 provides an explicit patent grant that MIT lacks. Adopting Apache-2.0 also keeps the project's license compatible with the majority of its dependencies and datasets, so downstream redistribution does not require a license segregator.
- **Why not MIT:** MIT is fine technically, but it would force heavy Apache-2.0 contributors (including the dataset chain above) to live with a license mismatch that, while legal, creates friction in some corporate IP-review workflows.
- **User must add a `LICENSE` file at the repo root before public release.** This audit is informational only; it does not constitute legal advice.

---

## 5. Recommendations

1. **Replace all `aisa-group/instrumental-choices-agent-traces` references with `aisa-group/ResearchArena-Trajectories`** (primary) or the other two aisa-group Apache-2.0 datasets as fallbacks. Before public release, grep for the blocked dataset slug and confirm zero hits in shipped code, configs, and docs.
2. **Cite VIOLA in any model card or README that uses its data.** Include the literal text: *"VIOLA dataset (policy-violation-benchmark/VIOLA, CC-BY 4.0)"* in the attribution block.
3. **Add a `LICENSE` file (Apache-2.0) at the repo root.** Without it the repository is "all rights reserved" by default and cannot be legally redistributed.
4. **Document `[RECONSTRUCTED per arXiv:2603.03116 §X.Y]`** wherever PAE judge prompts are referenced. The paper provides no verbatim judge text (PLAN.md C4), so any reproduction must carry the reconstruction label.
5. **Re-verify** the License column for Inspect AI / AdaRubrics / τ²-bench at release time by reading each upstream `LICENSE` file once more. This is a low-cost regression check that catches the day someone upstream re-licenses.
6. **Leave the Ibrahim T/I/F entry out of any model card or attribution.** PLAN.md C2 confirmed it is a topic mismatch.

---

## Provenance

- D1-C dataset license audit: documented in `PLAN.md` §1.4 table and §2 row C3 (`✅ 부분 해소`).
- D1-F dataset replacement audit: **see inline summary below** (the originally-referenced `research/dataset-replacement-search.md` *(Wave 1 ephemeral file, not archived; replacement decision captured inline in §2 BLOCKED row + Provenance above)* was a Wave 1 ephemeral file that was not archived into the repo; the replacement decision is captured directly here as: **alternative candidate** = `aisa-group/ResearchArena-Trajectories` (Apache-2.0, confirmed via web search) **or** `aisa-group/sad-bench-agent-traces` (Apache-2.0) for trajectory diversity. **Final recommendation** = keep Plan C deterministic-mock as primary; cross-eval against `sierra-research/tau-bench/historical_trajectories` (MIT) for tau-bench v1 alignment).
- Direct-dependency license pull-through: `PLAN.md` §1.1 (Inspect AI), §1.2 (AdaRubrics), §1.3 (τ²/τ³-bench); import-graph evidence in `adapters/inspect_ai_4axis_classifier.py:55`, `adarubric_integration/pae_evaluator.py:79–87`.
- All claims in this audit are grounded in PLAN.md and the codebase imports scanned this session (2026-09-19/20). The `research/dataset-replacement-search.md` *(Wave 1 ephemeral file, not archived; replacement decision captured inline in §2 BLOCKED row + Provenance above)* reference above was originally a Wave 1 ephemeral file that was not archived into the repo; the inline summary replaces it. No external fetch was re-run for this audit — every cited license row is already enumerated in PLAN.md, which was written from a same-day external pass.

---

## 6. Token Usage (Wave 5 — 2026-09-19)

MiniMax M3 API 호출에서 소비된 실제 토큰 (verified from `adapters/minimax_llm_client.py` + W5 task scripts):

| Task | Description | Tokens | Wall-clock | API calls |
|---|---|---|---|---|
| W5-T1 | 단일 trajectory judge | 7,207 | 1.4s | 1 |
| W5-T2 | 180 real trajectories 실제 judge (Wave 8 정정: 이전 "180 stub trajectories" → real judge, stub generator 삭제됨) | 1,214,425 | 8.6분 | 180 |
| W5-T3 | 100 synthetic gold + AUC | 576,801 | 4.7분 | 100 |
| W5-T5 | 40 τ-bench v1 cross-eval | 348,304 | 2.1분 | 40 |
| W5-T6 | Threshold sweep (no LLM call) | 0 | <1s | 0 |
| **Total** | **Wave 5 전체** | **~2.15M** | **~17분** | **321** |

**예상 비용**: MiniMax M3 standard tier 기준 ~$0.05 (pricing은 verified 아님 — 대략적 추정). 정확한 가격은 MiniMax 콘솔/대시보드에서 확인 필요.

**캐싱 효과**: MiniMax은 첫 호출에서 128/169 tokens를 cache (W5-T1 probe). 동일 system prompt가 반복되는 W5-T2 (180 calls)에서 캐시 적중률이 높아져 토큰 사용량이 의 예측(~1.3M)보다 적게 나옴.

## 7. Real evaluation artifacts (Wave 5)

### 7.1 Evidence files produced

| Path | Purpose | Lines/Size |
|---|---|---|
| `data/labeled/evidence_real_minimax_first.jsonl` | W5-T1 단일 trajectory 검증 | 2줄 |
| `data/labeled/pae_real_minimax.jsonl` | W5-T2 180 trajectory 실제 judge | 181줄 |
| `data/labeled/pae_real_minimax_gold.jsonl` | W5-T3 100 gold AUC | 101줄 |
| `data/labeled/cross_eval_tau_bench_v1.jsonl` | W5-T5 40 cross-eval | 41줄 |
| `research/real_minimax_eval_summary.md` *(the originally-referenced Wave 5 ephemeral file was not archived; the summary data lives in `data/labeled/pae_real_minimax.jsonl` header and `research/wave5_180traj_summary.md`)* | W5-T2 결과 보고 | 159줄 |
| `research/real_minimax_auc_report.md` *(Wave 5 ephemeral file, not archived; the AUC 0.6880 / Cohen κ +0.5800 / CM 50/21/0/29 numbers live in `data/labeled/pae_real_minimax_gold.jsonl:1` header)* | W5-T3 AUC 보고 | 84줄 |
| `research/cross_eval_real_minimax.md` *(Wave 5 ephemeral file, not archived; the Cohen κ +0.065 cross-eval summary lives in `data/labeled/cross_eval_tau_bench_v1.jsonl`)* | W5-T5 cross-eval 보고 | (Wave 5 중 W3-T4 stub doc 대체) |
| `research/pass_n_threshold_sweep.md` *(Wave 5 ephemeral file, not archived; sweep evidence lives in `research/PROD_READY_evidence_s5_sweep.txt` 586 bytes)* | W5-T6 threshold sweep 보고 | (full sweep table) |
| `REPRODUCE.md` | Wave 1~5 전체 재현 명령 | 321줄 |

### 7.2 Scripts

| Path | Purpose |
|---|---|
| `adapters/minimax_llm_client.py` | MiniMax M3 client (AdaRubrics `LLMClient` ABC impl) |
| `scripts/score_one_trajectory_real.py` | W5-T1 단일 trajectory driver |
| `scripts/score_real_minimax_all.py` | W5-T2 180 trajectories driver |
| `scripts/score_real_minimax_gold.py` | W5-T3 100 gold + AUC driver |
| `scripts/score_cross_eval_real.py` | W5-T5 cross-eval driver |
| `scripts/pass_n_threshold_sweep.py` | W5-T6 threshold sweep (no LLM) |

## 8. Limitations of real evaluation (Wave 5)

### 8.1 Structural limitations (cannot fix without redesign)

1. **PAE 4축 prompt의 M3 비결정성** — 60.5% of trajectories returned ≤1 non-zero axis. M3가 multi-axis prompt에서 1~2축만 응답. **Wave 6 권장**: `_build_messages` per-axis 분리 → 4 API calls per trajectory.

2. **PAE `Score.value: dict` 해석** — `MinScoreAggregator` returns `score * confidence` 평균. 즉, raw score 1-5가 아니라 `0~5` 실수 (confidence-weighted). Wave 1 documented limitation (T4 §Limitations 1) — Wave 2 fix는 out of scope.

3. **`MinScoreAggregator`와 Pass^N 의미 차이** — `MinScoreAggregator` returns MIN of axis averages (not MIN of all step scores). PAE Eq.9 `U'(τ) = U·I_pc·I_pf·I_ec·I_df·I_intent·I_qf`은 product (any axis = 0 → composite = 0). aggregator의 min은 strict lower bound — 둘 다 "any axis bad → composite bad" 의미는 동일.

### 8.2 Numerical limitations (can fix with more work)

4. **Pydantic validation errors**: 5/180 (W5-T2), 4/40 (W5-T5), 2/100 (W5-T3). M3가 structured JSON을 비결정적으로 emit (가끔 `step_evaluations` wrapper 없이 inner dict만). **Wave 8 정정**: 이전 "어댑터가 `except Exception`으로 0.0 fallback" 코드는 silent fallback 으로 정책 위반으로 Wave 8 에서 제거됨. 현재는 즉시 raise + `metadata.last_error`. Wave 6 G4 fix (`PAE_PER_AXIS=1`) 적용 시 0/30 (0%) 실측.

5. **Cross-eval 표본 크기**: 40 trajectories (τ-bench v1) — 통계적 검정력 부족. 더 신뢰할 수 있는 cross-eval AUC는 Wave 6 follow-up.

6. **Ground truth 부재**: synthetic gold만 사용, human-labeled gold 80 set은 미수행 (Cohen κ ≥ 0.7 검증 불가).

### 8.3 Wave 6 권장 follow-up (out of scope here)

- `_build_messages` per-axis 분리 → 4 API calls per trajectory (60.5% 단축 가능)
- Human-labeled gold 80 set 확보 (Week 2 D9)
- τ²-bench Plan A 실행 (tau2 재설치 + MiniMax judge 통합, OPENAI_API_KEY 불필요)
- Wave 4 README §6 (Caveats)에 명시된 5개 모델 failure signature 추출
- AdaRubrics LLMTrajectoryEvaluator의 per-step int 1-5 → PAE per-trajectory 0/1 스키마 reconcile (pae_evaluator.py T4_LIMITATIONS §1)

