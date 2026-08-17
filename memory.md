# MACvengers Team - Memory Log

## Team Info
- Team: MACvengers
- Best submission: **Combined V16: Dynamic route selector + multi-step look-ahead preemption** (E279-V17-demand-dominance-MoE base)
- Best score: **2962.3** | Rank: **Top 11**
- Kaggle: Only 2 slots run simultaneously

## Active Submissions (Kaggle)
| Slot | Submission | Score |
|------|-----------|-------|
| 1 (Anchor) | Combined V16 | **2962.3** (11th place) |
| 2 (Trial) | Combined V17 | *Evaluating* |

## Key Files
- `/home/jaswanth/Kaggriculture/main.py` — current submission entry point (V17)
- `/home/jaswanth/Kaggriculture/combined_agent.py` — compiled V17 agent
- `/home/jaswanth/Kaggriculture/scratch/v16_base.py` — extracted V16 best model source code
- `/home/jaswanth/Kaggriculture/scratch/main_v17.py` — V17 candidate copy
- `/home/jaswanth/Kaggriculture/scratch/build_v17_agent.py` — V17 build script

## V17 Agent Status
**Strategy**: Upgraded Clone Preemption & Frontrunning
- Extends lookahead to **3 steps** (up from 2 in V16).
- Increases preemption fraction to **2.5** (up from 2.0 in V16) to frontrun clone copycats more aggressively.
- Fixes the `_e279_selected_expert` dominated check logic.
- Disables clone distance gating (`_PREEMPT_MAX_CLONE_DISTANCE` set to 9999) to keep preemption active at all distances.
- Restores all core structural components and animal/feed guards from the peak V16 model.

### Tournament Results (V17 vs V16, 10-seed symmetric H2H):
- V17 wins: **10/10 seeds**
- V17 losses: **0/10 seeds**
- Net margin: **+27,837 overall** (unanimous victory)

## Key Technical Facts
- Workers teleport to [4,4] at step 24, 48, 72... (hour 0 of each day)
- Local env tiles are Struct objects (not dicts) — code must use safe getters or convert to dicts if needed.
- `_rank_sell_slots` is crucial for sorting and maximizing high-value sales.

## Build Commands
```bash
cd /home/jaswanth/Kaggriculture
# Compile V17 from v16_base.py
python3 scratch/build_v17_agent.py
# Copy to main.py and compress
cp combined_agent.py main.py
tar -czf submission.tar.gz main.py
```
