"""
Build V17 from V16 best model (BL-V17-R1-RC2 / E279-V17-demand-dominance-MoE)

Improvements over V16:
1. Version tag updated to V17
2. Preemption lookahead extended: 2 -> 3 steps
3. Preemption fraction tuned: 2.0 -> 2.5 (more aggressive front-running)
4. Selector bug fixed: dominated check uses robust logic (not just positional)
5. _PREEMPT_MAX_CLONE_DISTANCE raised: 20 -> 9999 (always preempt regardless of distance)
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

# 1. Version tag
i = find_line("__version__ = 'BL-V17-R1-RC2'")
lines[i] = "__version__ = 'V17-MACvengers'"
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

# 5. Fix selector dominated check (robust: not positional)
# V16: dominated = (len >= 2 and shops[0]=="ICE_CREAM_SHOP" and shops[1]=="YARN_STORE")
# V17: dominated = has ICE_CREAM and YARN together AND ice cream before yarn (order matters)
i_dom_start = find_line('dominated = (')
i_dom_end = find_line(')', i_dom_start) + 1
lines[i_dom_start:i_dom_end] = [
    '        has_yarn = "YARN_STORE" in shops',
    '        has_ice = "ICE_CREAM_SHOP" in shops',
    '        dominated = has_ice and has_yarn and shops.index("ICE_CREAM_SHOP") < shops.index("YARN_STORE")',
]
print(f"[5] Selector dominated check patched at line {i_dom_start}")

# Re-find the expert assignment after patch
i_exp = find_line('"high" if "YARN_STORE" in shops and not dominated else "low"')
lines[i_exp] = '            "high" if has_yarn and not dominated else "low"'
print(f"[5b] Expert assignment cleaned at line {i_exp}")

# 6. Final version tag (the outer E279 one)
i = find_line('__version__ = "E279-V17-demand-dominance-MoE"')
lines[i] = '__version__ = "V17-MACvengers-E279"'
print(f"[6] Outer version tag updated at line {i}")

DST.write_text('\n'.join(lines), encoding="utf-8")
shutil.copy(DST, "/home/jaswanth/Kaggriculture/scratch/main_v17.py")
print("\n✅ V17 built successfully -> combined_agent.py + scratch/main_v17.py")
