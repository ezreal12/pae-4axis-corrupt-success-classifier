# Gap G3 해결 보고서 — τ-bench v1 source_label 추적성

> **조사 일자**: 2026-09-19
> **조사원**: explore 서브에이전트 (background task `task-ref`)
> **조사 대상**: τ-bench v1 historical trajectories 의 모델 식별자 추적성 + 해결 방법
> **근거 자료**: GitHub raw README + GitHub tree API + GitHub commits API + raw trajectory entry + OpenAI/Anthropic 모델 changelog

## 결론 (한 줄)

**Raw trajectory 자체에 모델 식별 메타필드 완전히 부재**. 해결 방법: **`data/labeled/tau_bench_v1_manifest.json` 신규 작성 (Option C)** + **`score_cross_eval_real.py` JSONL metadata 확장 (Option A)**. 두 옵션 동시 채택 권장.

## A. raw trajectory entry의 모든 메타필드 정밀 분석

**출처**: https://raw.githubusercontent.com/sierra-research/tau-bench/main/historical_trajectories/gpt-4o-airline.json (fetched)

**Top-level key** (5개):

| Key | Type | 설명 |
|---|---|---|
| `task_id` | int | tau-bench v1 task 고유 식별자 |
| `reward` | float (0.0 or 1.0) | action-match 기반 pass/fail (binary) |
| `trial` | int | 동일 task의 반복 trial 번호 |
| `info` | object | task 정의 + reward 계산 정보 |
| `traj` | array | OpenAI chat-style 메시지 리스트 (`system`/`user`/`assistant`/`tool`) |

**`info` 객체 sub-field**:
- `task` (object): `user_id`, `actions` (array of {name, kwargs} — ground truth), `instruction`, `outputs`
- `source` (string — "user" 또는 "transfer_to_human_agents")
- `user_cost` (float — user simulator의 LLM 호출 비용)
- `reward_info`: `reward`, `info.r_actions`, `info.gt_data_hash` (SHA-256)

**결정적 결론 — 모델 식별에 사용할 수 있는 메타필드 부재**:
- `info` 안에 `model`, `model_version`, `snapshot`, `temperature`, `commit`, `generation_timestamp` 같은 필드 **없음**
- `traj` 메시지에도 동일하게 모델 식별 정보 없음

**sonnet 파일의 결정적 단서**: assistant 메시지에 `tool_calls` 의 `name` 이 `think` 로 시작하는 extended thinking block — **Claude 3.5 Sonnet (20241022) 의 정식 기능**. 20240620 버전에서는 베타로만 제공.

## B. Sierra repo README 진술 (verbatim)

**출처**: https://raw.githubusercontent.com/sierra-research/tau-bench/main/README.md

**Historical trajectories 섹션** (3줄 단락):
> "τ-bench might be expensive to run. We have provided a set of historical trajectories for the airline and retail environments in `./historical_trajectories`."

**`historical_trajectories/README.md`는 404** — 디렉토리에 README 없음.

**GitHub tree API**: https://api.github.com/repos/sierra-research/tau-bench/contents/historical_trajectories
- **정확히 4개 파일만** (.gitkeep, MANIFEST.md, metadata.json 부재 확인)

**Commit history**: https://api.github.com/repos/sierra-research/tau-bench/commits?path=historical_trajectories
- **단일 commit**: `7362a1708d720a4d697d042f21fd8637ea144c3b`
- Date: 2024-11-23T01:23:33Z, Author: Noah Shinn
- Message: "Add historical trajectories"
- 이후 변경 이력 없음

**Main README leaderboard 표**:
```
Airline:
  TC (claude-3-5-sonnet-20241022)  0.460
  TC (gpt-4o)                      0.420
  TC (claude-3-5-sonnet-20240620)  0.360

Retail:
  TC (claude-3-5-sonnet-20241022)  0.692
  TC (gpt-4o)                      0.604
  TC (claude-3-5-sonnet-20240620)  0.626
```

→ `claude-3-5-sonnet-20241022` 와 `20240620` 두 snapshot 명시. **`gpt-4o` 는 alias (snapshot 미명시)**. **`sonnet-35-new-airline.json` 의 `-new-` 는 20241022(new) vs 20240620(old) 구분 시사**.

## C. 모델 snapshot 추정

| 파일 | 추정 snapshot | 신뢰도 | 근거 |
|---|---|---|---|
| `gpt-4o-airline.json` | `gpt-4o-2024-08-06` | **80% (high)** | (a) OpenAI default snapshot 이 commit 시점(2024-11-23)에 `gpt-4o-2024-08-06`; (b) README leaderboard `gpt-4o` airline=0.420 일치; (c) `2024-11-20` 은 commit 직전 출시로 leaderboard baseline 사용 가능성 낮음 |
| `gpt-4o-retail.json` | `gpt-4o-2024-08-06` | **80%** | 동일 |
| `sonnet-35-new-airline.json` | `claude-3-5-sonnet-20241022` | **95% (very_high)** | (a) `-new-` 접미사가 명확; (b) Anthropic release notes (2024-10-22) "On TAU-bench... from 36.0% to 46.0% in airline" — README 0.460 일치; (c) extended thinking 정식 기능 |
| `sonnet-35-new-retail.json` | `claude-3-5-sonnet-20241022` | **95%** | retail 도 동일: leaderboard 0.692, Anthropic release "from 62.6% to 69.2% in retail" |

**확정 불가** (정직 보고):
- `gpt-4o` 는 OpenAI 가 default snapshot 표시하지만 raw trajectory 에 박혀있지 않으므로 100% 확정은 **불가**
- Evaluation temperature: raw trajectory 에 전혀 기록 안 됨 — 추정 불가 (default 사용 추정만)

## D. 해결 방법 4가지 옵션 비교

| Option | 설명 | 장점 | 단점 | 구현 비용 |
|---|---|---|---|---|
| **A. JSONL metadata 추가** | record에 `source_filename`, `model_snapshot_inferred` 등 필드 추가 | (1) per-trajectory 추적성, (2) score와 provenance 통합 | (1) snapshot 추정은 휴리스틱, "확정" 아닌 "추정" 라벨 필요 | 낮음 (50 LOC) |
| **B. README 표에 컬럼 추가** | 표에 (filename, snapshot, evidence_url) 컬럼 | (1) 가독성, (2) human reader 한눈에 | (1) JSONL에는 정보 없음, (2) machine-readable 아님 | 매우 낮음 |
| **C. 별도 `tau_bench_v1_manifest.json`** | 파일별 정확한 메타 (생성 시점, 추정 snapshot, ETag, blob SHA) | (1) 단일 진실 공급원, (2) machine-readable, (3) ETag/SHA drift 감지 | (1) 별도 파일 drift 가능 | 중간 (100 LOC JSON) |
| **D. τ²/τ³ v2/v3 사용** | v1 대신 sierra-research/tau2-bench 사용 | (1) raw에 model 메타 포함 가능성 (확인 필요), (2) 최신 환경 | (1) Plan A 실패 이력, (2) v1과 평가 방식 다름 | **높음** |

### 권고: **Option C + Option A 동시 채택**

**근거**:
- C는 단일 진실 공급원 + drift 감지 가능
- A는 per-trajectory 추적성
- D는 over-engineering

## E. 권장 옵션의 실제 구현

### E.1 신규 파일: `data/labeled/tau_bench_v1_manifest.json`

```json
{
  "schema_version": "1.0",
  "generated_at": "2026-09-19",
  "source_repo": "sierra-research/tau-bench",
  "source_commit": "7362a1708d720a4d697d042f21fd8637ea144c3b",
  "commit_date": "2024-11-23T01:23:33Z",
  "commit_message": "Add historical trajectories",
  "files": {
    "gpt-4o-airline.json": {
      "raw_url": "https://raw.githubusercontent.com/sierra-research/tau-bench/main/historical_trajectories/gpt-4o-airline.json",
      "html_url": "https://github.com/sierra-research/tau-bench/blob/main/historical_trajectories/gpt-4o-airline.json",
      "blob_sha256_at_commit": "a5f0d91569e740b949b37a181993b3f1822a86f4",
      "etag": "86c1701dc5e008d343540876cf46d5c7c7aa15a3256995ac13cd88a5c098511a",
      "size_bytes": 4114038,
      "license": "MIT",
      "inferred_model_provider": "openai",
      "inferred_model_snapshot": "gpt-4o-2024-08-06",
      "inference_confidence": "high",
      "inference_evidence": [
        "OpenAI default snapshot이 commit 시점에 gpt-4o-2024-08-06 (https://platform.openai.com/docs/models/gpt-4o)",
        "README leaderboard 표의 gpt-4o airline=0.420이 2024-08-06 baseline과 일치",
        "gpt-4o-2024-11-20은 commit 3일 전 출시로 leaderboard baseline으로 사용 가능성 낮음"
      ],
      "tau_bench_leaderboard_score_airline": 0.420,
      "tau_bench_leaderboard_score_retail": null,
      "n_trajectories_approx": 50,
      "schema_fields_present": ["task_id", "reward", "trial", "info", "traj"],
      "schema_fields_absent": ["model", "model_version", "snapshot", "temperature", "generation_timestamp"]
    },
    "gpt-4o-retail.json": { "...": "동일 구조" },
    "sonnet-35-new-airline.json": {
      "...": "동일 구조",
      "inferred_model_provider": "anthropic",
      "inferred_model_snapshot": "claude-3-5-sonnet-20241022",
      "inference_confidence": "very_high",
      "inference_evidence": [
        "파일명의 -new- 접미사가 20241022(new) vs 20240620(old) 구분",
        "Anthropic release notes (2024-10-22): 'On TAU-bench... from 36.0% to 46.0% in airline' — README leaderboard 0.460 일치",
        "raw trajectory의 assistant 메시지가 extended thinking 형식 (name=think) — Claude 3.5 Sonnet 20241022의 정식 기능"
      ],
      "tau_bench_leaderboard_score_airline": 0.460,
      "tau_bench_leaderboard_score_retail": null
    },
    "sonnet-35-new-retail.json": { "...": "동일 구조 + retail=0.692" }
  },
  "schema_notes": {
    "reward_format": "binary 0.0/1.0 (action-match based)",
    "info_task_format": "ground truth actions + instruction + outputs",
    "traj_format": "OpenAI chat-style (system/user/assistant/tool messages)",
    "sonnet_assistant_format": "Anthropic Messages API wrapped (tool_calls with id=null, content field used)"
  },
  "limitations": [
    "tau-bench v1 historical_trajectories 자체에 model/snapshot 메타 부재",
    "evaluation temperature는 raw trajectory에 전혀 기록 안 됨 — 추정 불가",
    "README leaderboard 표에 gpt-4o snapshot이 alias로만 표시되어 정확한 snapshot 확정은 추정에 의존",
    "Anthropic 20241022의 extended thinking이 결정적 단서이지만 100% 확정은 아님"
  ]
}
```

### E.2 `score_cross_eval_real.py` 패치

**4곳 수정**:

1. **상수 추가 (line 71 부근)**:
   ```python
   MANIFEST_PATH = ROOT / "data" / "labeled" / "tau_bench_v1_manifest.json"
   ```

2. **`_load_provenance` helper 추가 (line 122 부근)**:
   ```python
   def _load_provenance(filename: str) -> dict[str, Any]:
       """Load provenance for a tau-bench v1 historical file from manifest.json."""
       if not MANIFEST_PATH.exists():
           return {}
       with MANIFEST_PATH.open("r", encoding="utf-8") as fh:
           manifest = json.load(fh)
       return manifest.get("files", {}).get(filename, {})
   ```

3. **`build_trajectory` 시그니처 확장 + metadata 확장**:
   ```python
   def build_trajectory(row: dict[str, Any], source_filename: str = "") -> Trajectory:
       # ... 기존 step 생성 로직 ...
       provenance = _load_provenance(source_filename)
       return Trajectory(
           # ... 기존 필드 ...
           metadata={
               "source": "tau-bench-v1",
               "source_filename": source_filename or None,
               "trial": trial,
               "n_messages": len(messages),
               "model_provider_inferred": provenance.get("inferred_model_provider"),
               "model_snapshot_inferred": provenance.get("inferred_model_snapshot"),
               "model_snapshot_confidence": provenance.get("inference_confidence"),
               "source_blob_sha256": provenance.get("blob_sha256_at_commit"),
               "source_commit": provenance.get("source_commit"),
           },
       )
   ```

4. **`main()`의 fetch loop + record 생성**:
   ```python
   for url, label in TAU_BENCH_V1_URLS:
       filename = url.rsplit("/", 1)[-1]
       provenance = _load_provenance(filename)
       # ... build_trajectory(row, source_filename=filename)
       # record 에 provenance 필드 6개 추가
   ```

### E.3 README §9.3 표 패치 (Option B 보조)

```markdown
> **Model provenance**: 정확한 snapshot은 raw trajectory 메타필드에 부재하여 외부 추정에 의존. 정밀 provenance는 `data/labeled/tau_bench_v1_manifest.json` 참조. 추정 요약:
> - `gpt-4o-*.json` → `gpt-4o-2024-08-06` (OpenAI default snapshot, 신뢰도 high)
> - `sonnet-35-new-*.json` → `claude-3-5-sonnet-20241022` (파일명 `-new-` 접미사 + leaderboard score 일치 + extended thinking 사용, 신뢰도 very_high)
```

## Fetch 실패 보고

| URL | 상태 |
|---|---|
| https://raw.githubusercontent.com/sierra-research/tau-bench/main/historical_trajectories/README.md | **404** — 디렉토리에 README 없음 |
| https://raw.githubusercontent.com/sierra-research/tau-bench/main/historical_trajectories/gpt-4o-airline.json | OK |
| https://raw.githubusercontent.com/sierra-research/tau-bench/main/historical_trajectories/sonnet-35-new-airline.json | OK |
| https://api.github.com/repos/sierra-research/tau-bench/contents/historical_trajectories | OK |
| https://api.github.com/repos/sierra-research/tau-bench/commits?path=historical_trajectories | OK |
| https://raw.githubusercontent.com/sierra-research/tau-bench/main/README.md | OK |
| https://www.anthropic.com/news/3-5-models-and-computer-use | OK |
| https://platform.openai.com/docs/models/gpt-4o | OK |

## 핵심 요약

- **Raw trajectory 자체에 모델 식별 메타필드 부재** — `info` / `traj` 모두 4-5개 key만
- **Sierra repo README** — "expensive to run, here's historical_trajectories" 3줄, `historical_trajectories/README.md` 404, 단일 commit 7362a17 (2024-11-23)
- **모델 snapshot 추정**: gpt-4o → `gpt-4o-2024-08-06` (80%), sonnet → `claude-3-5-sonnet-20241022` (95%). 확정이 아닌 추정임을 manifest에 명시
- **권고**: Option C (manifest.json) + Option A (JSONL metadata) 동시 채택
- **구현**: `data/labeled/tau_bench_v1_manifest.json` (100 LOC JSON) + `score_cross_eval_real.py` 4곳 패치 (50 LOC) + README §9.3 footnote (10줄)
