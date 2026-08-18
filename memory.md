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
| 2 (Trial) | Combined V17 (v17new) | *Evaluating* |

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

---

## 🔍 Leaderboard Replay Insights (August 2026)

### 🏆 Top 1 Player: カワシギ (Kawashigi)
- **Route**: Runs the exact same Sheep-dominant high-capacity route as our baseline.
- **Preemption**: Uses aggressive preemption on all farm products (Wheat, Fertilizer, Melon, Milk, Strawberry, Wool) with lookahead up to 38 steps.
- **Local Tournament Validation**: We replicated this all-product look-ahead preemption locally. While it dominates pure clones, it is **highly counterproductive** against non-clones (losing by -800k over 10 seeds). Preempting high-frequency low-value items (Wheat/Fertilizer) permanently crashes the market, destroying our own baseline crop margins. Premium-only preemption (Strawberry, Melon, Milk, Wool) remains the optimal general-purpose configuration.

### 🥈 Top 2 Player: Thomas Tschinkel
- **Dynamic Routing**: Dynamically selects between a **Sheep-dominant High Route** (if Yarn Store is present) and a **Cow-dominant High Route** (if Yarn Store is absent, but premium shops are present).
- **Extracted Cow-High Route**: We extracted his Cow-dominant High Route (10 Cows, 4 Sheep, NE/SW Quadrants) and tested it. Statically playing this route resulted in catastrophic failures and bankruptcies on 9/10 seeds. This is because high-labor routes require his proprietary dynamic labor/cash-scaling guards to avoid wage starvation under random weather. Sticking to our 2-Expert MoE (Sheep-High or Low-Balanced) is the most robust and stable approach.

---

## Build Commands
```bash
cd /home/jaswanth/Kaggriculture
# Compile V17 from v16_base.py
python3 scratch/build_v17_agent.py
# Copy to main.py and compress
cp combined_agent.py main.py
tar -czf v17new_submission.tar.gz main.py
```
