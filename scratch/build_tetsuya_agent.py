"""
Build V17 agent from V16 best model, replacing the routes with tetsuya's Sheep-High and Cow-High routes.

Improvements over V16:
1. Version tag: V17-Tetsuya-MoE
2. Preemption lookahead: 3 steps
3. Preemption fraction: 2.5
4. Preempt stop: 680
5. Clone distance gate disabled (always preempt)
6. Fixed selector check (stable 2-expert selection)
7. Replaced high route with tetsuya's Sheep-High route
8. Replaced low route with tetsuya's Cow-High route
"""
from pathlib import Path
import shutil

SRC = Path("/home/jaswanth/Kaggriculture/scratch/v16_base.py")
DST = Path("/home/jaswanth/Kaggriculture/combined_agent.py")

lines = SRC.read_text(encoding="utf-8").splitlines()

def find_line(pattern, start=0):
    for i, l in enumerate(lines[start:], start):
        if pattern in l:
            return i
    raise ValueError(f"Pattern not found: {pattern!r}")

# Load the base85 route strings
sheep_b85 = Path("/home/jaswanth/Kaggriculture/scratch/tetsuya_sheep_b85.txt").read_text().strip()
cow_b85 = Path("/home/jaswanth/Kaggriculture/scratch/tetsuya_cow_b85.txt").read_text().strip()

# 1. Version tag
i = find_line("__version__ = 'BL-V17-R1-RC2'")
lines[i] = "__version__ = 'V17-Tetsuya-MoE'"
print(f"[1] Version tag updated at line {i}")

# 2. _PREEMPT_MAX_CLONE_DISTANCE: 20 -> 9999 (always preempt)
i = find_line("_PREEMPT_MAX_CLONE_DISTANCE = 20")
lines[i] = "_PREEMPT_MAX_CLONE_DISTANCE = 9999  # always preempt"
print(f"[2] Clone distance gate disabled at line {i}")

# 3. _PREEMPT_FRACTION: 2.0 -> 2.5
i = find_line("_PREEMPT_FRACTION = 2.0")
lines[i] = "_PREEMPT_FRACTION = 2.5"
print(f"[3] Preempt fraction set to 2.5 at line {i}")

# 4. Extend preemption lookahead: (1, 2) -> (1, 2, 3)
i = find_line("for lookahead in (1, 2):")
lines[i] = "    for lookahead in (1, 2, 3):"
print(f"[4] Preempt lookahead extended to 3 steps at line {i}")

# 5. Fix selector dominated check
i_dom_start = find_line('dominated = (')
i_dom_end = find_line('        )', i_dom_start) + 1
lines[i_dom_start:i_dom_end] = [
    '        has_yarn = "YARN_STORE" in shops',
    '        has_ice = "ICE_CREAM_SHOP" in shops',
    '        dominated = has_ice and has_yarn and shops.index("ICE_CREAM_SHOP") < shops.index("YARN_STORE")',
]
print(f"[5] Selector dominated check patched at line {i_dom_start}")

i_exp_start = find_line('state["expert"] = (')
lines[i_exp_start:i_exp_start+3] = [
    '        state["expert"] = (',
    '            "high" if has_yarn and not dominated else "low"',
    '        )'
]
print(f"[5b] Selector expert routing updated at line {i_exp_start}")

# 6. Outer version tag
i = find_line('__version__ = "E279-V17-demand-dominance-MoE"')
lines[i] = '__version__ = "V17-Tetsuya-MoE-E279"'
print(f"[6] Outer version tag updated at line {i}")

# 7. Replace route definitions
# Replace _E279_LOW_ACTIONS
i_low_act = find_line("_E279_LOW_ACTIONS = _ACTIONS")
lines[i_low_act] = f'_E279_LOW_ACTIONS = json.loads(zlib.decompress(base64.b85decode("{cow_b85}")).decode("utf-8"))'

# Replace _E279_HIGH_ACTIONS using _E279_DECISION_STEP = 168 as end anchor
i_high_act = find_line("_E279_HIGH_ACTIONS = json.loads(")
i_decision_step = find_line("_E279_DECISION_STEP = 168")

lines[i_high_act:i_decision_step] = [
    f'_E279_HIGH_ACTIONS = json.loads(zlib.decompress(base64.b85decode("{sheep_b85}")).decode("utf-8"))',
    # Keep the blank line
    ''
]
print(f"[7] Replaced action tables with tetsuya's routes")

DST.write_text('\n'.join(lines), encoding="utf-8")
shutil.copy(DST, "/home/jaswanth/Kaggriculture/scratch/main_v17.py")
print("\n✅ Tetsuya MoE built successfully!")
