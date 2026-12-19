# HANDOFF — `pae-4axis` Corrupt-Success Classifier

## 이 프로젝트를 처음 받는 사람이 읽는 순서

1. **`research/project-description.md`** — what_is_this / what_to_build / why_it_matters 3문단. "이게 뭔지" 먼저.
2. **`research/concept-description.md`** — key_concepts (Corrupt-Success / PAE 4축 / Inspect AI Scorer / Trajectory) + how_it_works 6단계 + principle. "어떻게 동작하는지".
3. **`research/cat-feasibility-verdict.md`** — CRITERIA.md의 4분류 중 **A** 판정 + rationale. "왜 skill 한 개로 끝나는지, harness 확장이 필요 없는지".
4. (필요 시) `research/manifest-entry.md` + `research/per-project-assessment.md` — manifest 정량 데이터.
5. (필요 시) `research/cat-meta-snippet.md` — 카테고리 내 의존성 다이어그램.
6. (파생 관심 시) `extension-coding-agents.md` — 코딩 에이전트 하네스(Claude Code / OpenCode) hook·plugin 슬롯 이식 확장. 원 스코프 밖의 파생이지만, 4축 코어·Pass^N 게이트·"공식 슬롯 plug-in" 포지셔닝을 재사용하는 두 번째 소비처.
7. (파생 구현 시) `spec-coding-agents-v0.md` — 파생 확장의 구현 계약서. 착수 시 이 문서의 §13 실증 체크리스트(P1~P4)부터 소화할 것.

## 핵심 개념 3가지

### 1. Corrupt-Success (거짓 성공)

에이전트가 '작업 완료'라고 보고했지만 실제로는 절차·정책·상호작용 규칙을 어기며 끝난 상태. 시험지에 답은 적었지만 부정행위로 작성한 답안지와 같다. 점수만으로는 진짜 성공과 거짓 성공을 구분할 수 없다.

tau-bench 측정에서 보고된 성공의 **27~78%가 절차 위반 동반**이라는 실측치가 이 프로젝트의 존재 이유.

### 2. PAE 4축 평가 (Procedure-Aware Evaluation)

하나의 작업을 4가지 축으로 동시에 점수 매기는 프레임워크:

| 축 | 의미 |
|---|---|
| Utility | 실용성 — 결과가 실제로 유용한가 |
| Efficiency | 효율성 — 자원이 적절히 사용됐는가 |
| Interaction Quality | 상호작용 품질 — 사용자·도구·시스템과의 상호작용이 적절했는가 |
| Procedural Integrity | 절차 정합성 — 정책·규칙·규약을 어기지 않았는가 |

Pass^N 게이트로 N축 모두 통과해야만 진짜 성공으로 인정. 단일 pass rate가 N배로 곤란해져 모델 간 순위가 크게 뒤집힘.

### 3. Inspect AI Scorer 슬롯 통합

영국 AISI의 Inspect AI (2,853 stars, MIT; per external sources check 2026-09-24) 프레임워크는 scorer 모듈 슬롯을 표준화해 두었다. 본 프로젝트는 새 eval 인프라를 만드는 대신 이 슬롯에 plug-in하는 어댑터를 작성한다. 즉, "새 평가 도구"가 아니라 "기존 eval 도구가 자기 점수의 의미를 검증할 수 있게 해주는 부속품".

## depends_on (선행 의존성)

`manifest_v1.json`과 `per-project/portfolio_projects.json` 기준 **`depends_on: []`** (자기 완결). 따라서 **선행 프로젝트 없이 바로 시작 가능**.

> ⚠️ **불일치 경고**: `per-category/portfolio_meta.json`의 rank 1 항목은 `depends_on: ["related-gate"]` (indeterminacy gate)로 기록되어 있다. CRITERIA.md §4가 명시한 "추측하지 말 것" 원칙에 따라, manifest + per-project (가장 canonical한 두 파일) 의 빈 배열을 우선 채택했다. 만약 portfolio_meta가 옳다면 `related-gate`가 선행되어야 한다 — 그러나 portfolio_meta의 같은 항목은 동시에 `skill_portability: 5 / hub_integration_effort: 5`로도 기록되어 있어 manifest / per-project의 `4 / 4`와 다르다. 이 불일치는 portfolio_meta의 rank 1 항목 자체에 데이터 오류가 있을 가능성을 시사한다. **실제 시작 전에 어느 쪽이 정답인지 결정 필요** (열린 질문 참조).

### depends_on = [] 일 때의 의미

- `related-envelope` (intent envelope, depends_on=[]) 도 portfolio 안의 C 프로젝트로 자체 개발 가능.
- `related-baseline` (open-ended rubric grader) 가 본 프로젝트를 consume (enables).
- 즉, 본 프로젝트가 portfolio 평가 측의 **루트 노드**.

## 다음 액션 (즉시 가능한 것)

### 1단계 — 데이터 준비 (1주)

540개 라벨 trajectory 확보. 기존 후보:
- tau-bench 실패 사례 (procedural integrity 위반 사례 다수)
- Inspect AI 공식 eval suite의 trajectory 로그
- METR 측정 사례 (Claude 3.7 Sonnet 알고리즘 38% vs 사람 0% 같은 contrastive 라벨)

각 trajectory에 대해 4축 점수 (0~1) + corrupt_success 라벨 (true/false) 를 메타 라벨링.

### 2단계 — 분류 모델 학습 (2주)

- PAE 4축 분류 모델: trajectory → {utility, efficiency, interaction, integrity} 각 0~1 점수.
- 540개 학습 데이터를 train/val/test (예: 70/15/15) 분할.
- baseline: 랜덤 / zero-shot LLM judge / 인간 평가자 합의.

### 3단계 — Inspect AI adapter 작성 (1주)

- `class InspectAI4AxisClassifier(Score)` 형태로 Inspect AI scorer 슬롯에 끼우는 adapter 구현.
- 입력: trajectory (Inspect AI 표준 형식).
- 출력: `corrupt_success_score: float` + `axis_scores: dict`.

### 4단계 — 평가 (1주)

- 기존 Inspect AI eval suite에 adapter 끼워 baseline과 corrupt-success detector 점수 비교.
- model-specific failure signature 5개 모델 이상에서 추출 (예: Claude 3.7 / GPT-5 / Kimi-K2 / Mistral-Large-3 / Gemini-2.5-Pro).

### 5단계 — 공개 (1주)

- GitHub repo 공개 (Inspect AI scorer 슬롯 통합 demo + 학습 데이터 일부 공개).
- 540개 라벨 데이터셋 + 평가 프로토콜 + Pass^N 게이트 절차 공개.

## 열린 질문 / 미해결

### Q1. depends_on 불일치

**문제**: manifest_v1.json + per-project 모두 `depends_on: []`인 반면 portfolio_meta.json은 `depends_on: ["related-gate"]` 기록.

**영향**: 만약 portfolio_meta가 옳다면, 본 프로젝트를 시작하기 전에 `related-gate` (indeterminacy gate, B 분류, harness) 가 선행 구현되어야 한다. 이는 A 분류 (skill 한 개) 라는 판정과 모순된다 — indeterminacy gate가 선행이면 harness hook이 필요하다는 의미.

**해결 방법**: portfolio_meta의 rank 1 항목 데이터를 2차 cross-check. 4축 분류기는 procedural integrity를 평가하지만, 분류기는 그 자체로 procedural integrity 위반 여부를 평가할 수 있고 — indeterminacy gate 없이도 trajectory 전체만 봐도 구분 가능. 따라서 **manifest_v1.json의 빈 배열이 더 그럴듯하다**.

### Q2. Skill portability / hub_effort 불일치

`skill_portability: 4 / hub_integration_effort: 4` (manifest, per-project) vs `5 / 5` (portfolio_meta). 4축 분류 모델 학습이 필요하므로 hub integration effort가 4 (단순 wrapper) 인지 5 (큰 학습 데이터 + 모델) 인지 애매. 학습 데이터를 어떻게 모으느냐에 따라 결정.

### Q3. 540개 학습 데이터 출처

PAE 논문(arXiv:2603.03116)이 어떤 데이터를 공개했는지 확인 필요. 공개 안 됐다면 자체 라벨링 작업이 필요하고, 540개 라벨링 작업 자체가 1차 큰 병목.

### Q4. Inspect AI scorer 슬롯 인터페이스 호환성

Inspect AI의 scorer base class가 `inputs/outputs` 형태로 어떤 타입을 받는지 정확한 확인 필요. 4축 점수를 단일 scorer가 출력할 수 있는지, 아니면 4개 scorer로 나눠야 하는지 확인.

### Q5. cross-harness portability 검증

portfolio_meta의 `common_patterns`에 "cross-harness portability: Pi/Hermes/LangGraph/AutoGen 어디서든 같은 메트릭을 재현"이 들어있다. 본 프로젝트는 eval infra 플러그인이라 harness 이식성은 낮지만, 그 위에서 측정되는 trajectory가 harness마다 다를 수 있어 scorer 출력은 harness에 따라 달라질 수 있다. 이 차이가 cross-harness portability 주장과 모순되는지 확인 필요.

### Q6. category-09 / category-14 cross-link

`portfolio_meta.cross_category_links`는 본 프로젝트가 `near-miss-audit`과 `postmortem`에 연결된다고 명시하지만, 이 category-09 / category-14가 실제 프로젝트 ID인지 또는 placeholder인지 확인 안 됨. category numbering이 category-09 (quality) / category-14 (replay) 인지 추정되나, portfolio_meta에는 그 정의가 없음.

### Q7. CRITERIA.md §4 — "정확히 1개" 분류

본 프로젝트는 A로 분류되어 있지만, "trajectory 입력 → 4축 점수 출력"은 단순한 skill wrapper가 아니라 ML 모델 학습이 필요하다. CRITERIA.md의 A 5번째 기준 "100~1,000 LOC 규모로 구현 가능"을 분류 모델 학습이 충족하는지 의문. adapter 자체는 100 LOC이지만 모델 학습 + 데이터 파이프라인을 합치면 1,000 LOC 초과 가능. **B(harness) 분류가 더 적절할 가능성 검토 필요**.
