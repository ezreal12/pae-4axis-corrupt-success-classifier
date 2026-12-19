# Gap G2 해결 보고서 — τ²-bench PyPI canonical name

> **조사 일자**: 2026-09-19
> **조사원**: explore 서브에이전트 (background task `task-ref`)
> **조사 대상**: τ²-bench / tau-bench 패키지의 정확한 PyPI canonical name + 우리 README §1 의 `pip install tau2-bench` 검증
> **근거 자료**: PyPI search / GitHub raw README / 우리 코드 grep

## 결론 (한 줄)

**우리 README §1 의 `pip install tau2-bench` 는 잘못된 명령**. PyPI 에 `tau2-bench` 패키지 부재. **올바른 명령은 `git clone` + `uv sync` (τ²-bench) 또는 `git clone` + `pip install -e .` (τ-bench v1)**. 우리 코드는 tau-bench 계열을 **import 하지 않음** — `urllib.request` 로 GitHub raw URL 에서 직접 JSON fetch 만.

## A. PyPI 검색 결과

| 후보 패키지명 | PyPI 상태 | 정체 | canonical? |
|---|---|---|---|
| **`tau2`** | 존재 (latest 2.4.0, 2026-08-21) | **Chilton Group 의 자기 이완 시뮬레이션 패키지** (magnetic relaxation rates). homepage: gitlab.com/chilton-group/tau2 | **NO** — 이름 충돌. 다른 프로젝트 |
| `tau2-bench` | **404** (`pypi.org/simple/tau2-bench/` 404) | — | **존재하지 않음** |
| `tau-bench` | **404** (`pypi.org/simple/tau-bench/` 404) | — | **존재하지 않음** |
| `tau-bench-v1` | **404** | — | **존재하지 않음** |

**증거**:
- PEP 503 simple index 404 (`/simple/<name>/` 직접 fetch)
- `pip show tau2-bench` 로컬 실행도 `WARNING: Package(s) not found`

## B. sierra-research/tau2-bench README 권장 install command (verbatim)

**출처**: https://raw.githubusercontent.com/sierra-research/tau2-bench/main/README.md

```bash
git clone https://github.com/sierra-research/tau2-bench
cd tau2-bench
uv sync                        # core only (text-mode: airline, retail, telecom, mock)
uv sync --extra voice          # + voice/audio-native
uv sync --extra knowledge      # + banking_knowledge domain
uv sync --extra gym            # + gymnasium RL interface
uv sync --all-extras           # everything
```

**중요 노트**: "Installation now uses `uv` instead of `pip install -e .`" — v1.0.0+ 권장. **PyPI 배포는 명시되지 않음**.

## C. sierra-research/tau-bench README 권장 install command (verbatim)

**출처**: https://raw.githubusercontent.com/sierra-research/tau-bench/main/README.md

```bash
git clone https://github.com/sierra-research/tau-bench && cd ./tau-bench
pip install -e .
```

**중요 노트**: README 상단 *"⚠️ WARNING: The tasks in this repo are not updated. ... Please use τ³-bench (https://github.com/sierra-research/tau2-bench) for the latest fixed tasks"* 명시 — v1 repo deprecated.

## D. 우리 코드 import 메커니즘 분석

`grep -E "from tau2|from tau-bench|from tau_bench"` 결과: **매치 0건**.

| Layer | 메커니즘 | 증거 |
|---|---|---|
| **classifier / adapter** | Inspect AI + adarubric 만 import. tau-bench 계열 무관 | `adapters/inspect_ai_4axis_classifier.py:55` (`from inspect_ai.scorer import ...`), `:149,316` (`from adarubric...`) |
| **MiniMax judge 클라이언트** | `requests` 라이브러리만 사용, tau 무관 | `adapters/minimax_llm_client.py:36-42` (`import json, logging, os, time; from typing import Any; import requests`) |
| **Cross-eval (W5-T5)** — 유일한 tau-bench 의존 | **`urllib.request` 로 GitHub raw URL 에서 JSON 직접 fetch** | `scripts/score_cross_eval_real.py:29` (`import urllib.request`), `:52-69` (`TAU_BENCH_V1_URLS` 리스트가 `https://raw.githubusercontent.com/sierra-research/tau-bench/main/historical_trajectories/*.json` 4개), `:78-81` (`urllib.request.urlopen(url, timeout=30)`) |

**결론**: 우리 코드에서 install 이 필요한 것은 **오직 `inspect-ai` + `adarubric`** 이지 tau-bench 자체가 아니다. §1 의 `pip install tau2-bench` 라인은 **D1-F dry-run 타이밍 측정용 일회성 install 기록**이며 실제 코드 경로상 필수 dep 이 아님.

## E. README §1 정정안

### 기존 (line 91-94):
```
- **τ²-bench** (실제 trajectory가 필요한 경우에만; Plan C mock 경로에서는 불필요):
  ```bash
  pip install tau2-bench
  ```
```

### 정정안 (안 #1 — PyPI 미배포 사실 명시):
```
- **τ²-bench** (실제 trajectory 자체가 필요한 경우에만; Plan C mock 경로에서는 불필요):
  ```bash
  # PyPI에 미배포 (2026-09-19 확인, pypi.org/simple/tau2-bench/ 404).
  # 같은 이름의 tau2 패키지 (Chilton Group의 magnetic relaxation 시뮬레이터) 와 충돌.
  # 따라서 source install 만 가능:
  git clone https://github.com/sierra-research/tau2-bench
  cd tau2-bench
  uv sync                        # core (airline, retail, telecom, mock)
  # uv sync --extra knowledge    # banking_knowledge 도메인 필요 시
  ```
```

### 정정안 (안 #2 — 코드 import 무관 사실 강조):
```
- **τ²-bench는 코드상 import 하지 않음** — `pip install` 자체가 불필요.
  Wave 5 cross-eval (`scripts/score_cross_eval_real.py`) 은 τ-bench v1 의
  `historical_trajectories/*.json` 을 `urllib.request` 로 GitHub raw URL 에서
  직접 fetch 하므로 (§9.3), package install 없이 동작.
  자체 trajectory 실행이 필요한 경우에만:
  ```bash
  git clone https://github.com/sierra-research/tau2-bench
  cd tau2-bench && uv sync
  ```
```

### 권장: 안 #2 (코드 import 무관 사실 강조) — §1 + §6 caveats 동시 정정

## F. v1 vs v2/v3 비교

| 차원 | τ-bench v1 (`sierra-research/tau-bench`) | τ²/τ³-bench (`sierra-research/tau2-bench`) |
|---|---|---|
| README 상태 | ⚠️ deprecated 노트 | ✅ current |
| Schema | `traj` 필드 (OpenAI chat-style) | τ²-bench 가 다른 schema |
| Trajectory 출처 | `historical_trajectories/*.json` 4 파일 — **우리가 사용 중** | uv sync 후 `tau2 run` 으로 자체 생성 |
| 우리 data/raw/ 의 stub trajectory | `tau3_airline_30` — v3 schema 시사 | τ³-bench 와 동일 schema 가정 |

**결론**: 우리 cross-eval 은 **v1 만 사용 중** (W5-T5). v2/v3 schema 의 trajectory 는 τ²-bench 패키지 install 후 자체 생성해야 함.

## Fetch 실패 보고

- PyPI 검색/개별 페이지 5건: Cloudflare challenge 응답 → 직접 HTML 파싱 불가. 그러나 PEP 503 simple index 의 404 응답은 JavaScript 불필요 결정적 evidence 이므로 결론 신뢰 가능.
- GitHub raw README 2건 (τ2-bench, τ-bench): **성공**
- `pip show tau2-bench` 로컬 실행: **WARNING: Package(s) not found**

## 핵심 요약

- 우리 README §1 의 `pip install tau2-bench` 는 **잘못** (PyPI 부재)
- 실제 install 은 `git clone` + `uv sync` (τ²) 또는 `git clone` + `pip install -e .` (τ v1)
- 우리 코드는 tau-bench 계열을 import 하지 않음 — install 자체가 필수가 아님 (W5-T5 는 urllib.request 로 raw JSON fetch)
- **권장**: README §1 + §6 caveats 동시 정정
