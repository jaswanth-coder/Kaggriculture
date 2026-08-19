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

### Tournament Results (V17 vs V16, 10-seed symmetric H2H under 1.32.7):
- V17 wins: **10/10 seeds**
- V17 losses: **0/10 seeds**
- Net margin: **+27,837 overall** (unanimous victory)

---

## 🔍 Leaderboard Replay Insights (August 2026)

### 🏆 Top 1 Player: tetsuya (Dynamic Code-Driven Agent)
- **Route**: Starts with a highly aggressive animal progression (COW x2, SHEEP x3 at step 1; COW x2 at step 97) to get milk and wool earlier.
- **Dynamic Adaptations**: Tetsuya's agent is fully code-driven. When `BAKERY` is present, it dynamically builds a coop and buys geese to produce eggs. When `PET_CAFE` is present, it dynamically plants carrots.
- **Dynamic Arbitrage**: Tetsuya's agent dynamically buys items from the market when they are crashed to $1 (usually due to mirror clones) and resells them to town shops for peak prices, generating massive revenue.

### ⚠️ The Static vs Dynamic Conflict (Why Crop Switching Failed)
We attempted to implement a `_dynamic_crop_guard` on top of our static routes to capture carrot/tomato price spikes. This resulted in a massive score drop (`-263k` overall) due to **worker inventory blocking**:
* In our static routes, workers are heavily multi-tasking. A worker scheduled to plant crops is also scheduled to feed cows (requiring wheat) or shear sheep (requiring empty hands).
* Dynamically forcing a worker to pick up a Tomato/Carrot seed blocks their inventory. When they encounter their next scheduled animal feed or care task, the action fails. 
* This causes animals to starve, wool shears to fail, and collapses our core livestock economy.
* **Conclusion**: Dynamic crop/coop switching is incompatible with static action tables. Sticking to our clean V17 (reverting `_dynamic_crop_guard`) is the most optimal and stable choice for our static architecture.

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
