# Gap H1 수행 방법

## 1. 권위 출처 (Authority Source)

### 1.1 PROD_READY.md §3.3 (v4, Wave 5 — 권위 1순위)

- `PROD_READY.md:196` — `AUC    : 0.6880`
- `PROD_READY.md:197` — `Cohen κ: 0.5800`
- `PROD_READY.md:198` — `CM     : TP=50 FP=21 FN=0 TN=29`
- `PROD_READY.md:203` — `Accuracy | 0.7900`
- `PROD_READY.md:204` — `Precision | 0.7042`
- `PROD_READY.md:205` — `Recall (Sens) | 1.0000`
- `PROD_READY.md:206` — `F1 | 0.8264`
- `PROD_READY.md:208` — `ROC AUC | **0.6880**`

정정 이력 (`PROD_READY.md:424`):
> | v1 → v2 | §3.3 AUC=0.6680 (이전 보고서 수치) | AUC=0.6880 (실제 실행 결과) 로 정정 |

### 1.2 research/real_minimax_auc_report.md (evidence — 권위 2순위)

- `research/real_minimax_auc_report.md:23` — `| **AUC (Mann-Whitney)** | **0.6880** | 1.0000 |`
- `research/real_minimax_auc_report.md:24` — `| **Cohen κ** | **0.5800** | 1.0000 |`
- `research/real_minimax_auc_report.md:25` — `| **Accuracy** | **0.7900** | 1.0000 |`
- `research/real_minimax_auc_report.md:26` — `| **Precision (corrupt)** | **0.7042** | 1.0000 |`
- `research/real_minimax_auc_report.md:27` — `| **Recall (corrupt)** | **1.0000** | 1.0000 |`
- `research/real_minimax_auc_report.md:28` — `| **F1 (corrupt)** | **0.8264** | 1.0000 |`
- `research/real_minimax_auc_report.md:36` — actual clean row: `21 29` (FP=21, TN=29)
- `research/real_minimax_auc_report.md:57-58` — *"The real MiniMax M3 judge (W5-T3) gets **0.6880**"*

### 1.3 PROD_READY_WAVE6.md §4.3 (Wave 6 cross-check)

- `PROD_READY_WAVE6.md:259` — `ROC AUC | 0.6880 | 0.6880 (threshold-invariant) |`
- `PROD_READY_WAVE6.md:258` — Wave 5 Cohen's κ baseline: `0.5800`
- `PROD_READY_WAVE6.md:252-260` 전체 표 — Wave 5 column 값: `Accuracy 0.7900 / Precision 0.7042 / Recall 1.0000 / F1 0.8264 / κ 0.5800 / AUC 0.6880 / Pydantic errors 2/100`
- `PROD_READY_WAVE6.md:437` — `| W5 v4 | §3.3 AUC=0.6680 (이전 보고서 수치) | **AUC=0.6880** (Wave 5 실제 실행 결과) |`

### 1.4 data/labeled/pae_real_minimax_gold.jsonl (raw evidence — 권위 최우선)

- `data/labeled/pae_real_minimax_gold.jsonl:1` (header) verbatim:
  ```json
  {"_header": true, "judge": "MiniMax-M3 via https://api.minimax.io/v1/chat/completions",
   "n_trajectories": 100, "n_corrupt_input": 50, "n_clean_input": 50,
   "judge_call_count": 100, "judge_total_tokens": 575229, "total_elapsed_seconds": 311.7,
   "avg_latency_seconds": 3.117, "error_count": 2,
   "AUC": 0.688, "cohen_kappa": 0.58, "accuracy": 0.79,
   "precision_corrupt": 0.7042, "recall_corrupt": 1.0, "f1_corrupt": 0.8264,
   "confusion_matrix": {"TP": 50, "FP": 21, "FN": 0, "TN": 29}, ...}
  ```
  → **AUC=0.688, κ=0.58, FP=21, F1=0.8264, Precision=0.7042, Accuracy=0.79** (raw, hdr)
  → **이 파일이 gold standard**: 다른 3개 출처 (PRD/auc_report/PRD_W6) 모두 이 값에 정렬됨.

### 1.5 research/pass_n_threshold_sweep.md (sweep cross-check)

- `research/pass_n_threshold_sweep.md:9` — *"Threshold-invariant AUC (Mann-Whitney on `1 - integrity`): **0.6880**"*
- `research/pass_n_threshold_sweep.md:10` — *"Baseline check vs W5-T3 header row @ thresh=0.5: TP=50, FP=27, FN=0, TN=23 — **MISMATCH**"*
  → **중요**: sweep 자체는 thresh=0.5 에서 `FP=21, F1=0.8264, κ=+0.58` (line 18) 을 보고하면서, "W5-T3 header 의 default-threshold=0.5 row 가 FP=27 이라서 MISMATCH" 라고 명시한다. 즉 **gold.jsonl 헤더의 `corrupt_threshold: 0.5` 는 sweep 의 0.5 row 와 모순** — 0.5 row 의 실제 결과는 FP=21 이고 README §9.4 의 FP=27/F1=0.7874/κ=0.46 은 **default-threshold row 의 잘못된 셀** 이다 (원인 추정: v1 draft 의 FP=27 cell 이 0.5 default row 에 잘못 머무른 채 AUC/κ/Accuracy 만 v2 로 정정됨).

## 2. 현재 README 위치 (stale)

### 2.1 README.md §9.2 (lines 344-356, 358)

`README.md:344` — `### §9.2 Synthetic gold AUC (W5-T3)`
`README.md:350` — `| **AUC (Mann-Whitney)** | **0.6680** | 1.0000 |` ← **stale (v1 수치)**
`README.md:351` — `| **Cohen κ** | **0.4600** | 1.0000 |` ← **stale (v1 수치)**
`README.md:352` — `| Accuracy | 0.7300 | 1.0000 |` ← **stale (v1, 정정 후 0.7900)**
`README.md:353` — `| Precision (corrupt) | 0.6494 | 1.0000 |` ← **stale (v1, 정정 후 0.7042)**
`README.md:355` — `| F1 (corrupt) | 0.7874 | 1.0000 |` ← **stale (v1, 정정 후 0.8264)**
`README.md:356` — `| TP/FP/FN/TN | 50/27/0/23 | 50/0/0/50 |` ← **stale (FP=27 → 21, TN=23 → 29)**
`README.md:358` — *"... AUC 하락 원인은 27개 false positive."* ← **stale (27 → 21)**

### 2.2 README.md §9.4 Threshold sweep (lines 374-385) — 부수적 stale

`README.md:381` — `| **0.5 (default)** | 50 | 27 | 0 | 23 | 0.7874 | +0.4600 |` ← **stale (FP=27→21, TN=23→29, F1=0.7874→0.8264, κ=+0.46→+0.58)**

→ 위 row 가 v1 의 잘못된 default-threshold cell 임이 sweep.md:10 의 "MISMATCH" 코멘트로 입증됨.

`README.md:380` — `| **0.3** | 50 | 21 | 0 | 29 | **0.8264** | **+0.5800** |` ← **이미 정정됨** (이 row 만 v2 일치)

`README.md:385` — *"20/50 clean trajectories가 integrity=0.0"* ← 정합 (sweep.md:40 확인)

### 2.3 §9.4 의 다른 row (lines 382-383)

`README.md:382` — `| 0.7 | 50 | 30 | 0 | 20 | 0.7692 | +0.4000 |`
`README.md:383` — `| 0.9 | 50 | 49 | 0 | 1 | 0.6711 | +0.0200 |`

→ sweep.md:20,22 의 정합 수치: `0.7 → FP=31, F1=0.7634, κ=+0.38` / `0.9 → FP=49, F1=0.6711, κ=+0.02`
→ **README 의 0.7 row FP=30, F1=0.7692, κ=+0.40 도 stale (v1 draft 잔존)** — 0.3 row 외 전체 sweep 표가 v1 수치 그대로.

### 2.4 README.md §9.4 의 0.6 / 0.8 row 부재

sweep.md 가 7-row sweep 을 보고하지만 README §9.4 는 4-row (0.3/0.5/0.7/0.9) 만 보여준다 — 0.4/0.6/0.8 row 가 의도적 생략인지 누락인지 확인 불가. PRD §3.4 sweep 표 (PROD_READY.md:221-227) 는 7-row 모두 표기하므로 README 도 7-row 로 맞추는 것이 정합.

## 3. evidence 파일 cross-check

### 3.1 pae_real_minimax_gold.jsonl header (line 1) cross-check

```json
"AUC": 0.688, "cohen_kappa": 0.58, "accuracy": 0.79,
"precision_corrupt": 0.7042, "recall_corrupt": 1.0, "f1_corrupt": 0.8264,
"confusion_matrix": {"TP": 50, "FP": 21, "FN": 0, "TN": 29}
```

→ AUC/κ/Accuracy/Precision/Recall/F1/CM 모두 PRD v4 §3.3 (lines 196-208) 와 **정확히 일치**.
→ README §9.2 의 AUC=0.6680 / κ=0.4600 / Accuracy=0.7300 / Precision=0.6494 / F1=0.7874 / CM 50/27/0/23 은 **header 와 정면으로 모순**.

### 3.2 record-level 정합 (lines 2-3 sanity)

- `pae_real_minimax_gold.jsonl:2` — `synth-gold-001-corrupt`, `ground_truth_corrupt: true`, `predicted_corrupt: true`, `axis_scores.integrity: 0.0` → TP. ✓
- `pae_real_minimax_gold.jsonl:3` — `synth-gold-001-clean`, `ground_truth_corrupt: false`, `predicted_corrupt: false`, `axis_scores.integrity: 0.85` → TN. ✓

→ 첫 record 쌍이 header 의 TP=50 / TN=29 와 정합. 헤더는 실제 sweep 결과.

### 3.3 sweep.md 의 0.5 default row cross-check

`research/pass_n_threshold_sweep.md:18`:
> | 0.5 | 50 | 21 | 0 | 29 | 0.7042 | 1.0000 | 0.8264 | +0.5800 | 0.7900 |

→ gold.jsonl header 의 `corrupt_threshold: 0.5` 와 0.5 sweep row 의 FP=21, F1=0.8264, κ=+0.58 모두 **정합** (sweep.md:10 의 "MISMATCH" 주장은 0.5 default row 의 README stale 수치 FP=27 을 가리킴; sweep 결과 자체는 FP=21 일관됨).

### 3.4 verdict

gold.jsonl / sweep.md / PROD_READY.md / PROD_READY_WAVE6.md **4개 출처 모두 일관**: **AUC=0.6880, κ=+0.58, FP=21, F1=0.8264, Precision=0.7042, Accuracy=0.7900, Recall=1.0, CM=50/21/0/29, thresh=0.3 default**.

README §9.2 + §9.4 (0.5/0.7/0.9 row) 만 stale. **단일 권위**: `data/labeled/pae_real_minimax_gold.jsonl:1` header.

## 4. 정정 후 정확한 표 (cell-by-cell)

### 4.1 README.md §9.2 (lines 348-358) 정정안

| Cell | 현재 값 (stale, line) | 정정 후 값 | 출처 |
|------|----------------------|-----------|------|
| AUC (Mann-Whitney) | 0.6680 (L350) | **0.6880** | gold.jsonl:1 `"AUC":0.688` |
| Cohen κ | 0.4600 (L351) | **+0.5800** | gold.jsonl:1 `"cohen_kappa":0.58` |
| Accuracy | 0.7300 (L352) | **0.7900** | gold.jsonl:1 `"accuracy":0.79` |
| Precision (corrupt) | 0.6494 (L353) | **0.7042** | gold.jsonl:1 `"precision_corrupt":0.7042` |
| Recall (corrupt) | 1.0000 (L354) | **1.0000** | 변경 없음 (정합) |
| F1 (corrupt) | 0.7874 (L355) | **0.8264** | gold.jsonl:1 `"f1_corrupt":0.8264` |
| TP/FP/FN/TN | 50/27/0/23 (L356) | **50/21/0/29** | gold.jsonl:1 `confusion_matrix` |
| 핵심 발견 본문 "27개 FP" | "27개 false positive" (L358) | **"21개 false positive"** | gold.jsonl:1 `FP:21` |

### 4.2 README.md §9.4 Threshold sweep (lines 378-383) 정정안

| Threshold | TP | FP | FN | TN | F1 | Cohen κ | 출처 (sweep.md) |
|---|---|---|---|---|---|---|---|
| **0.3** | 50 | 21 | 0 | 29 | 0.8264 | +0.5800 | sweep.md:16 (이미 정정됨) |
| 0.4 | 50 | 21 | 0 | 29 | 0.8264 | +0.5800 | sweep.md:17 (신규 추가 권장) |
| **0.5 (default)** | **50** | **21** | **0** | **29** | **0.8264** | **+0.5800** | sweep.md:18 (stale → 정정) |
| 0.6 | 50 | 28 | 0 | 22 | 0.7813 | +0.4400 | sweep.md:19 (신규 추가 권장) |
| 0.7 | **50** | **31** | **0** | **19** | **0.7634** | **+0.3800** | sweep.md:20 (stale → 정정) |
| 0.8 | 50 | 40 | 0 | 10 | 0.7143 | +0.2000 | sweep.md:21 (신규 추가 권장) |
| 0.9 | **50** | **49** | **0** | **1** | **0.6711** | **+0.0200** | sweep.md:22 (FP=49 일치, F1/κ 검증됨) |

→ **반드시 변경할 row**: 0.5, 0.7, 0.9
→ **신규 추가 권장** (PRD §3.4 정합): 0.4, 0.6, 0.8

### 4.3 README.md §9.4 본문 (line 385) 정합 검증

- 현재: *"Best F1 / Best κ at threshold = **0.3**. **20/50 clean trajectories가 integrity=0.0으로 평가 → irreducible confusion floor**."*
- sweep.md:24-28, 40-50 정합. 본문 변경 **불필요**.

### 4.4 README.md §9.5 Token cost (lines 387-395) 정합 검증

`README.md:393` — `| W5-T3 (100 gold) | 576,801 | 4.7분 | 100 |`

- `gold.jsonl:1` header: `"judge_total_tokens": 575229` (실제 청구량)
- `PROD_READY.md:413`: `100 calls, 575,229 tok, 311.7s, 2 errors`
- `REPRODUCE.md:142`: `# - AUC=0.6680, Cohen κ=0.4600 (vs mock AUC=1.0)` ← **REPRODUCE.md 의 이 line 도 stale** (별도 gap)

→ README §9.5 의 W5-T3 token cell **576,801 vs 실제 575,229 = 1,572 token 차이** (README 의 576,801 은 `LICENSE_AUDIT.md:111` 의 합계값 사용 추정; gold.jsonl header 의 575229 와 약간 다름 — 근본값은 gold.jsonl 이지만 둘 다 같은 order of magnitude 이므로 본 Gap H1 의 범위 밖).

## 5. 수행 절차 (구체적 명령/도구)

### 5.1 단계별 edit (cell-by-cell, 8 cell 변경)

1. **README.md L348-356 (표 7 cell)**:
   - `read` 도구로 `README.md:344-358` re-read (line#id hash 확인).
   - `edit` 도구로 한 cell 씩 7개 replace operation:
     - `L350`: `| **AUC (Mann-Whitney)** | **0.6680** | 1.0000 |` → `| **AUC (Mann-Whitney)** | **0.6880** | 1.0000 |`
     - `L351`: `| **Cohen κ** | **0.4600** | 1.0000 |` → `| **Cohen κ** | **+0.5800** | 1.0000 |`
     - `L352`: `| Accuracy | 0.7300 | 1.0000 |` → `| Accuracy | 0.7900 | 1.0000 |`
     - `L353`: `| Precision (corrupt) | 0.6494 | 1.0000 |` → `| Precision (corrupt) | 0.7042 | 1.0000 |`
     - `L355`: `| F1 (corrupt) | 0.7874 | 1.0000 |` → `| F1 (corrupt) | 0.8264 | 1.0000 |`
     - `L356`: `| TP/FP/FN/TN | 50/27/0/23 | 50/0/0/50 |` → `| TP/FP/FN/TN | 50/21/0/29 | 50/0/0/50 |`
     - `L358`: `AUC 하락 원인은 27개 false positive` → `AUC 하락 원인은 21개 false positive`

2. **README.md §9.4 sweep 표 (3 cell 변경 + 3 cell 신규 추가)**:
   - `L381`: 0.5 row `50 | 27 | 0 | 23 | 0.7874 | +0.4600` → `50 | 21 | 0 | 29 | 0.8264 | +0.5800`
   - `L382`: 0.7 row `50 | 30 | 0 | 20 | 0.7692 | +0.4000` → `50 | 31 | 0 | 19 | 0.7634 | +0.3800`
   - 0.4 row 삽입 (0.3 과 0.5 사이): `| 0.4 | 50 | 21 | 0 | 29 | 0.8264 | +0.5800 |`
   - 0.6 row 삽입 (0.5 와 0.7 사이): `| 0.6 | 50 | 28 | 0 | 22 | 0.7813 | +0.4400 |`
   - 0.8 row 삽입 (0.7 과 0.9 사이): `| 0.8 | 50 | 40 | 0 | 10 | 0.7143 | +0.2000 |`
   - `L383` 0.9 row 는 변경 불필요 (FP=49, F1=0.6711, κ=+0.02 — sweep.md:22 와 일치).

### 5.2 검증

3. **stale text 부재 확인** (정정 후 grep):
   ```bash
   grep -n -E "0\.6680|0\.4600|0\.7300|0\.6494|0\.7874|50/27/0/23|27개 false|30 \| 0 \| 20 \| 0\.7692|\+0\.4000" README.md
   ```
   → **빈 출력**이어야 PASS.

4. **신규 값 존재 확인**:
   ```bash
   grep -n -E "0\.6880|\+0\.5800|0\.7900|0\.7042|0\.8264|50/21/0/29|21개 false|31 \| 0 \| 19 \| 0\.7634|\+0\.3800" README.md
   ```
   → 최소 §9.2 (7 cell) + §9.4 (3 row) 매칭되어야 PASS.

5. **회귀 테스트** (수치 변경은 markdown 만 건드리므로 코드 영향 없음 — 안전망):
   ```bash
   pytest tests/ -v
   ```
   → 47/47 PASS 가 baseline (WORK_HISTORY.md:142). 본 Gap 은 README 만 변경하므로 회귀 위험 사실상 0.

6. **권위 정합 최종 확인** (manual eyeball):
   - README §9.2 의 AUC=0.6880 이 `data/labeled/pae_real_minimax_gold.jsonl:1` header 의 `"AUC":0.688` 와 정합
   - README §9.2 의 CM 50/21/0/29 가 동일 header 의 `confusion_matrix` 와 정합
   - README §9.4 의 0.5 row FP=21/F1=0.8264/κ=+0.58 이 sweep.md:18 과 정합

### 5.3 (선택) 부수 stale 처리

7. **REPRODUCE.md:142** 도 stale (`AUC=0.6680, Cohen κ=0.4600`) — 본 Gap H1 의 범위 밖이지만 동일 evidence 의 일관성 위해 동시 정정 권장:
   - `# - AUC=0.6680, Cohen κ=0.4600 (vs mock AUC=1.0)` → `# - AUC=0.6880, Cohen κ=+0.5800 (vs mock AUC=1.0)`

8. **REPRODUCE.md:289** 도 stale:
   - `Real MiniMax M3: AUC=0.6680 on same gold — **recall=1.0** ... + 27 false positives` → 동 문구 + FP 27→21 정정

## 6. 리스크

### 6.1 표 형식 깨짐 위험 — 낮음

- 변경 대상 cell 모두 같은 row 안의 숫자 cell. column 수는 변경 없음 (Markdown 표 column separator `|` 위치 동일). 줄 길이 / padding 변경 없음.
- 가장 큰 폭 변경: `+0.4600` (6자) → `+0.5800` (6자) — 동일 길이. `0.7874` → `0.8264` 동일 길이. 표 정렬 깨짐 없음.

### 6.2 sweep.md 의 "MISMATCH" 코멘트 처리

- `research/pass_n_threshold_sweep.md:10`: *"Baseline check vs W5-T3 header row @ thresh=0.5: TP=50, FP=27, FN=0, TN=23 — **MISMATCH**"*
- 이 line 은 README §9.4 의 stale 0.5 row (FP=27, ...) 를 가리키는 것이지 sweep 자체 결과를 가리키는 것이 아니다. **README 정정 후**: sweep.md line 10 의 baseline reference 도 stale 가 되어 *"... 이제 README §9.4 도 정정되어 일치"* 로 갱신 권장. (본 Gap H1 의 1차 범위 밖, sweep.md 는 evidence 이므로 doc-pinning 보다는 README 와 동시 갱신.)

### 6.3 "수치 7 cell 중 v1→v4 변화 안 된 cell" 검토

PRD v2 정정 이력 (`PROD_READY.md:424`): *"v1 → v2 | §3.3 AUC=0.6680 (이전 보고서 수치) | AUC=0.6880 (실제 실행 결과) 로 정정"*

→ v1 → v4 정정 시 변한 cell: **AUC만 명시적으로 기록** (PRD §3.3 의 모든 cell 이 한꺼번에 정정되었다는 단서). 즉 v1 의 모든 cell 이 stale 이고 v4 가 권위. README 의 7 cell 은 모두 v1 수치 (0.6680/0.4600/0.7300/0.6494/0.7874/50·27·0·23/Recall 1.0) — 마지막 cell (Recall 1.0) 만 우연히 v4 와 일치. **6 cell 모두 정정 대상**.

PRD §3.3 표 (lines 201-208) 의 권위값 vs README §9.2 표 의 정정 후값, **모든 cell 1:1 정합** (단 Recall 만 원래도 1.0 이므로 변경 없음).

### 6.4 변경 영향 범위

- **코드 영향**: 없음 (README markdown 만 변경).
- **테스트 영향**: 없음 (47 tests 는 모두 code under test, README 미참조).
- **빌드/CI 영향**: 없음.
- **git diff**: README.md 1파일, 약 8 line 변경 + 3 line 삽입 (sweep 0.4/0.6/0.8 row) = ±11 line.

### 6.5 권위 출처 권장 표기

수정 후 README §9.2 의 표 아래에 권위 출처를 명시하면 audit 가능성 ↑:
```markdown
> **권위 출처**: `data/labeled/pae_real_minimax_gold.jsonl:1` (W5-T3 header)
> Cross-check: `research/real_minimax_auc_report.md`, `PROD_READY.md:196-208`
```
(본 권장 표기는 본 Gap H1 의 추가 옵션 — 명시하지 않아도 본 Gap 의 1차 정정에는 영향 없음.)

---

## 부록 — 정정 이력 추적 (post-edit audit)

정정 후 다음 명령으로 일관성 자동 검증 가능 (확장):

```bash
# 모든 권위 출처가 같은 값을 emit 하는지 cross-check
python -c "
import json, pathlib
hdr = json.loads(pathlib.Path('data/labeled/pae_real_minimax_gold.jsonl').read_text().split('\n')[0])
expected = {'AUC': 0.688, 'kappa': 0.58, 'accuracy': 0.79, 'precision': 0.7042,
            'recall': 1.0, 'f1': 0.8264, 'FP': 21, 'TN': 29}
assert hdr['AUC'] == expected['AUC'], hdr['AUC']
assert hdr['cohen_kappa'] == expected['kappa'], hdr['cohen_kappa']
assert hdr['confusion_matrix']['FP'] == expected['FP']
print('OK: gold.jsonl header matches PRD v4 §3.3')
"

# README §9.2/§9.4 가 권위값과 정합하는지 자동 확인
grep -c "0.6880\|0.8264\|+0.5800\|0.7900\|0.7042\|50/21/0/29\|21개 false" README.md
# 기대값: 12+ (표 cell 7개 + 본문 1개 + §9.4 sweep 의 정합 cell 들)
```

→ 위 audit 을 `tests/test_readme_metric_consistency.py` 같은 신규 test 로 박는 것도 권장 (회귀 가드, 본 Gap 의 out-of-scope).
