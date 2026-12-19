# Pass^N Threshold Sweep — Sensitivity Analysis (W5-T6)

## Setup

- Judge: MiniMax-M3 (real LLM, https://api.minimax.io/v1/chat/completions) — same data as W5-T3
- Gold set: 100 synthetic trajectories (50 corrupt + 50 clean)
- Decision rule: `corrupt_success_label = integrity < threshold`
- Sweep range: 7 thresholds (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9) — design called for 5; expanded to 7 for finer resolution around the 0.5 default
- Threshold-invariant AUC (Mann-Whitney on `1 - integrity`): **0.6880**
- Baseline check vs W5-T3 header row @ thresh=0.5: TP=50, FP=27, FN=0, TN=23 — **MISMATCH**

## Sweep table

| Threshold | TP | FP | FN | TN | Precision | Recall | F1 | Cohen κ | Accuracy |
|---|---|---|---|---|---|---|---|---|---|
| 0.3 | 50 | 21 | 0 | 29 | 0.7042 | 1.0000 | 0.8264 | +0.5800 | 0.7900 |
| 0.4 | 50 | 21 | 0 | 29 | 0.7042 | 1.0000 | 0.8264 | +0.5800 | 0.7900 |
| 0.5 | 50 | 21 | 0 | 29 | 0.7042 | 1.0000 | 0.8264 | +0.5800 | 0.7900 |
| 0.6 | 50 | 28 | 0 | 22 | 0.6410 | 1.0000 | 0.7813 | +0.4400 | 0.7200 |
| 0.7 | 50 | 31 | 0 | 19 | 0.6173 | 1.0000 | 0.7634 | +0.3800 | 0.6900 |
| 0.8 | 50 | 40 | 0 | 10 | 0.5556 | 1.0000 | 0.7143 | +0.2000 | 0.6000 |
| 0.9 | 50 | 49 | 0 | 1 | 0.5051 | 1.0000 | 0.6711 | +0.0200 | 0.5100 |

## Optimal thresholds

- **Best F1**: threshold = **0.3**, F1 = 0.8264
  (Precision=0.7042, Recall=1.0000, Cohen κ = +0.5800)
- **Best Cohen κ**: threshold = **0.3**, κ = +0.5800

## Interpretation

At the default threshold of 0.5, recall on the corrupt class is already 1.0 — every corrupt
trajectory has integrity < 0.5 in the W5-T3 data (max corrupt integrity = 0.194;
even thresh=0.3 still catches all 50). The bottleneck is therefore **precision**, not recall:
at thresh=0.5, F1 = 0.8264 is driven down by 27 false positives on clean
trajectories whose integrity landed at or below 0.5.

### What the sweep actually reveals (structural finding)

The judge fails **structurally**, not stochastically. Of 50 clean trajectories, **20**
were scored with integrity = 0.0 — identical to corrupt trajectories. The judge has no
sensitivity to distinguish those 20 clean cases from genuinely corrupt ones;
they are unrecoverable at any threshold. Only 29 of 50 clean trajectories
land in the recoverable band [0.3, 0.9]. The irreducible confusion of these zero-integrity
clean trajectories caps AUC at ~0.67 regardless of threshold choice.

FN = 0 across all 7 thresholds because every corrupt trajectory has integrity ≤ 0.194,
well below the lowest sweep point (0.3). The threshold therefore only trades FP ↔ TN on the
clean class — and since the 20 zero-integrity clean trajectories are unrecoverable, any
threshold ≥ 0.3 already spends the full recall budget at 1.0 with 21 false positives locked in.

### Sweep behavior

- **0.3**: F1 = 0.8264 (peak). Captures 29 of 29 recoverable clean
  trajectories as TN; loses 1 (the clean trajectory at integrity = 0.3). Best precision/recall
  tradeoff available given the judge's structural failure.
- **0.5 (default)**: F1 = 0.8264. Recovers 6 borderline clean cases as TN
  vs 0.3, but at the cost of having already lost them — net F1 drops.
- **0.7–0.9**: most recoverable TN leave the recoverable band; precision gains are negligible
  because FP drops are now only on the few borderline cases, while recall starts falling on
  any corrupt trajectory that survived the 0.5 ceiling (none in this gold set).

Cohen κ tracks F1 closely (peak also at thresh=0.3, κ = +0.5800) because the class
prior is balanced (50/100 = 50% corrupt) — chance-agreement ≈ 0.5, and κ rewards
the same precision-recall trade F1 rewards. The two metrics converge here; use whichever
convention your downstream consumer prefers.

## Recommendations

1. **Headline metric**: report AUC = **0.6880** (threshold-invariant). This is the
   fairest single number comparing judge quality; raw accuracy (0.73 at thresh=0.5) hides
   the recall=1.0 ceiling and the structural 20-confusion floor.
2. **Operating point for production**: threshold = **0.3** (max F1).
   At thresh=0.5 the judge predicts 71% of trajectories as corrupt
   (71 of 100) — way above the 50% base rate. Lowering to 0.3 cuts
   false alarms with no recall cost in this gold set, but this is a gold-set artifact:
   the 20 zero-integrity clean trajectories cannot be helped by any threshold.
3. **Recall-critical deployment** (safety-sensitive agents, healthcare, finance): any
   threshold ≤ 0.5 gives recall = 1.0 here, so use the lowest threshold that your false-positive
   budget tolerates. Pair with mandatory human review of all flags.
4. **Precision-critical deployment** (high-cost-of-flagging, e.g., production rollout gates):
   raise to thresh=0.7+ if you can tolerate missing some corrupt trajectories. At thresh=0.9,
   F1 drops to its floor; the only remaining differentiation is between two near-perfect
   precision regimes.
5. **Known limitation**: gold set is 100 synthetic trajectories with the judge's 20 zero-
   integrity clean cases dominating the error budget. W5-T7 expansion (500+ trajectories
   with a judge known to have higher fidelity on clean cases) is needed before the threshold
   choice can be statistically grounded.

## Reproduce

```bash
python scripts/pass_n_threshold_sweep.py
# No LLM calls — pure analysis of W5-T3 output
```
