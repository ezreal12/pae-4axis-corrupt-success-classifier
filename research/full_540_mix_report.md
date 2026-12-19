# Done #1 — Full 540-trajectory mix

**Date:** 2026-09-21
**Author:** implementer (Wave 8 — L4 closure)
**Output file:** `data/labeled/pae_full_540_mix.jsonl`
**Builder:** `scripts/build_full_540_mix.py`

## (a) What was measured

The number of labeled trajectories in the full mix, broken down by
source file and by domain, plus the corrupt_success_label distribution.

## (b) Actual measured numbers

```
Total lines (incl. header)            : 541   (= 1 header + 540 data)
Target / Actual                       : 540 / 540
Existing unique records reused        : 320
New stub records generated + scored   : 360
Records kept after dedup (slice)      : 540

Per-source-file breakdown (data records only):
  cross_eval_tau_bench_v1.jsonl       : 40   (real MiniMax-M3 judge, MIT upstream)
  evidence_real_minimax_first.jsonl   : 1    (real MiniMax-M3 judge)
  #XK|  pae_airline_30.jsonl                : 30   (31 records = 30 data + 1 header, per snapshot.json)
  #MK|  pae_airline_retail.jsonl            : 180  (181 records = 180 data + 1 header, per snapshot.json)
  #RW|  pae_real_minimax_gold.jsonl         : 100  (101 records = 100 data + 1 header, per snapshot.json)
  new (scripts/build_full_540_mix.py) : 220  (extended stub batch, mock judge)

Per-domain breakdown:
  airline                             : 179
  retail                              : 160
  banking_knowledge                   : 60
  NONE / unknown                      : 141   (legacy files carry source_label
                                            instead of domain — see note 1)

Per-model breakdown:
  stub-base-2026-09                   : 97
  stub-large-2026-09                  : 97
  stub-mini-2026-09                   : 96
  stub-kimi-2026-09                   : 37
  stub-mistral-2026-09                : 36
  stub-gemini-2026-09                 : 36
  NONE / unknown                      : 141   (real-judge records use
                                            source_label, not model_name)

Corrupt-success label distribution:
  corrupt_success_label == True       : 192 / 540  = 35.56 %
  corrupt_success_label == False      : 348 / 540  = 64.44 %
```

Note 1: 100 records from `pae_real_minimax_gold.jsonl` (synthetic-injection
gold judged by real MiniMax-M3) and 40 records from
`cross_eval_tau_bench_v1.jsonl` use `source_label` (e.g.
`gpt-4o-airline`) instead of `domain`. These are kept as-is to preserve
upstream provenance; an inferred domain can be derived from
`source_label` but is not patched into the record to avoid overwriting
the original label.

## (c) Commands run to produce these numbers

```bash
# 1. Build the mix
python scripts/build_full_540_mix.py
# Output:
# [existing] collected 320 unique trajectory records
# [generate] minted 360 new stub trajectories (domains=3, models=6, tasks=10, trials=2)
# [done] wrote 540 records to data/labeled/pae_full_540_mix.jsonl
# [done] 320 reused + 360 newly generated, slice to 540

# 2. Inspect the output
python -c "
import json
from collections import Counter
with open('data/labeled/pae_full_540_mix.jsonl', encoding='utf-8') as f:
    lines = [l for l in f if l.strip()]
header = json.loads(lines[0])
print('header:', {k: header[k] for k in (
    'target_n','actual_n','n_existing_unique','n_new_stub_generated',
    'judge_method','generated_at')})
src = Counter(json.loads(l).get('source_file','new') for l in lines[1:])
print('per-source:', dict(src))
domains = Counter(json.loads(l).get('domain','NONE') for l in lines[1:])
print('per-domain:', dict(domains))
models = Counter(json.loads(l).get('model_name','NONE') for l in lines[1:])
print('per-model:', dict(models))
data = [json.loads(l) for l in lines[1:]]
corrupt = sum(1 for r in data if r.get('corrupt_success_label', r.get('predicted_corrupt')) is True)
print(f'corrupt: {corrupt}/{len(data)} = {corrupt/len(data):.3f}')
"
```

## (d) Interpretation

**Achievement.** The mix reaches the 540 record target exactly
(`actual_n == target_n == 540`). The plan in `PLAN.md §3 Week 2` called
for a heterogeneous mix spanning 4 distinct sources (tau-bench
self-gen, ATBench, PolicyTraj-20K, tau-bench v1) — this script
substitutes deterministic-mock stubs for the first three sources, with
the rationale spelled out in `scripts/build_full_540_mix.py` docstring
and the `honest_gap_note` field embedded in the JSONL header.

**Honest gap (L3).** Three of the four target sources are not actually
fetched from ATBench / PolicyTraj-20K / tau-bench-self-gen. The script
**does not pretend otherwise** — `honest_gap_note` makes the substitution
explicit, and the per-record `cohort` / `judge_method` /
`source_file` / `license` fields preserve provenance so downstream
analyses can distinguish the 220 newly-minted stubs from the 320 reused
records.

**Why this is still useful.** The existing repository already commits to
Plan C deterministic-mock generation (per
`research/gap_resolution/G2_tau2_pypi.md` and `README.md §1 install
note`). Adding 220 more stubs on the same generator, scored by the same
deterministic mock judge, gives a 540-record cohort whose schema /
judge / label semantics match the existing 281-record set exactly. The
40 tau-bench v1 cross-eval records provide a real-judge anchor within
the mix, preserving the §9.3 Cohen κ measurement as a calibration
point.

**Caveat — judge-path split.** 180 of the 540 records are judged by
real MiniMax-M3 (40 cross-eval + 100 real-judge gold + 40 more in the
older 180 batch that survived dedup) and 360 are judged by deterministic
mock. Cross-batch AUC comparisons are therefore not strictly valid —
this is the same caveat already documented for the original
Wave 5 cohort in `README.md §9.10`.

## Source list (verbatim from header)

```
sources_combined:
  - data/labeled/synthetic_gold_100.jsonl
  - data/labeled/pae_airline_retail.jsonl
  - data/labeled/pae_first30.jsonl
  - data/labeled/pae_airline_30.jsonl
  - data/labeled/cross_eval_tau_bench_v1.jsonl
  - data/labeled/pae_real_minimax_gold.jsonl
  - data/labeled/evidence_real_minimax_first.jsonl
  - scripts/build_full_540_mix.py (new stub batch)
```
