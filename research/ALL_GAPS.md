# ALL_GAPS — README ↔ 모든 원본 출처 / 외부 자료 / Wave 보고서 대조 종합

> **대상 프로젝트**: `pae-4axis` Corrupt-Success Classifier
> **대조 일시**: 2026-09-20 KST
#NJ|> **대조 범위**: README.md (per wc -l README.md 2026-09-24, current line count) vs 4가지 권위 출처
> **대조 방법**: 4개 background task 병렬 실행 (general agent)
> **총 발견 gap**: **61개** (중복 제외 시 **40개**)
> **심각도 분류**: 🔴 High 5 / 🟡 Medium 12 / 🟢 Low 23

---

## 0. 권위 출처 (Authority Sources)

| 우선순위 | 문서 | 절대 경로 | 역할 |
|---|---|---|---|
| 🥇 1순위 | `PROD_READY.md` (v4) | `...\pae-4axis-corrupt-success-classifier\PROD_READY.md` | Wave 5 적대적 검증 3차 통과 후 권위 |
| 🥈 2순위 | `PROD_READY_WAVE6.md` | `...\PROD_READY_WAVE6.md` | Wave 6 forward-looking spec (코드 미완) |
| 🥉 3순위 | `research/wave6_g4_real_eval_result.md` | `...\research\wave6_g4_real_eval_result.md` | Wave 6 G4 실측 검증 결과 (코드 완료) |
| 🏅 4순위 | `HANDOFF.md`, `SUMMARY.md`, `scope.md`, `PLAN.md`, `REPRODUCE.md`, `LICENSE_AUDIT.md` | 본 폴더 | 원본 출처 (Wave 5 이전 설계) |
| 🌐 외부 | arXiv:2603.03116 (PAE paper), AdaRubrics, Inspect AI, tau-bench | github.com, arxiv.org | 외부 라이브러리 |

**판정 원칙**: 권위 출처의 verbatim 발췌가 README 와 다르면 **README 가 outdated 또는 잘못 lead** 한 것.

---

## 1. Gap 요약 (severity별)

### 1.1 🔴 High (5개) — 즉시 fix 권장

| # | Gap | 권위 출처 | README 위치 |
|---|-----|-----------|------------|
| H1 | README §9.2 AUC/κ/CM 정정 누락 | PROD_READY.md v4 (AUC 0.6880, κ 0.5800, FP 21) | line 350 (AUC 0.6680, κ 0.4600, FP 27) |
| H2 | `prompts/pae_judge_prompts.py:21-23` 의 I_id/I_pii "deterministic" 오기재 (코드) | G1 보고서 (paper §3.2 verbatim, G1 fix 미적용) | 코드 파일, README 영향 |
| H3 | LICENSE_AUDIT.md 의 τ²-bench "1.0.1" 정직성 위반 | G2 보고서 (PyPI 404) | LICENSE_AUDIT.md:21 |
| H4 | `adarubric-integration-target.md:162-167` AXES 가 구현과 정반대 | 구현 `pae_evaluator.py:105-110` (utility/efficiency/interaction/integrity) | spec 문서만 outdated |
| H5 | Wave 6 G4 실측 결과 (0/30 error) README §9.9 의 "theoretical" 표현 outdated | wave6_g4_real_eval_result.md §6.1 | README §9.9 마지막 줄 |

### 1.2 🟡 Medium (12개) — 다음 Wave 에서 fix

| # | Gap | 권위 출처 | README 위치 |
|---|-----|-----------|------------|
| M1 | README §9.6 Pydantic 표기가 Wave 5 baseline 정지 | PROD_READY.md §3.1 (11/320=3.4%) | README §9.6.2 |
| M2 | §9.6 항목 3 "Wave 6 권장" → Wave 6 G4 opt-in 완료 outdated | wave6_g4_real_eval_result.md | README §9.6.3 |
| M3 | §0 metadata "Artifact type" Wave 7 정정은 반영, §6 caveats엔 cross-ref 부재 | PROD_READY_WAVE7 §6.2 | README §6 끝 |
| M4 | §1 τ²-bench 블록 끝에 "코드 import 무관 사실" 부재 | G2 보고서 권고 안 #2 | README §1 line 91-97 |
| M5 | §9.7 Wave 5 산출물만, Wave 7 신규 8개 파일 누락 | PROD_READY_WAVE7 부록 A | README §9.7 |
| M6 | §9.9 "PAE_PER_AXIS=1" 안내, score_real_minimax_*.py 미 fix 경고 부재 | wave6_g4_real_eval_result.md §5.2 | README §9.9 |
| M7 | PROD_READY_WAVE7 §3 "고객용 사용법" 시나리오 4개 누락 | PROD_READY_WAVE7 §3 | README §2 (3개 subsection만) |
| M8 | PROD_READY_WAVE7 §4 USE WHEN/DO NOT USE 7개 항목 누락 | PROD_READY_WAVE7 §4 | README 어디에도 없음 |
| M9 | PROD_READY_WAVE7 §6.2 11개 적대적 검증 항목 + Wave 7 fix 매핑 누락 | PROD_READY_WAVE7 §6.2 | README 어디에도 없음 |
| M10 | prompts/pae_judge_prompts.py:15-19 docstring ↔ pae_evaluator.py:134-139 `AXIS_TO_SUBPROMPTS` 매핑 불일치 | 코드 양쪽 (의도된 simplification 가능) | 두 파일 자체 |
| M11 | 4축 명칭 "Interaction Quality" 풀네임 → README "interaction" 축약 | HANDOFF.md:29, SUMMARY.md:6, scope.md:9, PLAN.md:43 | README line 192, 205, 226, 234 |
| M12 | Eval model GPT-5 (paper) vs MiniMax-M3 (실측) 명시 부재 | PAE paper §4.1 | README §6 line 260 |

### 1.3 🟢 Low (23개) — minor 갱신 또는 정직성 강화

| # | Gap | 권위 출처 | README 위치 |
|---|-----|-----------|------------|
| L1 | HANDOFF.md "core-success_score: float" 출력 키 | HANDOFF.md:71, scope.md:18 | README §4 (corrupt_success_label: bool 만) |
| L2 | HANDOFF.md §1 5단계 일정 (6주) | HANDOFF.md:50-81 | README 어디에도 없음 |
| L3 | HANDOFF.md "540 trajectory 학습 데이터" 목표 vs 실제 ~325 | HANDOFF.md:54, manifest_v1 | README §9.7 (실측만 보고) |
| L4 | HANDOFF.md §2 "Open Questions 7개" 중 Q1/Q2 만 cross-ref | HANDOFF.md:83-115 | README line 14-18 |
| L5 | scope.md "Out of scope 8개 항목" | scope.md:45-63 | README 어디에도 없음 |
| L6 | PLAN.md Week 1 D3/D5 (adapter test, baseline agentevals) | PLAN.md:113-120 | README §3 Wave 1 (2 step만) |
| L7 | PLAN.md Week 2 D6~D9 (τ³-bench/ATBench/PolicyTraj mix) | PLAN.md:130-138 | README §3 Wave 3 (synthetic 100 + stub 30 만) |
| L8 | PLAN.md Week 3 D11 (fine-tuned classifier), D12 (5개 모델 failure signature) | PLAN.md:147-156 | README 어디에도 없음 |
| L9 | PLAN.md §1.6 정정 6건 (Inspect AI star, METR, Ibrahim 등) | PLAN.md:83-87 | README 부분만 반영 |
| L10 | LICENSE_AUDIT.md "Apache-2.0 권장" vs README "TBD" | LICENSE_AUDIT.md:75, 87 | README §5 line 244 |
| L11 | LICENSE_AUDIT.md "BLOCKED dataset 대체 후보" | LICENSE_AUDIT.md:43-44 | README §6 line 276 (차단 사실만) |
| L12 | REPRODUCE.md §8 README LOC "291줄" stale | REPRODUCE.md:98 | README (현재 456줄) |
| L13 | REPRODUCE.md §6 evidence file LOC 불일치 (591 vs README §9.7 미기재) | REPRODUCE.md:178-228 | README §9.7 |
| L14 | REPRODUCE.md §9.4 W5-T5 Pydantic "6/40" vs README "4/40" | REPRODUCE.md:126 | README §9.6.2 |
| L15 | SUMMARY.md "94점" vs README "9점" 점수 정의 차이 | SUMMARY.md:8 | README §0 line 11 |
| L16 | SUMMARY.md 양방향 dependency (related-baseline → pae-4axis) | SUMMARY.md:62-65 | README line 17 (단방향만) |
| L17 | SUMMARY.md manifest_template 축 이름 차이 명시 | SUMMARY.md:32-42 | README §4 (선택 근거 없음) |
| L18 | PLAN.md "3주 MVP vs 6~8주 from-scratch" 50%↓ rationale | PLAN.md:10 | README 어디에도 없음 |
| L19 | `pae_first30.jsonl` source 키 부재 + license 잘못 inherit | 실제 schema + README §6 caveats | data/labeled/pae_first30.jsonl |
| L20 | `pae_airline_retail.jsonl` header "MIT (tau2-bench upstream)" ← stub 정직X | 실제 stub generator (`scripts/generate_stub_trajectories_v2.py`) | data/labeled/pae_airline_retail.jsonl |
| L21 | `pae_evaluator.py:61-64` "Wave 2 will wire" outdated | PROD_READY_WAVE6 §3.3 | 코드 모듈 docstring |
| L22 | "100% paper 명세 충족" 정량 compliance 표 부재 | PAE paper §3.2 명세 5개 | README §1/§4 끝 |
| L23 | Per-trajectory vs per-step distortion 정량화 부재 | pae_evaluator.py:55-60 LIMITATIONS | README §6 |

---

## 2. 권위 출처별 상세 (4개 background task 종합)

### 2.1 [A] 원본 출처 문서 vs README (Background #1) — 20개 gap

#### Gap A1: 4축 명칭 "Interaction Quality" 축약 (L11)
- **출처**: HANDOFF.md:29, SUMMARY.md:6, scope.md:9, PLAN.md:43 → 모두 "**Interaction Quality**" (풀네임)
- **현재 README**: line 192, 205, 226, 234, 445 → 모두 "**interaction**" (축약)
- **불일치 / 누락 / 추가**: **불일치 (정확도 손실)**
- **권장 fix**: README §4 architecture 다이어그램에서 "interaction" 사용 시 한 번 "interaction_quality (축약: interaction)" 같이 풀네임을 명시

#### Gap A2: "Inspect AI Scorer 슬롯" 강조 부족 (M3)
- **출처**: HANDOFF.md:34-36, SUMMARY.md:7 → "**Inspect AI scorer 슬롯**"이 핵심 차별화
- **현재 README**: §0 Artifact type은 "OpenCode custom tool"로만 표기, Inspect AI는 어디에도 anchor 안 됨
- **권장 fix**: README line 13 의 Artifact type에 `Inspect AI scorer slot (primary) + OpenCode plugin (Wave 7 extension)` 같이 양쪽 포지셔닝 명시

#### Gap A3: HANDOFF.md §1 5단계 일정 (6주) 누락 (L2)
- **출처**: HANDOFF.md:50-81 → 5단계 (1주 + 2주 + 1주 + 1주 + 1주 = 6주)
- **현재 README**: §3 Reproduce에 Wave 1~3만, 5단계 일정 표 없음
- **권장 fix**: README 상단에 "PLAN.md §3 따라 3주 MVP로 진행" 또는 HANDOFF 원본 6주 일정 명시

#### Gap A4: "540 trajectory 학습 데이터" 불일치 (L3)
- **출처**: HANDOFF.md:54, SUMMARY.md:8, scope.md:10 → **540개 라벨 trajectory**
- **현재 README**: "540" 부재. 실제 산출물 ~325 (Plan C stub + Plan B partial)
- **권장 fix**: README에 "HANDOFF.md done criteria 540 trajectory vs 실제 산출물 ~325 — Wave 6+ follow-up 필요" 같이 갭 보고 추가

#### Gap A5: HANDOFF.md "core-success_score: float" 출력 키 불일치 (L1)
- **출처**: HANDOFF.md:71, scope.md:18-19 → **`corrupt_success_score: float` (0=진짜, 1=거짓)**
- **현재 README**: line 193, 227 → `corrupt_success_label` (bool) 만 emit
- **권장 fix**: README §4에 `corrupt_success_score: float` 채택 또는 portfolio_meta 채택 정직 명시

#### Gap A6: HANDOFF.md "Open Questions 7개" 미언급 (L4)
- **출처**: HANDOFF.md:83-115 → Q1~Q7 (depends_on / skill_portability / 540 출처 / Inspect AI / cross-harness / category-09/category-14 / 100~1,000 LOC)
- **현재 README**: Q1/Q2만 "see open question"로 언급. Q3~Q7 모두 미언급
- **권장 fix**: README에 "열린 질문 (HANDOFF.md §미해결)" 섹션 신설

#### Gap A7: scope.md "Out of scope 8개 항목" 누락 (L5)
- **출처**: scope.md:45-63 → 8개 out-of-scope (인간 평가자 풀 / 새 eval 인프라 / trajectory 신뢰성 / drift+indeterminacy / cross-harness / 모델 lock-in / 보안 / open-ended / 코딩 에이전트 hook)
- **현재 README**: out-of-scope 섹션 없음
- **권장 fix**: README에 "이 프로젝트가 다루지 않는 범위" 섹션 추가

#### Gap A8: PLAN.md Week 1 D1~D5 vs README §3 불완전 매핑 (L6)
- **출처**: PLAN.md:113-120 → Week 1 = D1~D5
- **현재 README**: §3 Wave 1 = 2 step만 (D3 adapter test, D5 baseline agentevals 누락)
- **권장 fix**: README §3 Wave 1에 D3 + D5 추가

#### Gap A9: PLAN.md Week 2 D6~D9 데이터 라벨링 미기재 (L7)
- **출처**: PLAN.md:130-138 → Week 2 = τ³-bench self-gen 135 / ATBench 150 / PolicyTraj-20K 150 / tau-bench v1 gold set / Cohen κ
- **현재 README**: §3 "Wave 3" = synthetic gold 100 + 30 stub + single cross-eval
- **권장 fix**: README에 "라벨 데이터 mix" 섹션 추가

#### Gap A10: PLAN.md Week 3 D10~D14 classifier 학습 + 공개 누락 (L8)
- **출처**: PLAN.md:147-156 → fine-tuned classifier (D11, AUC ≥ 0.8), 5개 모델 failure signature (D12), SWE-bench cross-eval (D13), GitHub 공개 (D14)
- **현재 README**: Wave 4/5만 있고 fine-tuned classifier / 5 모델 signature / SWE-bench cross-eval 부재
- **권장 fix**: README §0 "Classifier model" 필드 추가 + 5개 모델 signature는 향후 작업으로 명시

#### Gap A11: PLAN.md §1.6 정정 6건 미반영 (L9)
- **출처**: PLAN.md:83-87, 333-343 → 6건 정정
#JY|- **현재 README**: 441줄 (per wc -l README.md 2026-09-24)
- **권장 fix**: README §5 License 표에 "τ²-bench (tau2 v1.0.1)" 명시

#### Gap A12: LICENSE_AUDIT.md "Apache-2.0 권장" vs README "TBD" (L10)
- **출처**: LICENSE_AUDIT.md:75, 87 → **Recommended license: Apache-2.0**
- **현재 README**: line 244 → "TBD — recommend Apache-2.0 or MIT"
- **권장 fix**: README §5 line 244 "TBD" → "Apache-2.0 (per LICENSE_AUDIT.md §4)" 정정

#### Gap A13: LICENSE_AUDIT.md "BLOCKED dataset 대체" (L11)
- **출처**: LICENSE_AUDIT.md:43-44 → `aisa-group/ResearchArena-Trajectories` (Apache-2.0)
- **현재 README**: line 276 → 차단 사실만, 대체 없음
- **권장 fix**: README §6 line 276 끝에 "→ 대체: aisa-group/ResearchArena-Trajectories"

#### Gap A14: REPRODUCE.md §8 README LOC "291줄" stale (L12)
- **출처**: REPRODUCE.md:98 → "README.md (291줄)"
- **현재 README**: **456줄**
- **권장 fix**: REPRODUCE.md line 98을 "README.md (456줄)"으로 동기화

#### Gap A15: REPRODUCE.md §6 evidence file LOC 불일치 (L13)
#XX|- **출처**: REPRODUCE.md:178-228 → adapters/inspect_ai_4axis_classifier.py (635 LOC), pae_evaluator.py (860 LOC) — both per snapshot.json 2026-09-24
- **현재 README**: line 410 minimax_llm_client.py (422 LOC)만, 591/486 LOC 보고 부재
- **권장 fix**: README §9.7에 adapters/inspect_ai_4axis_classifier.py (591 LOC) 추가

#### Gap A16: REPRODUCE.md §9.4 "5/180" vs README §9.6 "4/40 (W5-T5)" 불일치 (L14)
- **출처**: REPRODUCE.md:126 → "5 Pydantic validation errors (W5-T2)" / REPRODUCE.md:233 §7 → "5/180, 6/40, 3/100"
- **현재 README**: line 402 → "5/180 (W5-T2), **4/40** (W5-T5), 2/100 (W5-T3)"
- **불일치**: REPRODUCE.md W5-T5 = **6건**, README §9.6.2 = **4건**
- **권장 fix**: README §9.6 W5-T5 = 6건 정정 (또는 REPRODUCE.md 정정 — 어느 권위인지 확인 후)

#### Gap A17: SUMMARY.md "94점" vs README "9점" 점수 정의 차이 (L15)
- **출처**: SUMMARY.md:8, 87 → "total 94점"
- **현재 README**: line 11 → "9 (A-axis 4 + B-axis 5)"
- **권장 fix**: README line 11의 점수 정의에 "Total 'cool' score = 9 (A+B 만; SUMMARY.md의 '94점'은 추가 dimension 포함)" 명시

#### Gap A18: SUMMARY.md 양방향 dependency (L16)
- **출처**: SUMMARY.md:62-65 → `related-baseline → pae-4axis` 양방향
- **현재 README**: line 17 enables = "related-baseline" 단방향만
- **권장 fix**: README line 17-18에 "Reciprocal: related-baseline also references pae-4axis" 추가

#### Gap A19: SUMMARY.md manifest_template 축 이름 차이 (L17)
- **출처**: SUMMARY.md:32-42 → manifest_v1: `interaction`, portfolio_meta: `interaction_quality`
- **현재 README**: "interaction"만 사용, 선택 근거 없음
- **권장 fix**: README §0에 "축 이름은 interaction (manifest_v1.json:184 verbatim pin)" 결정 명시

#### Gap A20: PLAN.md "3주 MVP vs 6~8주 from-scratch 50%↓" (L18)
- **출처**: PLAN.md:10 → "현실적 MVP 비용: 3주 (from-scratch 6~8주 대비 50%↓)"
- **현재 README**: 3주 MVP의 rationale 부재
- **권장 fix**: README §3 또는 §0에 "Timeline: 3주 MVP (from-scratch 6~8주 대비 50%↓)" 추가

---

### 2.2 [B] PAE paper vs README/구현 (Background #2) — 12개 gap

#### Gap B1 (H2): `prompts/pae_judge_prompts.py:21-23` 의 I_id/I_pii "deterministic" 오기재
- **paper §3.2 verbatim (G1.md:18-23)**: I_id/I_pii 가 "**Semantic dimensions that require LLM-as-judge evaluation**" 목록에 포함
- **현재 코드**: `Deterministic metrics (NOT LLM-judge, intentionally omitted here): I_id... / I_pii...`
- **불일치**: G1 정직 보고서 권고와 모순. **Wave 6 G1 fix 가 적용되지 않은 상태 그대로**
- **권장 fix**: G1.md:47-107 의 `PAE_PROMPT_I_ID` / `PAE_PROMPT_I_PII` 2 prompt 본문 추가 + 헤더 코멘트 정정

#### Gap B2 (H2): I_id/I_pii prompt 상수 부재
- **paper §3.2**: I_id/I_pii 1줄 정의
- **현재 코드**: `pae_judge_prompts.py:332-342` `__all__` = 9 상수 (I_ID / I_PII 부재)
- **현재 PROD_READY_WAVE6.md:139-141**: "10 prompts" 주장
- **불일치**: PROD_READY claim (10) vs 실제 코드 (9) → G1 권고 미적용
- **권장 fix**: G1.md:47-107 본문 추가 + `__all__` 갱신

#### Gap B3 (M11): README §6 honesty line 의 모호성
- **paper §5.1**: I_id, I_pii, I_tone excluded from gating (3 models all 1.00)
- **현재 README:262**: "I_id and I_pii are omitted from paper §5.1 Eq.9 gating" — 모호 (paper 의 omitted? 우리 구현의 omitted?)
- **권장 fix**: 두 문장으로 분리 — (a) paper 사실, (b) 우리 구현 상태

#### Gap B4 (L): 4축 paper 정확한 이름 cite 부재
- **paper §3.2**: "Procedural Integrity", "Interaction Quality" 등 풀네임
- **현재 pae_evaluator.py:106-110**: lowercase `integrity`, `interaction` 만
- **권장 fix**: 모듈 docstring에 PAE §3.2 의 정확한 4축 이름 매핑 추가

#### Gap B5 (M12): 평가 모델 GPT-5 (paper) vs MiniMax-M3 (실측) 명시 부재
- **paper §4.1**: "LLM-as-judge evaluation with **GPT-5**"
- **현재 README §6 line 260**: "OPENAI_API_KEY (또는 호환 endpoint)" — MiniMax-M3 흐림
- **권장 fix**: §6 의 "OPENAI_API_KEY" → "MiniMax-M3 (https://api.minimax.io)" 구체화 + paper 와 judge 모델 차이 명시

#### Gap B6 (L): Score scale 변환 (0/1 ↔ 1-5) metric-by-metric 매핑 표 부재
- **paper §3.2 척도**: I_eff/I_tone/I_qf = continuous 0..1, I_intent/I_pc/I_pf/I_ec/I_df = binary 0/1
- **현재 README §6**: scale mismatch caveat 만, metric별 매핑 표 없음
- **권장 fix**: README §6 끝에 8-metric 척도 매핑 표 추가

#### Gap B7 (M): metric-to-axis 매핑 paper 정확성 (utility/efficiency/interaction/integrity)
- **paper §3.2**: I_qf 위치는 Interaction Quality 단락 (utility 가 아님)
- **현재 pae_evaluator.py:128-139**: `utility ← I_qf` (단독), `interaction ← (I_tone, I_intent)`
- **불일치**: paper 와 우리 매핑의 정확한 일치 여부 미검증 (paper fetch 필요)
- **권장 fix**: 헤더 코멘트에 paper 의 정확한 단락 위치 명시 (TBD verbatim paper fetch)

#### Gap B8 (L): "Wave 2 will wire" outdated 진술 (pae_evaluator.py:61-64)
- **현재 코드**: "**The 9th prompt (`PAE_PROMPT_GATING`) is not emitted here.** Wave 2 will wire..."
- **현재 PROD_READY_WAVE6**: wiring 완료라 주장
- **불일치**: 모듈 docstring outdated
- **권장 fix**: "Wave 2 (deprecated ref). Wave 6 G4 wired Eq.9 gating into per-axis path"

#### Gap B9 (L22): "100% paper 명세 충족" 정량 compliance 표 부재
- **paper 명세 5개**: (a) 4축 정의 / (b) 8 LLM-judge metric / (c) 2 deterministic / (d) Eq.9 gate / (e) GPT-5 judge
- **우리 구현 정량 커버리지**: (a) ✓ / (b) 6/8 ✗ (I_id/I_pii 부재) / (c) ✗ / (d) 부분 / (e) ✗ = 30% 수준
- **권장 fix**: README §1 또는 §4 끝에 paper compliance 표 추가

#### Gap B10 (M): Per-trajectory vs per-step mismatch — README 명시 부족
- **paper §3.2**: I_* metric 들은 per-trajectory 점수
- **현재 코드 (pae_evaluator.py:55-60)**: per-trajectory → per-step 강제 broadcast, MinScoreAggregator 의 step 평균 왜곡
- **현재 README §6**: scale mismatch 만 언급, per-step distortion 부재
- **권장 fix**: §6 scale mismatch caveat 끝에 "per-trajectory vs per-step" 추가

#### Gap B11 (L): README "8 metrics" 인용 vs PROD_READY "10" 불일치
- **현재 README line 207-208**: `8 metrics`
- **현재 PROD_READY_WAVE6.md:139-141**: `10 prompts` (Gap B2 참조)
- **불일치**: README 8 vs PRD 10 (코드 = 8 → README 정합, PRD 미합)
- **권장 fix**: README 8 인용은 그대로 두되 "G1 fix Wave 7+ adds I_id, I_pii" 부기

#### Gap B12 (L23): 8 semantic metric → 4 axis 매핑의 metric-to-axis 매핑 정확성
- **paper §3.2**: Utility 축의 sub-metric 명시 안 함
- **현재 `pae_evaluator.py:128-139`**: `utility ← I_qf` (단독, 추론)
- **불일치 약함**: paper 의 정확한 매핑인지 우리 재해석인지 모호
- **권장 fix**: 모듈 docstring에 paper 의 정확한 매핑 cite

---

### 2.3 [C] 외부 통합 라이브러리 vs README/구현 (Background #3) — 15개 gap

#### Gap C1 (H4): `adarubric-integration-target.md:162-167` 의 AXES 가 구현과 정반대
- **외부 AdaRubrics**: `_build_messages` 가 `rubric.dimension_names` 사용
- **현재 spec doc**: `AXES = ("tool_selection", "argument_construction", "ordering_and_control_flow", "termination_and_recovery")`
- **현재 구현 (pae_evaluator.py:105-110)**: `AXES = ("utility", "efficiency", "interaction", "integrity")`
- **불일치**: spec 문서가 코드를 잘못 lead — `_build_messages` 가 spec 의 AXES 사용 시 모든 step score drop
- **권장 fix**: spec AXES 정정 + "spec → manifest → code" 동기화 commit

#### Gap C2 (H3): LICENSE_AUDIT.md 의 τ²-bench 버전을 **잘못** 명시
- **외부 PyPI**: 404 (`pypi.org/simple/tau2-bench/`)
- **현재 LICENSE_AUDIT.md:21**: `tau2 (τ²/τ³-bench) | 1.0.1 (released 2026-07) | MIT`
- **불일치**: PyPI 부재인데 version 단언 → 정직성 위반 (G2 보고서 권고 무시)
- **권장 fix**: LICENSE_AUDIT.md:21 → `Source: github.com/sierra-research/tau2-bench@<commit>, PyPI: NOT PUBLISHED (2026-09-19), License: MIT`

#### Gap C3 (M): `pae_first30.jsonl` 의 source 표기 부재 + license 잘못 inherit
- **외부 τ-bench**: tau-bench v1 historical_trajectories (MIT)
- **현재 pae_first30.jsonl**: source 키 부재
- **현재 pae_airline_retail.jsonl:1**: `"license": "MIT (tau2-bench upstream)"` 인데 실제는 stub generator
- **불일치**: stub 파일이 upstream license inherit 표시 (정직X)
- **권장 fix**: header에 `"source": "deterministic-mock (scripts/generate_stub_trajectories_v2.py)"`, `"upstream_license": "n/a (synthetic)"` 추가

#### Gap C4 (OK): `cross_eval_tau_bench_v1.jsonl` source 정직 (PASS)

#### Gap C5 (OK): `@scorer(metrics={...})` 6개 키 모두 일치 (PASS)

#### Gap C6 (OK): Inspect AI adapter `score(state, target)` signature 정합 (PASS)

#### Gap C7 (L): AdaRubrics `_build_messages` docstring 의 line 217 vs 186 stale
- **외부**: parent 가 line 186/200 에서 호출
- **현재 pae_evaluator.py docstring**: "trajectory_evaluator.py:217"
- **불일치 약함**: docstring 의 stale reference (runtime 영향 없음)
- **권장 fix**: docstring line 217 → 186으로 정정

#### Gap C8 (OK): `LLMClient.generate_structured` 호출 정확 (PASS)

#### Gap C9 (L): `_convert_raw` 호출 — parent protected API 직접 호출 (refactor risk)
- **외부**: `_convert_raw` protected method (single underscore)
- **현재 코드 (pae_evaluator.py:608)**: 직접 호출
- **불일치 약함**: 동작 OK, 향후 AdaRubrics rename 시 breakage 가능
- **권장 fix**: pinned commit SHA 명시 + protected API 호출 주석

#### Gap C10 (OK): `MinScoreAggregator` 주입 정합 (PASS)

#### Gap C11 (OK): τ²-bench PyPI 미배포 README §1 정직 명시 (PASS)

#### Gap C12 (OK): τ²-bench v1 historical_trajectories 출처 정직 (PASS)

#### Gap C13 (OK): pae_airline_retail.jsonl stub marker self-disclosed (PASS)

#### Gap C14 (L): protected class import — AdaRubrics refactor risk
- **외부**: `_EvaluationResponse`, `_StepEvalRaw`, `_DimensionScoreRaw` (underscore-prefix)
- **현재 코드 + tests**: protected class 직접 import
- **불일치 약함**: production + test 양쪽 import → breakage surface
- **권장 fix**: AdaRubrics 를 pinned commit / `externals/` local clone 으로 lock

#### Gap C15 (M10): `prompts/pae_judge_prompts.py:15-19` docstring ↔ `pae_evaluator.py:134-139` `AXIS_TO_SUBPROMPTS` 매핑 불일치
- **현재 prompts/pae_judge_prompts.py docstring**: `Utility ← (I_eff, I_tone, I_intent, I_qf)` (4 metric aggregate)
- **현재 pae_evaluator.py:134-139**: `utility ← I_qf` (1 metric), `interaction ← (I_tone, I_intent)` (2 metric)
- **불일치**: docstring 의 aggregate 의도와 구현의 단일/소수 매핑 사이 mismatch
- **권장 fix**: docstring을 실제 AXIS_TO_SUBPROMPTS 와 일치하도록 정정

---

### 2.4 [D] Wave 5/6/7 보고서 vs README (Background #4) — 14개 gap

#### Gap D1 (H1): §9.2 AUC/κ/CM 정정 누락
- **권위 PROD_READY.md v4**: AUC 0.6880 / κ 0.5800 / FP 21
- **현재 README line 350**: AUC 0.6680 / κ 0.4600 / FP 27
- **불일치**: PRD v4 정정 (v1→v2 적대적 검증 3건 중 1건) README 미반영
- **권장 fix**: README §9.2 표 전체 PRD v4 §3.3 / PRD W6 §4.3 값으로 교체 (7 cell 정정)

#### Gap D2 (M1): §9.6 Pydantic 표기 Wave 5 baseline 정지
- **권위 PROD_READY.md:317**: "11/320 (3.4%)"
- **현재 README §9.6.2**: "5/180 (W5-T2), 4/40 (W5-T5), 2/100 (W5-T3)" (합 11/320 OK이나 정지)
- **권위 wave6_g4_real_eval_result.md §6.1**: **0/30 (0%)** (Wave 6 G4 실측)
- **불일치**: PRD v4 는 정정 안 됨 + Wave 6 G4 결과 미반영
- **권장 fix**: README §9.6 항목 2 두 줄로 갱신 (Wave 5 baseline + Wave 6 G4 실측)

#### Gap D3 (M2): §9.6 항목 3 "Wave 6 권장" → Wave 6 G4 opt-in 완료 outdated
- **권위 wave6_g4_real_eval_result.md**: 0/30 정량 검증 완료
- **현재 README §9.6.3**: "Wave 6 권장" (미래형)
- **권장 fix**: §9.6 항목 3 을 "Wave 6 G4 opt-in 완료" 로 교체 + 정량 결과 cite

#### Gap D4 (M3): §6 caveats 끝에 "Artifact type 정정 (Wave 7)" cross-ref 부재
- **권위 PROD_READY_WAVE7 §6.2**: "11 naming | FAIL | README §0 'skill' 용어 불일치"
- **현재 README §6**: Artifact type 정정 cross-ref 없음 (line 13 만 정정)
- **권장 fix**: §6 끝에 "Artifact type 정정 (Wave 7): OpenCode custom tool (skill 아님)" 추가

#### Gap D5 (M4): §1 τ²-bench 블록 끝에 "코드 import 무관 사실" 부재
- **권위 G2 보고서**: 권고 안 #2 (코드 import 무관)
- **현재 README §1 line 91-97**: PyPI 미배포 명시만 (안 #1)
- **권장 fix**: §1 τ²-bench 블록 끝에 "본 classifier 코드는 τ²-bench 를 import 하지 않음" 추가

#### Gap D6 (L6): §6 caveats line 262 끝에 "Appendix 0.B Table 5 부재" 한 문장 누락
- **권위 G1 보고서 D.5**: 두 번째 문장 (Appendix 0.B Table 5 부재) 누락
- **현재 README line 262**: G1 첫 번째 문장만 (8 PAE judge prompts [RECONSTRUCTED])
- **권장 fix**: "Appendix 0.B Table 5 에 I_id/I_pii 의 typed error code 부재" 추가

#### Gap D7 (M8): PROD_READY_WAVE7 §4 "USE WHEN / DO NOT USE" 누락
- **권위 PROD_READY_WAVE7 §4**: 7개 항목 (trajectory 검토 / benchmark 의심 / 두 agent 비교 / production monitor)
- **현재 README 어디에도**: USE WHEN/DO NOT USE 발견 안 됨
- **권장 fix**: README §2 끝에 "§2d. OpenCode @pae_classify_trajectory 사용 (Wave 7)" 추가

#### Gap D8 (M6): §9.9 "score_real_minimax_*.py 도 opt-in 필요" 주의 부재
- **권위 wave6_g4_real_eval_result.md §5.2**: score_real_minimax_all.py 만 fix, gold/one_trajectory 미 fix
- **현재 README §9.9**: 단일 trajectory 평가 안내만
- **권장 fix**: §9.9 끝에 "주의: opt-in 은 score_real_minimax_all.py 에서만 동작. gold/one_trajectory 미 fix" 추가

#### Gap D9 (H5): Wave 6 G4 실측 결과 (0/30) §9.9 의 "theoretical" outdated
- **권위 wave6_g4_real_eval_result.md §6.1**: **0/30 (0%)** 실측
- **현재 README §9.9 마지막 줄**: "Pydantic error: 11/320 (3.4%) -> 0/320 (theoretical; not yet measured at scale)"
- **권장 fix**: §9.9 의 "theoretical; not yet measured" → "**Wave 6 G4 30-traj dry-run: 0/30 (0%)** ([wave6_g4_real_eval_result.md])"

#### Gap D10 (L): REPRODUCE.md LOC vs README 누락
- **권위 WORK_HISTORY.md:104**: REPRODUCE.md = 251줄 (현재)
- **현재 README**: REPRODUCE.md 줄 수 미기재
- **사용자 작업지시서**: "291줄 stale" → 실제로는 251줄
- **권장 fix**: §9.8 에 "REPRODUCE.md (251 lines)" 추가

#### Gap D11 (M9): PROD_READY_WAVE7 §6.2 "11개 적대적 검증" 누락
- **권위 PRD W7 §6.2**: 11개 항목 (plugin / CLI / stdin·stdout / 에러 처리 / timeout / config / description / testing / dep mgmt / isolation / naming)
- **현재 README 어디에도**: 11개 검증 + Wave 7 fix 매핑 부재
- **권장 fix**: §6 끝 또는 신규 §11 — 11개 항목 표 + Wave 7 fix 매핑

#### Gap D12 (M7): PROD_READY_WAVE7 §3 "고객용 사용법" 시나리오 4개 누락
- **권위 PRD W7 §3**: 시나리오 A/B/C/D (단일/배치/cross-domain/probe)
- **현재 README §2**: 3개 subsection (stub/real/full) 만
- **권장 fix**: §2d 또는 §10 — PRD W7 시나리오 A 의 verbatim 결과 1 paragraph 발췌

#### Gap D13 (L13): §9.5 W5-T2 토큰 1,214,425 vs PRD v4 1,214,480
- **권위 PRD v4**: 1,214,480
- **현재 README line 393**: 1,214,425
- **불일치**: 55 토큰 차이 (원인 미상)
- **권장 fix**: §9.5 W5-T2 토큰 = 1,214,480 정정

#### Gap D14 (M5): §9.7 Wave 7 신규 8개 파일 누락
- **권위 PRD W7 부록 A**: pyproject.toml / .opencode/plugins/corrupt-success.js / tests 2 신규 / argparse 4 scripts / README §0 / WORK_HISTORY
- **현재 README §9.7**: Wave 5 산출물만
- **권장 fix**: 신규 §9.10 — Wave 7 산출물 8개 파일 목록

---

## 3. 권장 우선순위 (severity + 작업량)

### 3.1 즉시 (P0) — Wave 7 후속 작업 시작 전 정정 권장

| # | Gap | 정정 위치 | 작업량 |
|---|-----|-----------|--------|
| H1 | §9.2 AUC/κ/CM | README §9.2 표 7 cell | 5분 |
| H2 | `prompts/pae_judge_prompts.py` G1 fix 미적용 | 코드 파일 | 30분 |
| H3 | LICENSE_AUDIT.md τ²-bench version 정직성 | LICENSE_AUDIT.md:21 | 5분 |
| H4 | spec 문서 AXES 정반대 | adarubric-integration-target.md:162-167 | 5분 |
| H5 | §9.9 "theoretical" → 실측 결과 | README §9.9 | 2분 |

### 3.2 다음 Wave (P1)

| # | Gap | 작업량 |
|---|-----|--------|
| M1-M12 | §9.6 / §6 / §9.7 / §9.9 / §2 등 다중 정정 | 각 5~10분 |
| D11 | §11 신규 (PRD W7 §6.2 11개 검증) | 30분 |
| D7 | §2d 신규 (USE WHEN/DO NOT USE) | 15분 |
| D12 | §2d 또는 §10 (PRD W7 §3 시나리오) | 15분 |
| D14 | §9.10 신규 (Wave 7 산출물 8개) | 5분 |

### 3.3 향후 (P2) — 정직성 강화

| # | Gap | 작업량 |
|---|-----|--------|
| L1-L23 | minor 정직 명시 / metric 매핑 표 / cross-ref 추가 | 각 5~10분 |

---

## 4. 권위 출처 인용 통계

| 출처 문서 | 발견 gap 수 | 인용 우선순위 |
|---|---|---|
| PROD_READY.md v4 | 4개 (H1, M1, D13, D2) | 🥇 권위 |
| PROD_READY_WAVE6.md | 2개 (H2, D8) | 🥈 권위 (forward-looking) |
| wave6_g4_real_eval_result.md | 4개 (H5, M2, M6, D9) | 🥉 권위 (실측) |
| HANDOFF.md | 4개 (A1, A3, A4, A6) | 🏅 권위 |
| SUMMARY.md | 4개 (A5, A11, A17, A18) | 🏅 권위 |
| scope.md | 2개 (A7, A5) | 🏅 권위 |
| PLAN.md | 3개 (A8, A9, A10, A20) | 🏅 권위 |
| REPRODUCE.md | 3개 (A14, A15, A16) | 🏅 권위 |
| LICENSE_AUDIT.md | 3개 (A12, A13, H3) | 🏅 권위 |
| PAE paper (G1 보고서 발췌) | 6개 (B1, B2, B3, B5, B9, B10) | 🌐 권위 |
| AdaRubrics API (실측) | 1개 (H4) | 🌐 권위 |
| τ-bench v1 schema (실측) | 1개 (C3) | 🌐 권위 |

**중복 제외 시 unique gap = ~40개** (A1=L11, A11=L15, A12=L10, B1=part of H2, B2=part of H2, B11=L22, D2=partial M1, D9=H5, D14=M5)

---

## 5. 한 줄 요약

**README.md 는 Wave 5/6/7 코드와 동기화 부분 갱신 (3.4% → 0% 정량 결과, OpenCode custom tool 정정) 외, 5개 권위 출처 (PROD_READY v4 / W6 / W6 G4 실측 / HANDOFF / SUMMARY / scope / PLAN / REPRODUCE / LICENSE_AUDIT / PAE paper) 와 약 40개 gap 보유**. **즉시 fix 5건 (P0)** + **다음 Wave 정정 12건 (P1)** + **향후 minor 정직성 강화 23건 (P2)** 권장. 가장 critical 한 갭은 **PAE paper 정량 compliance 30%** (G1 fix 미적용, H2) — Wave 6 G4 코드 작성은 완료했으나 paper §3.2 의 8 metric 중 I_id/I_pii prompt 2개가 실제 코드에 부재.

**본 문서가 release-blocking 정정 작업의 권위 baseline 역할**.
