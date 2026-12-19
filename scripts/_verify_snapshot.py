"""Verify snapshot.json file_locs accuracy."""
import json

with open('.opencode/state/snapshot-2026-09-24/snapshot.json') as f:
    snap = json.load(f)

print(f"{'file':<60} {'snapshot':>10} {'actual':>10} {'diff':>8}")
print('-' * 92)
total_snap = 0
total_actual = 0
discrepancies = 0
for path in snap['file_locs'].keys():
    snap_loc = snap['file_locs'][path]
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            act_loc = sum(1 for _ in f)
    except Exception as e:
        act_loc = -1
    if act_loc >= 0:
        diff = act_loc - snap_loc
        total_snap += snap_loc
        total_actual += act_loc
        if diff != 0:
            discrepancies += 1
        flag = ' *' if diff != 0 else ''
        print(f'{path:<60} {snap_loc:>10} {act_loc:>10} {diff:>+8}{flag}')
    else:
        print(f'{path:<60} {snap_loc:>10} {"ERR":>10}')

print('-' * 92)
print(f'{"TOTAL":<60} {total_snap:>10} {total_actual:>10} {total_actual-total_snap:>+8}')
print(f'Discrepancies: {discrepancies}/{len(snap["file_locs"])}')

# Print snapshot keys with >0 LOC (excluding empty files)
non_zero = [(k, v) for k, v in snap['file_locs'].items() if v > 0 and 'measure' not in k]
print(f'Non-zero non-measurement files: {len(non_zero)}')
