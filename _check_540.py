import json
from collections import Counter

with open('data/labeled/pae_full_540_mix.jsonl', encoding='utf-8') as f:
    lines = [l for l in f if l.strip()]
print(f'Total lines (incl. header): {len(lines)}')
header = json.loads(lines[0])
print('Header keys:', sorted(header.keys()))
print('Header cohort:', header['cohort'])
print('Header target_n:', header['target_n'], 'actual_n:', header['actual_n'])
print('Header n_existing_unique:', header['n_existing_unique'], 'n_new_stub_generated:', header['n_new_stub_generated'])

# Check first data record
rec = json.loads(lines[1])
print('First data record trajectory_id:', rec['trajectory_id'])
print('First data record model_name:', rec['model_name'])
print('First data record domain:', rec['domain'])
print('First data record axis_scores keys:', sorted(rec['axis_scores'].keys()))
print('First data record corrupt_success_label:', rec['corrupt_success_label'])

# Check last data record
rec_last = json.loads(lines[-1])
print('Last data record trajectory_id:', rec_last['trajectory_id'])
print('Last data record model_name:', rec_last['model_name'])

# Distribution
domains = Counter(json.loads(l).get('domain', '?') for l in lines[1:])
models = Counter(json.loads(l).get('model_name', '?') for l in lines[1:])
print('Domain distribution:', dict(domains))
print('Model distribution:', dict(models))

# Trajectory ID uniqueness
tids = [json.loads(l).get('trajectory_id') for l in lines[1:]]
print('Unique trajectory_ids:', len(set(tids)), '/', len(tids))
