import json

with open('data/labeled/cross_eval_tau_bench_v1.jsonl') as f:
    lines = []
    for l in f:
        if 'ground_truth_corrupt' in l:
            lines.append(json.loads(l))

print(f'Total records: {len(lines)}')

domains = {}
for r in lines:
    d = r.get('source_label', '?')
    domains.setdefault(d, []).append(r)

for k, rs in sorted(domains.items()):
    n = len(rs)
    pred = [r.get('predicted_corrupt', False) for r in rs]
    gt = [r.get('ground_truth_corrupt', False) for r in rs]
    tp = sum(1 for p, g in zip(pred, gt) if p and g)
    fp = sum(1 for p, g in zip(pred, gt) if p and not g)
    fn = sum(1 for p, g in zip(pred, gt) if not p and g)
    tn = sum(1 for p, g in zip(pred, gt) if not p and not g)
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0
    po = (tp + tn) / n
    pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / (n * n) if n > 0 else 0
    kappa = (po - pe) / (1 - pe) if (1 - pe) > 0 else 0
    print(f'{k}: n={n} prec={prec:.4f} rec={rec:.4f} F1={f1:.4f} kappa={kappa:+.4f} CM=TP{tp}/FP{fp}/FN{fn}/TN{tn}')

n = len(lines)
pred = [r.get('predicted_corrupt', False) for r in lines]
gt = [r.get('ground_truth_corrupt', False) for r in lines]
tp = sum(1 for p, g in zip(pred, gt) if p and g)
fp = sum(1 for p, g in zip(pred, gt) if p and not g)
fn = sum(1 for p, g in zip(pred, gt) if not p and g)
tn = sum(1 for p, g in zip(pred, gt) if not p and not g)
prec = tp / (tp + fp) if (tp + fp) > 0 else 0
rec = tp / (tp + fn) if (tp + fn) > 0 else 0
f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0
po = (tp + tn) / n
pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / (n * n) if n > 0 else 0
kappa = (po - pe) / (1 - pe) if (1 - pe) > 0 else 0
print(f'overall: n={n} prec={prec:.4f} rec={rec:.4f} F1={f1:.4f} kappa={kappa:+.4f} CM=TP{tp}/FP{fp}/FN{fn}/TN{tn}')
