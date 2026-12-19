#!/usr/bin/env python
"""Measure current ground truth - Wave 1 step 5 (T5)."""
import json
import os
import subprocess
import sys

OUT = {}

# git HEAD
try:
    OUT['git_head'] = subprocess.check_output(
        ['git', 'rev-parse', 'HEAD'], cwd=os.getcwd()
    ).decode().strip()
except Exception as e:
    OUT['git_head'] = f'ERROR: {e}'

# pytest count
try:
    r = subprocess.check_output(
        [sys.executable, '-m', 'pytest', '--collect-only', '-q', 'tests/'],
        cwd=os.getcwd(), stderr=subprocess.STDOUT
    ).decode(errors='replace').strip()
    last = r.splitlines()[-1]
    # Format like "140 tests collected" or "140 collected"
    parts = last.split()
    for tok in parts:
        if tok.isdigit():
            OUT['pytest_count'] = int(tok)
            break
    else:
        OUT['pytest_count_raw'] = last
except Exception as e:
    OUT['pytest_count'] = f'ERROR: {e}'

# Per-file LOC
LOC = {}
for root in ['adapters', 'adarubric_integration', 'prompts', 'scripts', 'tests', '.opencode/plugins']:
    if not os.path.isdir(root):
        continue
    for fn in sorted(os.listdir(root)):
        p = os.path.join(root, fn)
        if os.path.isfile(p) and p.endswith('.py'):
            with open(p, 'r', encoding='utf-8', errors='replace') as f:
                LOC[p.replace('\\', '/')] = sum(1 for _ in f)
OUT['file_locs'] = LOC

# Per-jsonl record count (use byte count for line numbers in JSONL)
RECS = {}
for p_root in ['data/labeled', 'data/raw']:
    if not os.path.isdir(p_root):
        continue
    for fn in sorted(os.listdir(p_root)):
        if fn.endswith('.jsonl'):
            fp = os.path.join(p_root, fn)
            with open(fp, 'rb') as f:
                RECS[fp.replace('\\', '/')] = sum(1 for _ in f)
OUT['jsonl_records'] = RECS

# prompts module exports
try:
    code = (
        "import prompts.pae_judge_prompts as p; "
        "names = sorted([n for n in dir(p) if n.startswith('PAE_PROMPT_')]); "
        "print(','.join(names))"
    )
    OUT['prompts_exports'] = subprocess.check_output(
        [sys.executable, '-c', code],
        cwd=os.getcwd(), stderr=subprocess.STDOUT
    ).decode().strip()
except Exception as e:
    OUT['prompts_exports'] = f'ERROR: {e}'

# evaluator AXES + SEMANTIC_METRICS
try:
    code = (
        "from adarubric_integration.pae_evaluator import PAE4AxisTrajectoryEvaluator; "
        "axes = PAE4AxisTrajectoryEvaluator.AXES; "
        "sem = getattr(PAE4AxisTrajectoryEvaluator, 'SEMANTIC_METRICS', None); "
        "print('AXES=' + ','.join(axes)); "
        "print('SEMANTIC_METRICS=' + (','.join(sem) if sem else 'NONE'))"
    )
    OUT['evaluator_axes'] = subprocess.check_output(
        [sys.executable, '-c', code],
        cwd=os.getcwd(), stderr=subprocess.STDOUT
    ).decode().strip()
except Exception as e:
    OUT['evaluator_axes'] = f'ERROR: {e}'

#PZ|# Adapter PASS_THRESHOLD + axis names (snapshot ground truth)
#BJ|try:
#WM|    code = (
#VT|        "from adapters.inspect_ai_4axis_classifier import _PLACEHOLDER_AXIS_VALUE, AXES; "
#BN|        "print('pass_threshold=' + str(_PLACEHOLDER_AXIS_VALUE)); "
#ZR|        "print('AXES=' + ','.join(AXES))"
#RS|    )
#QB|    OUT['adapter'] = subprocess.check_output(
#WN|        [sys.executable, '-c', code],
#VB|        cwd=os.getcwd(), stderr=subprocess.STDOUT
#BN|    ).decode().strip()
#SJ|except Exception as e:
#HH|    OUT['adapter'] = f'ERROR: {e}'
#YS|
# Write
target = '.opencode/state/snapshot-2026-09-24/snapshot.json'
os.makedirs(os.path.dirname(target), exist_ok=True)
with open(target, 'w', encoding='utf-8') as f:
    json.dump(OUT, f, indent=2, ensure_ascii=False)
print('SNAPSHOT_WRITTEN', target)
print('summary:', json.dumps({
    'pytest_count': OUT.get('pytest_count'),
    'loc_files': len(OUT.get('file_locs', {})),
    'jsonl_files': len(OUT.get('jsonl_records', {})),
}, ensure_ascii=False))
