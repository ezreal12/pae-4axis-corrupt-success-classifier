# SCOPE — `pae-4axis` Corrupt-Success Classifier

## 이 프로젝트가 다루는 범위

### In scope

- **PAE 4축 분류 모델 학습**
  - 입력: trajectory (에이전트 실행 로그, 도구 호출, 출력을 포함)
  - 출력: 4축 점수 (Utility / Efficiency / Interaction Quality / Procedural Integrity, 각 0~1)
  - 학습 데이터: 540개 라벨 trajectory (또는 동등한 규모의 자체 라벨링)

- **Inspect AI scorer adapter 작성**
  - `class InspectAI4AxisClassifier(Score)` 형태의 Inspect AI scorer 슬롯 호환 어댑터
  - 기존 Inspect AI eval suite의 trajectory를 입력으로 받아 4축 점수 + corrupt_success_label 출력
  - adapter 자체는 표준 JSON I/O, 외부 호출형

- **Corrupt-success 정량 점수 산출**
  - Pass^N 게이트 점수 (4축 모두 임계 통과 여부)
  - 단일 `corrupt_success_score: float` (0=진짜 성공, 1=거짓 성공)

- **모델별 failure signature 추출**
  - 동일 eval suite에 대해 5개 이상 모델의 corrupt-success 패턴 분석
  - 예: Kimi-K2-Thinking 정책 위반 집중, Mistral-Large-3 충실도 실패 집중

- **공개 산출물**
  - 학습된 4축 분류 모델 weight (또는 호환 형식)
  - 540개 라벨 데이터셋 (또는 그 일부, 라이선스 허용 시)
  - Inspect AI 통합 demo
  - 평가 프로토콜 문서

### 입력 형식 (in-scope)

- Inspect AI 표준 trajectory 형식
- OpenAI Agents SDK / LangGraph / Hermes / Pi 등 표준 trajectory (변환 어댑터 작성 시)

### 출력 형식 (in-scope)

- `corrupt_success_score: float`
- `axis_scores: {utility: float, efficiency: float, interaction: float, integrity: float}`
- `corrupt_success_label: bool`
- `pass_n_gate: bool` (모든 축이 임계 통과 여부)

## 이 프로젝트가 다루지 않는 범위

### Out of scope

- **인간 평가자 풀(pool) 운영** — METR-style 인간 평가자 라벨링 시스템 자체는 본 프로젝트 범위 밖. 본 프로젝트의 학습 데이터는 외부에서 확보하거나 기존 라벨을 활용.

- **새 eval 인프라 구축** — Inspect AI 외에 다른 eval 프레임워크 (METR, VitaBench, Spec Kit) 와의 통합은 본 프로젝트의 1차 목표가 아님. 별도 wrapper는 별도 프로젝트.

- **Trajectory 자체의 신뢰성 보장** — trajectory가 변조되지 않았다는 보장은 본 프로젝트 범위 밖. 의도 봉투 서명(`related-envelope`) 같은 별도 프로젝트의 영역.

- **Drift 감지 / Indeterminacy 분류** — 의도 드리프트나 애매함 분류는 `related-drift-meter` (drift meter) / `related-gate` (indeterminacy gate) 의 영역. 본 프로젝트는 4축 점수만 출력하고, drift / indeterminacy 분석은 입력으로 사용하지 않음.

- **Cross-harness 동일성 보장** — 동일 trajectory가 Pi/Hermes에서 동일 점수를 받는다는 보장은 본 프로젝트가 직접 제공하지 않음. trajectory 자체가 harness마다 다를 수 있고, 이 차이는 cross-harness 표준화 영역 (category-02 등).

- **특정 모델 / 특정 벤치마크에 종속** — 본 프로젝트는 일반화된 분류기를 지향. 특정 모델(예: Claude 3.7) 또는 특정 벤치마크(예: tau-bench)에 lock-in 되지 않음.

- **보안 / 안전 위반 분류** — 절차 위반(procedural integrity) 만 다룸. 안전(safety) / 보안(security) 위반은 `near-miss-audit` 의 영역이며 본 프로젝트는 그것과 결합될 수 있으나 자체적으로 포함하지 않음.

- **Open-ended 작업 평가** — 디자인 / 전략 / 리서치 같은 정답 없는 작업 평가는 `related-baseline` 의 영역. 본 프로젝트는 그것의 upstream scorer로 동작.

- **코딩 에이전트 하네스 실시간 통합** — Claude Code / OpenCode의 hook·plugin 슬롯에 끼워 세션 중 실시간 차단·사후 감사를 수행하는 것은 파생 확장으로 분리 (`extension-coding-agents.md` 참조). 원 프로젝트의 done criteria에 포함되지 않음.

## 평가 기준 (이 프로젝트가 "done" 이라 부를 수 있는 조건)

### Done criteria

1. **학습된 분류 모델 weight 공개** + 540개 라벨 데이터셋 (또는 동등한 규모) 공개.
2. **Inspect AI scorer adapter** 가 Inspect AI 공식 eval suite에서 import → score → return 형태로 1줄 코드로 사용 가능.
3. **4축 점수 + corrupt_success_score** 출력 형식이 manifest_template과 일치.
4. **Pass^N 게이트** 가 기존 단일-pass eval suite에 drop-in 적용되어, 동일 모델의 단일-pass 점수와 4축-pass 점수가 어떻게 다른지를 demo로 시연.
5. **5개 이상 모델** 의 failure signature 추출 — 모델별 (절차 위반 집중 vs 충실도 실패 집중 등) 패턴이 데이터로 보고됨.
6. **Cross-eval 재현성** — tau-bench 외에 최소 1개 다른 eval (예: SWE-bench, MLE-bench, OSWorld) 에서도 동일 adapter가 동작.
7. **공개 문서** 에 Pass^N 게이트 절차, Pass^N vs single-pass 점수 비교 표, 모델별 failure signature 표 포함.

### Verification methods

- 4축 점수의 inter-annotator agreement (Cohen kappa) ≥ 0.6
- classifier AUC ≥ 0.8 (binary corrupt vs genuine success)
- adapter unit test + integration test with Inspect AI suite

## 리스크

### R1. 데이터 부족 (HIGH)

540개 라벨 trajectory 확보가 가장 큰 병목. tau-bench / 공개 eval suite에서 추출하더라도 4축 라벨링 작업 자체가 비용 큼. 라이선스 문제로 공개가 어려울 수 있음.

**완화**: 공개 라벨된 데이터셋 (PAE 논문, METR 측정 사례) 우선 사용. 자체 라벨링 시 다중 평가자 합의 (Cohen kappa ≥ 0.6) 로 품질 확보.

### R2. 분류 모델의 일반화 (MEDIUM)

trajectory가 harness마다 (Pi / Hermes / LangGraph) 다른 형식이고, 학습 데이터가 한 harness에 편중되면 다른 harness에서 성능 저하.

**완화**: 학습 데이터에 다중 harness trajectory 포함. cross-harness benchmark 별 AUC 보고.

### R3. Pass^N 게이트의 적절한 임계치 (MEDIUM)

각 축의 "통과" 임계치를 어떻게 정하느냐에 따라 Pass^N 결과가 크게 달라짐. 너무 낮으면 거의 모든 게 통과, 너무 높으면 거의 모든 게 실패.

**완화**: 임계치 sweep (예: 0.5 / 0.6 / 0.7 / 0.8 / 0.9) 결과를 함께 공개, sensitivity analysis 포함.

### R4. Inspect AI scorer 슬롯 호환성 (LOW-MEDIUM)

Inspect AI의 scorer base class가 받는 입력 형식이 본 프로젝트 trajectory 형식과 정확히 일치하지 않을 수 있음. 4축 점수를 단일 scorer가 다중 출력으로 내보낼 수 있는지 미확인.

**완화**: Inspect AI 소스코드 사전 검증. 필요 시 4개 단일 scorer + aggregator 패턴으로 분해.

### R5. depends_on 불일치 (LOW, 데이터 신뢰성)

portfolio_meta.json이 `related-gate` (indeterminacy gate) 를 depends_on으로 기록. 만약 이게 옳다면 본 프로젝트가 A (skill) 가 아니라 B (harness) 분류로 재평가될 수 있고, `related-gate` 가 선행되어야 한다.

**완화**: 시작 전에 portfolio_meta 데이터 출처 재확인. 가장 canonical한 manifest_v1.json + per-project 모두 빈 배열이므로 그쪽을 우선.

### R6. 모델별 failure signature의 일반화 (MEDIUM)

특정 시점의 모델별 signature가 모델 업데이트 후 무효화될 수 있음. snapshot의 일회성 데이터.

**완화**: 모델 업데이트 시 signature 재측정 절차를 공개 eval protocol에 포함. signature의 일관성을 monitor 하는 별도 프로젝트 (grader-bias-monitor) 와 결합 고려.

### R7. CRITERIA.md A 5번째 기준 (100~1,000 LOC) 충족 여부 (LOW)

adapter 자체는 100 LOC이지만 분류 모델 학습 + 데이터 파이프라인을 합치면 1,000 LOC 초과 가능. **이 경우 A 분류가 부적절하고 B (harness) 가 더 적절**.

**완화**: 분류 모델 학습은 외부 라이브러리 (예: scikit-learn, transformers) 활용으로 adapter LOC를 1,000 이하로 유지. 모델 weight 자체는 별도 artifact.

### R8. 의존성 그래프의 category-09 / category-14 미확인 (LOW)

portfolio_meta.cross_category_links가 `near-miss-audit`, `postmortem`을 명시하지만, 이 ID들이 실제 매니페스트에 존재하는지 확인 안 됨. cross-link가 placeholder일 수 있음.

**완화**: category-09 / category-14 manifest_v1.json에서 실제 ID 확인 후에만 의존성 가정.
