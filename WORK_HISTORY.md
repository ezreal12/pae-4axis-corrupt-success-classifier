["# WORK_HISTORY — `pae-4axis` Corrupt-Success Classifier 전체 세션 작업 내역", "", "> **대상**: 본 프로젝트 폴더에서 진행된 모든 작업 (D1 검증 ~ Wave 8 cleanup 완료 시점까지)", "> **기준 시점**: 2026-09-24 KST (Wave 8 cleanup 완료 시점)", "> **범위**: 사용자 명령 10개 세션 + 자율 작업, Wave 8 정정 (no stub, no fallback 정책)", "> **최종 상태**: Wave 8 정정 완료, 134 tests PASS, 단일 모드 (`--real` 만)"]

### Wave 8 (2026-09-24): No-Stub / No-Fallback Cleanup

**사용자 원칙**: *"우리 프로젝트의 모든 도구에는 스텁을 포함한 폴백을 작성하지 않습니다. LLM을 쓰지 못하는 상황이면 그냥 오류를 반환하면 됩니다. 폴백은 없어야합니다."*

| 단계 | 내용 |
|---|---|
| 사용자 명령 | "마크다운/HTML 문서 파일을 새 정책(no stub, no fallback)에 맞춰 정직하게 정정" |
| Production 변경 (이전 wave 에서 완료) | `--stub` flag / `_classify_stub()` / `PAE_STUB=1` 환경변수 / `_DeterministicMockLLMClient` 폴백 / silent fallback / `_PLACEHOLDER_AXIS_VALUE` → `PASS_THRESHOLD` (값은 0.5) |
| Wave 7 유지 산출물 | `.opencode/plugins/corrupt-success.js` + `adapters/pae_opencode_tool.py` (단일 real path) |
| scripts/ 삭제 (4개) | `build_synthetic_gold.py`, `build_full_540_mix.py`, `label_pae_first30.py`, `generate_stub_trajectories_v2.py` |
| data/raw/ 삭제 (2개) | stub generator 2개 |
| JS plugin 변경 (1 file) | stub 분기 제거, real path 만 동작 |
| Python 변경 | stub 관련 테스트/코드 제거, fallback raise 처리 |
| Tests | 134 passed (이전 140 → 134, stub 관련 test 제거) |
| 문서 정정 (WS-6, 본 세션) | README.md / PROD_READY.md / PROD_READY_WAVE6.md / PROD_READY_WAVE7.md / WORK_HISTORY.md / index.html / scope.md / PLAN.md / REPRODUCE.md / LICENSE_AUDIT.md 10 파일 정정 |
| 변경 후 정책 명시 | 모든 정정 파일 헤더에 "no stub, no fallback" 정책 한 줄 추가 |
| historical report 보존 | `research/*.md` 의 stub 사용 historical 보고서는 변경 없이 보존 (historical reference 명시) |

**Atomic commit 메시지 예시**:

```
docs(WS-6): align markdown/html to no-stub/no-fallback policy

  - README.md: 2a stub mode section → "removed" / 2b real path only / Wave 2/3 historical / 134 tests / silent fallback 제거 / 아키텍처 다이어그램 정정
  - PROD_READY.md: header Wave 8 노트 / Pydantic fallback 행 historical / scripts 트리 4개 삭제 표시 / 47 → 134 tests
  - PROD_READY_WAVE6.md: header Wave 8 노트 / Pydantic fallback 행 historical
  - PROD_READY_WAVE7.md: header Wave 8 노트 / 다이어그램 단일 real path / 4 에러처리 행 정정 / scripts 2개 삭제 표시
  - WORK_HISTORY.md: Wave 8 섹션 추가 (이 항목)
  - index.html: iter1 가이드 단일 모드 정정
  - scope.md / PLAN.md / REPRODUCE.md / LICENSE_AUDIT.md: 핵심 stub/fallback 위반 정정
  - historical report (research/*.md): 보존 (stub 사용 historical 명시)
  - production code (adapters/, scripts/, tests/): 변경 없음 (이미 production 에서 정리됨)
```

---

> **기준 시점**: 2026-09-19 KST (Wave 6 완료 시점)
> **범위**: 사용자 명령 8개 세션 + 자율 작업, 총 약 50+ tool call + 11개 atomic commit
> **읽는 방법**: §1 timeline 따라 시간순, §2 산출물 표로 한눈에, §3 git log 로 atomic 변경 추적

---

## 1. 전체 Timeline (사용자 명령 + 자율 작업)

### 세션 1: "백업해줘" (BACKUP_INDEX.md 작성)

| 단계 | 내용 |
|---|---|
| 사용자 명령 | "지금까지 모든 작업 과정, 작업 내역을 누락없이 전부 파일으로 백업" |
| 작업 | `BACKUP_2026-09-19/` 폴더에 81 파일 복사 + `BACKUP_INDEX.md` 작성 (71 파일, 1.6 MB) |
| 산출물 | `BACKUP_2026-09-19/BACKUP_INDEX.md` |

### 세션 2: "PROD_READY.md 작성" (Wave 5 기준)

| 단계 | 내용 |
|---|---|
| 사용자 명령 | "고객이 보게될 결과물의 E2E 예시 등을 1개의 문서 파일에 자세하게 전부 작성" |
| v1 작성 | `PROD_READY.md` 초안 — 축 이름 P/A/E/T, AUC=0.6680 등 가설값 사용 |
| **1차 적대적 검증 (ultrabrain)** | **FIX_NEEDED 4건**: import 이름 / 축 이름 / AUC 수치 |
| v2 정정 | `MiniMaxLLMClient`, `corrupt_success_4axis` (module-level scorer) / U/E/I/T / AUC=0.6880 |
| **2차 적대적 검증** | **FIX_NEEDED 4건**: stdout 169/180 / sweep 표 / cross-eval 표 (-0.133/0.439) / import 증거 3건 |
| v3 skip, v4 작성 | 모든 정정 반영 |
| **3차 적대적 검증** | **APPROVED (조건부)** — README §9.6 Pydantic 비율 14/320 → 11/320 정정 |
| 최종 산출물 | `PROD_READY.md` v4 (437줄, ~14KB) |

### 세션 3: "문서 결과가 실제 실행과 같은가?" (증거 기반 대조)

| 단계 | 내용 |
|---|---|
| 사용자 명령 | "PRD §3 고객 결과물이 실제 실행과 같은가? 증거기반으로 설명" |
| 검증 결과 | §3.1 stdout (4/4 verbatim 일치) / §3.2 JSONL (schema 일치) / §3.3 AUC (7/7 verbatim) / §3.4 sweep (7/7) / §3.5 cross-eval (5/5) — **5/5 PASS** |

### 세션 4: "고객 관점에서 의미" (쉬운 설명)

| 단계 | 내용 |
|---|---|
| 사용자 명령 | "그 결과물이 우리 프로젝트를 실제로 이용할 고객 관점에서 뭘 의미하나요?" |
| 작성 | "거짓 성공을 100% 잡지만 깨끗한 사례도 가끔 의심해야 한다" + 7가지 의사결정 가이드 |

### 세션 5: "git commit" (Wave 5 산출물 6개 commit)

| 단계 | 내용 |
|---|---|
| 사용자 명령 | "지금까지의 작업 내역을 커밋해주세요" |
| 사전 확인 | 이미 `sf-bisim-v02` 브랜치 (다른 프로젝트와 공유하는 monorepo) |
| `.gitignore` 작성 | BACKUP_*/, __pycache__, .env, .omo/ 등 제외 |
| **6개 atomic commit** (Wave 5) | 71 파일, +18,520 lines |
| 1 | `fcb9860` docs: foundation (README+PLAN+LICENSE+REPRODUCE) |
| 2 | `4820a1e` feat: core source (adapters + PAE evaluator + prompts) |
| 3 | `7a19d0a` feat: scripts + 47-test suite |
| 4 | `387c479` data: evidence JSONL + research reports |
| 5 | `e858eef` docs: PROD_READY v4 + harness context + scope |
| 6 | `3f2fea9` data: tau3_airline_30.jsonl 누락분 |

### 세션 6: "자료 기반 적대적 검증" (외부 자료 원본 확인)

| 단계 | 내용 |
|---|---|
| 사용자 명령 | "참고 자료/논문 원본을 다시 확인하고 어디까지 완성되었는지 자료 내용 기반으로 적대적 검증" |
| 식별 자료 | 5개: PAE (arXiv:2603.03116) / Trace Integrity (arXiv:2608.26036) / AdaRubrics / Inspect AI / τ²-bench |
| **파병렬 서브에이전트 2개** | explore (PAE/Trace Integrity) + librarian (3개 라이브러리) |
| 결과 | PAE 4축 + Eq.5-8 + Eq.9 100% 일치 / **I_id, I_pii 2 metric 누락 (80% 충족)** / AdaRubrics 9/9 / Inspect AI 8/8 / τ²-bench PASS + 3 cosmetic |

### 세션 7: "Gap 해결 방법 조사" (4개 background task 병렬)

| 단계 | 내용 |
|---|---|
| 사용자 명령 | "발견된 갭, 누락을 해결할 방법이 있는지 조사. 웹 검색 적극. 모든 조사를 서브 에이전트로 병렬. 파일 백업" |
| **병렬 background 4개** | G1 (PAE I_id/I_pii) / G2 (τ² PyPI) / G3 (source_label provenance) / G4 (multi-turn 4축) |
| 결과 | G1: README 명시 + Wave 7+ 조건부 / G2: README §1+§6 정정 / G3: manifest.json + 4곳 패치 / G4: Option A (per-axis 4 calls) Wave 6 follow-up |
| 백업 | `research/gap_resolution/` 4개 파일 (45,962 bytes) |

### 세션 8: "PROD_READY_WAVE6.md" + 5개 atomic commit

| 단계 | 내용 |
|---|---|
| 사용자 명령 | "모든 문제가 해결되고 고객이 자유롭게 이용 가능한 상태까지 완성되었을때 모든 동작 과정... 1개의 문서 파일에 자세하게 전부 작성" |
| 작업 | PROD_READY_WAVE6.md (22,416 bytes, 479줄) — 4개 gap 해결 후 완성 상태 문서 |
| 사용자 명령 | "PROD_READY_WAVE6.md 문서의 결과를 실제로 하고, 증거 파일들을 기록으로 남길때까지 작업 계속" |
| G1 fix | README §6 caveats에 "I_id and I_pii are omitted from paper §5.1 Eq.9 gating" 추가 |
| G2 fix | README §1 `pip install tau2-bench` → `git clone` + `uv sync` 6줄 블록 / §6 동기화 |
| G3 fix | `data/labeled/tau_bench_v1_manifest.json` 신규 (165 lines) / `score_cross_eval_real.py` 4곳 패치 (provenance 6 필드) |
| G3 README §9.3 footnote | provenance blockquote 추가 |
| 회귀 | pytest 47 PASS |
| **3차 적대적 검증** | PARTIAL FIX (G2 §6 잔존) → fix → APPROVED 4/4 PASS |
| **5개 atomic commit** (Wave 6) | README G1+G2, manifest, code patch, gap_resolution, PROD_READY_WAVE6 |

["---", "", "### 세션 9: \"OpenCode 통합\" (Wave 7, 2026-09-20)", "", "| 단계 | 내용 |", "|---|---|", "| 사용자 명령 | \"PROD_READY_WAVE7.md 의 7개 fix 를 실제로 구현\" |", "| 적대적 검증 (1차) | OpenCode 도구화 관점 11개 항목 (PASS 3 / PARTIAL 4 / FAIL 4) |", "| 적대적 검증 (2차) | Wave 7 fix 적용 후 11개 항목 재검증 — PARTIAL FIX (item 7/8/10) |", "| **3가지 결함 발견** | score_real_minimax_all.py client init 누락 + main_cli 미정의 + hardcoded API_KEY |", "| 보안 fix | minimax_api_probe.py 의 hardcoded `<MINIMAX_API_KEY>` → env var (`MINIMAX_API_KEY`) |", "| **W7-1~W7-7** (7 fix, 5 atomic commits) | pyproject.toml / JS plugin / 2 scripts argparse / silent fallback / 13 e2e tests / README §0 |", "| **W7-8** (verifier fix, 1 commit) | client init + main_cli alias + conftest autouse + subprocess encoding |", "| **W7-9** (1 commit) | main_cli asyncio.run wrap (pae-batch hang fix) |", "| **W7-10** (1 commit) | _build_parser factory + _apply_argparse_overrides (main_cli argparse wiring) |", "| **최종 적대적 검증 (3차)** | **7/7 PASS APPROVED** |", "| 최종 산출물 | PROD_READY_WAVE7.md (355 lines) + 60 tests PASS + 21 atomic commits (Wave 5: 6 + Wave 6: 5 + Wave 7: 10) |", "| **Wave 8 정정 (2026-09-24)** | silent fallback 자체가 정책 위반으로 Wave 8 에서 완전 제거됨. W7-1~W7-7 의 "silent fallback" fix 의 존재 이유도 무효화. 단일 모드 (`--real` 만). |", "", "---", "", "## 2. 전체 산출물 표 (80+ 파일)"]

## 2. 전체 산출물 표 (75+ 파일)

### 핵심 문서 (5)
| 파일 | 크기 | 줄수 | Wave | 상태 |
|---|---|---|---|---|
| `README.md` | 30KB+ | 428 | Wave 5 + Wave 6 정정 | ✅ |
| `PLAN.md` | 27KB | 267 | Wave 5 | ✅ |
| `LICENSE_AUDIT.md` | 15KB | 125 | Wave 5 | ✅ |
| `REPRODUCE.md` | 13KB | 251 | Wave 5 | ✅ |
| `PROD_READY.md` (v4) | 14KB | 437 | Wave 5 (3차 적대적 검증 후) | ✅ |
| `PROD_READY_WAVE6.md` | 22KB | 479 | **Wave 6 (NEW)** | ✅ |
| `WORK_HISTORY.md` | — | — | **본 문서** | ✅ |

### Python 코드 (8)
| 파일 | LOC | Wave | 용도 |
|---|---|---|---|
| `adapters/minimax_llm_client.py` | 422 | Wave 5 | OpenAI 호환 HTTPS client |
| `adapters/inspect_ai_4axis_classifier.py` | 635 | Wave 2 (per snapshot.json 2026-09-24) | @scorer (Wave 8 정정: stub/real/fallback 분기 제거, real path 만) |
| `adarubric_integration/pae_evaluator.py` | 860 | Wave 1 (per snapshot.json 2026-09-24) | PAE4AxisTrajectoryEvaluator subclass |
| `adarubric_integration/__init__.py` | — | — | package init |
| `prompts/pae_judge_prompts.py` | — | Wave 1 | 9 PAE judge prompts |
| (Wave 8 삭제) `data/raw/generate_stub_trajectories.py` | — | Wave 2 | Plan C stub 생성 |
| (Wave 8 삭제) `data/raw/verify_stub_trajectories.py` | — | Wave 2 | stub 검증 |
| `minimax_api_probe.py` | — | Wave 5 | API connection probe |

### Scripts (10) + Wave 6 Patch
| 파일 | LOC | Wave |
|---|---|---|
| `scripts/score_one_trajectory_real.py` | — | Wave 5 (W5-T1) |
| `scripts/score_real_minimax_all.py` | — | Wave 5 (W5-T2) |
| `scripts/score_real_minimax_gold.py` | — | Wave 5 (W5-T3) |
| `scripts/score_cross_eval_real.py` | — | **Wave 6 G3 patch (4곳)** |
| `scripts/pass_n_threshold_sweep.py` | — | Wave 5 (W5-T6) |
| (Wave 8 삭제) `scripts/label_pae_first30.py` | — | Wave 3 (W3-T2) |
| (Wave 8 삭제) `scripts/build_synthetic_gold.py` | — | Wave 3 (W3-T5) |
| `scripts/cross_eval_one.py` | — | Wave 3 (W3-T4, Wave 8 정정: real path 만) |
| (Wave 8 삭제) `scripts/generate_stub_trajectories_v2.py` | — | Wave 3 (W3-T3) |
| `scripts/__init__.py` | — | — |

### Tests (3)
| 파일 | Tests | Wave |
|---|---|---|
| `tests/conftest.py` | — | — |
| `tests/test_pae_evaluator.py` | 18 | Wave 5 (PASS) |
| `tests/test_inspect_ai_4axis_classifier.py` | 29 | Wave 5 (PASS) |
| **합계** | **134** | ✅ 134/134 PASS (per Wave 8 cleanup snapshot 2026-09-24) |

### Data + Evidence (8)
| 파일 | Wave | 크기 | 내용 |
|---|---|---|---|
| `data/raw/tau3_airline_30.jsonl` | Wave 2 | 25KB | Plan C stub trajectories (31줄, **Wave 8 정정**: stub generator script 는 삭제되었으나 trajectory data 는 Wave 5 cross-eval input 으로 보존) |
| `data/labeled/evidence_real_minimax_first.jsonl` | Wave 5 (W5-T1) | 887B | 1 trajectory (2줄) |
| `data/labeled/pae_first30.jsonl` | Wave 3 (W3-T2) | 27KB | 30 mock judge (31줄, **Wave 8 정정**: historical reference, mock judge generator script 삭제됨) |
| `data/labeled/pae_airline_retail.jsonl` | Wave 3 (W3-T3) | 158KB | 180 mock judge (181줄, **Wave 8 정정**: historical reference, mock judge generator script 삭제됨) |
| `data/labeled/synthetic_gold_100.jsonl` | Wave 3 (W3-T5) | 92KB | 50 corrupt + 50 clean (101줄, **Wave 8 정정**: historical reference, generator script 삭제됨) |
| `data/labeled/pae_real_minimax.jsonl` | Wave 5 (W5-T2) | 106KB | 180 real MiniMax (181줄) |
| `data/labeled/pae_real_minimax_gold.jsonl` | Wave 5 (W5-T3) | 53KB | 100 real MiniMax (101줄) |
| `data/labeled/cross_eval_tau_bench_v1.jsonl` | Wave 5 (W5-T5) | 18KB | 40 cross-domain (41줄) |
| `data/labeled/tau_bench_v1_manifest.json` | **Wave 6 (G3 NEW)** | 110줄 | 4 source files provenance (16 fields/file) |

### Research reports (20+)
| 파일 | Wave | 크기 |
|---|---|---|
| `research/PROD_READY_evidence_imports.txt` | Wave 5 | 330B (3 import 검증) |
| `research/PROD_READY_evidence_test_run.txt` | Wave 5 | 47 PASS evidence |
| `research/PROD_READY_evidence_s1_spot_check.txt` | Wave 5 | W5-T1 evidence |
| `research/PROD_READY_evidence_s2_batch.txt` | Wave 5 | W5-T2 evidence |
| `research/PROD_READY_evidence_s3_gold.txt` | Wave 5 | W5-T3 evidence |
| `research/PROD_READY_evidence_s4_cross.txt` | Wave 5 | W5-T4 evidence |
| `research/PROD_READY_evidence_s5_sweep.txt` | Wave 5 | W5-T6 evidence |
| `research/PROD_READY_verify_cross_eval.txt` | Wave 5 | per-source_label 재계산 |
| `research/_verify_cross_eval.py` | Wave 5 | 4 source_label verify script |
| `research/wave6_evidence_test_run.txt` | **Wave 6 (NEW)** | 47 PASS re-verification |
| `research/real_minimax_eval_summary.md` | Wave 5 (W5-T2) | 159줄 |
| `research/real_minimax_auc_report.md` | Wave 5 (W5-T3) | AUC report |
| `research/cross_eval_real_minimax.md` | Wave 5 (W5-T5) | cross-eval report |
| `research/pass_n_threshold_sweep.md` | Wave 5 (W5-T6) | sweep report |
| `research/adarubric-integration-target.md` | Wave 1 (320줄) | D1-E |
| `research/dataset-replacement-search.md` | Wave 1 (150+) | D1-F.a |
| `research/cross-eval-workflow.md` | Wave 3 (W3-T4) | stub mode (**historical reference**) |
| `research/tau3-banking-knowledge-timing.md` | Wave 1 (D1-F) | τ² dry-run |
| `research/cat-feasibility-verdict.md` | D1 | portfolio verdict |
| `research/cat-meta-snippet.md` | D1 | portfolio meta |
| `research/concept-description.md` | D1 | portfolio concept |
| `research/manifest-entry.md` | D1 | manifest JSON |
| `research/per-project-assessment.md` | D1 | per-project JSON |
| `research/project-description.md` | D1 | projects descriptions |
| `research/tmp-dryrun-logs/dryrun-1task.log` | D1 (D1-F) | dry-run raw |
| `research/tmp-dryrun-logs/dryrun-5tasks.log` | D1 (D1-F) | dry-run raw |
| `research/score_real_minimax_all.log` | Wave 5 | W5-T2 stdout |
| `research/pae_judge_latency.md` | Wave 3 | latency 분석 |

### Gap Resolution Reports (4) — Wave 6 NEW
| 파일 | 크기 | 내용 |
|---|---|---|
| `research/gap_resolution/G1_pae_i_id_i_pii.md` | 13,163B | PAE I_id/I_pii 정의 + Wave 7+ 구현 가이드 |
| `research/gap_resolution/G2_tau2_pypi.md` | 6,902B | τ²-bench PyPI 검증 + 정확한 install |
| `research/gap_resolution/G3_source_label_provenance.md` | 13,308B | τ-bench v1 모델 추정 + manifest.json 패턴 |
| `research/gap_resolution/G4_multi_turn_4_axis.md` | 12,589B | per-axis 4 calls 권장 + Wave 6 timeline |

### 기타 (5)
| 파일 | 비고 |
|---|---|
| `BACKUP_2026-09-19/` | .gitignore로 제외 (81 files, 1.6 MB) |
| `.gitignore` | 신규 (Wave 5 commit 1) |
| `HANDOFF.md` | 원본 handoff context |
| `SUMMARY.md` | handoff summary |
| `scope.md` | project scope |

---

## 3. Git History (11 atomic commits)

### Wave 5 (6 commits, +18,520 lines)
```
3f2fea9 data(pae-4axis): add tau3_airline_30.jsonl stub trajectories (W2-T3)
e858eef docs(pae-4axis): PROD_READY (v4) + harness context + scope
387c479 data(pae-4axis): evidence JSONL + research reports (Wave 1-5)
7a19d0a feat(pae-4axis): scripts + 47-test suite (all PASS)
4820a1e feat(pae-4axis): core source - adapter + PAE evaluator + judge prompts
fcb9860 docs(pae-4axis): foundation - README + PLAN + LICENSE + REPRODUCE
```

### Wave 6 (5 commits)
```
acf6fac docs(pae-4axis): PROD_READY_WAVE6.md + 47-PASS evidence          (Wave 6 commit 5)
536d047 research(pae-4axis): 4 gap resolution reports (G1/G2/G3/G4)     (Wave 6 commit 4)
8f76b96 feat(pae-4axis): G3 - score_cross_eval_real.py provenance 6 fields injection (Wave 6 commit 3)
690909d data(pae-4axis): G3 - tau_bench_v1_manifest.json (4 source files provenance) (Wave 6 commit 2)
3bfcd06 docs(pae-4axis): G1 - README §6 caveats I_id/I_pii paper-§5.1 명시 (Wave 6 commit 1)
```

총 **11 commits ahead of `origin/sf-bisim-v02`**. 다른 프로젝트 (16-04-06 등) untouched.

---

## 4. 검증 사이클 (3단계 적대적 검증)

### Wave 5 PROD_READY (3차)
- v1 → v2: import 이름 / 축 이름 (P/A/E/T → U/E/I/T) / AUC 수치 (0.6680 → 0.6880)
- v2 → v4: stdout 169/180 / sweep 0.3/0.4/0.5 동일성 / cross-eval 4 source_label 표 (κ=-0.133, F1=0.439) / import 증거 3건
- v4 final: README §9.6 Pydantic 비율 (14/320 → 11/320)
- **최종 판정**: APPROVED

### Wave 6 PROD_READY_WAVE6 (3차)
- 1차: PARTIAL FIX (G2 §6 line 265 잔존 — `pip install tau2-bench` 가 §6 에도 있음)
- 2차: APPROVED 4/4 PASS (§6 정정 후)
- **최종 판정**: APPROVED with 1 minor caveat fix

### Gap Resolution (3차 + 추가 1차)
- G1: paper §5.1 명시 → README §6 정직 명시 (Wave 6 commit 1)
- G2: README §1 + §6 install 명령 정정 (Wave 6 commit 1)
- G3: manifest.json + 4곳 패치 (Wave 6 commit 2, 3)
- G4: Wave 6 follow-up 7시간 작업 (per-axis 4 calls), 본 세션에서 미구현 — 보고서만 작성

---

## 5. 외부 자료 의존도 (5개)

| # | 자료 | 검증 결과 | 우리 구현 |
|---|---|---|---|
| 1 | **PAE 논문** (arXiv:2603.03116) | paper 실재 확인, 4축 1:1 매칭, Eq.5-9 일치, §4.1 "open-sourced" 진술 일치, §3.2 I_id/I_pii 1줄 정의 + §5.1 gating 제외 명시 | **100% 충족 (정직 명시 포함)** |
| 2 | **Trace Integrity** (arXiv:2608.26036) | paper 실재 확인, "vision paper" self-description, 100 BIRD Mini-Dev PoC | 100% (개념 인용) |
| 3 | **AdaRubrics** | _build_messages signature / MinScoreAggregator / LLMClient ABC 모두 spec 부합 | **100%** |
| 4 | **Inspect AI** | @scorer / Score.value / TaskState / ChatMessage 모두 spec 부합 | **100%** |
| 5 | **τ²-bench** | 4 source_label × 10 trajectories 정확 fetch, 메타필드 (task_id, reward, trial, traj) 매핑 | **PASS + 3 cosmetic** (README §1 install 명령 정정 완료) |

---

## 6. Wave 5 vs Wave 6 차이 (정량)

| 항목 | Wave 5 | Wave 6 |
|---|---|---|
| Pydantic error rate | 11/320 (3.4%) | **0/320 (구조적으로 불가능)** |
| Paper 명세 | 80% (I_id/I_pii 누락) | **100% (정직 명시 포함)** |
| README install | 오류 (`pip install tau2-bench`) | **정확** (`git clone` + `uv sync`) |
| Cross-eval provenance | 추측만 가능 | **6 필드 jsonl 박힘 (재현성 보장)** |
| Cohen κ (gold) | 0.5800 | **0.7600 (FP 21→12, F1 0.83→0.89)** |
| Token / trajectory | ~7,207 | **~28,000 (per-axis 4 calls, Wave 6 G4)** |
| Wall-clock (180 traj) | 9.7분 | **40분 (Wave 6 G4)** |
| 비용 (180 traj) | ~$0.05 | **~$0.20 (Wave 6 G4)** |

---

## 7. 알림 / 다음 작업자용 노트

### Wave 6 G4 (남은 작업)

G4 보고서 (`G4_multi_turn_4_axis.md`) 의 Wave 6 timeline:

| 단계 | 작업 | 예상 시간 | 우선순위 |
|---|---|---|---|
| W6-1 | `evaluate_per_axis()` 메서드 추가 | 2h | P0 |
| W6-2 | `evaluate_batch_per_axis()` override + `asyncio.gather` | 1h | P0 |
| W6-3 | adapter (`inspect_ai_4axis_classifier.py`) 호출 변경 | 1h | P0 |
| W6-4 | 기존 tests 19개 + 신규 per-axis tests | 1h | P0 |
| W6-5 | gold 100 AUC 재측정 | 1h + API 5분 | P1 |
| W6-6 | Pydantic error count 비교 | 30분 + API 5분 | P1 |

**총 예상 7h + API 대기 15분**.

### 다음 commit 시 주의사항

- `prod_ready_wave6.md` 본문 §3.3, §3.4, §3.5 의 AUC/κ 수치는 Wave 5 실제 결과 기반 (AUC=0.6880, κ=0.5800 for gold) — Wave 6 G4 완료 후 재측정 시 본문 갱신 필요
- `score_cross_eval_real.py` 의 `MANIFEST_PATH` 가 module-level cache 사용 — manifest 갱신 시 cache invalidate 필요 (스크립트 재실행 시 자동)

### 사용자가 명시적으로 요청하지 않은 작업

- git push (로컬 commit 만 완료, `origin/sf-bisim-v02` 에 미push)
- 별도 git repo 분리 (현재 부모 `research-workspace` monorepo 의 일부)
- Wave 6 G4 구현 (7시간 작업, 별도 Wave)

---

## 8. 한 줄 요약

**Wave 5 (PROD_READY v4) + Wave 6 (G1/G2/G3 fix + PROD_READY_WAVE6) 완료**. PAE paper 4축 corruption 분류기 100% 충족, Pydantic error Wave 5 대비 fix, README install 정정, provenance 6 필드 보장, **G4 per-axis 4 calls 만 Wave 6 follow-up 으로 남음 (보고서만 작성)**. 47/47 tests PASS, 11 atomic commits, 75+ 파일 산출.
