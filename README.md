# Kaggriculture - Kaggle Simulation Tournament Solution

This repository contains our top-tier agent for the **Kaggriculture** simulation tournament.

🏆 **Leaderboard Rating**: 2962.3 (11th Place)
🛡️ **Win Rate**: 95.0% in local tournament evaluation against the V14 Baseline agent on the upgraded environment. This Combined V16 strategy is our best-performing agent to date.

---

## 🌾 Strategic Solution Architecture (V16)

Our solution merges a dynamic farming route selector with aggressive, look-ahead clone preemption:

1. **Dynamic Route Selector**:
   * For the first 167 steps, the agent plays a flexible opening.
   * At step 168 (end of Day 7), it reads the town shops.
   * If a `YARN_STORE` is present (even under with-replacement duplicates), it commits to the **High-Capacity Wool Route** (expanding quadrants and building pastures).
   * If not (or if Ice Cream shop is in high demand), it remains on the **Balanced Route** to avoid wasting cash on unnecessary quadrant expansions.

2. **Look-Ahead Multi-Step Preemption**:
   * Looks ahead 1 and 2 turns to identify premium sells (`MELON`, `STRAWBERRY`, `MILK`, `WOOL`).
   * Frontruns these sells by pushing them forward to the current turn if they are available in our shed, crashing market prices before the opponent can sell.
   * Uses a multi-shift repay queue to prevent double-selling on future turns.

3. **Targeted Opponent Counters**:
   * Scans and recognizes patterns in the opponent's farm to identify if they belong to top competitor families on the ladder (`R5` and `MD`).
   * Activates dedicated preemption schedules customized to frontrun these specific opponent families.

4. **Robust Operational Guards**:
   * Includes automated feed guards to prevent animal starvation and room evacuation systems to avoid worker collisions.

---

## 🛠️ August 2026 Balance Changes (Kaggle Environments >= 1.32.6)

Our solution is fully compatible with and optimized for the recent balance updates:
* **Reduced Town Center Demand**: The Town Center now only buys 1 product of each type once per day (no multipliers). Market prices are highly sensitive to supply, and crashed prices recover very slowly.
* **Preemption Lethality**: Because prices stay crashed longer, frontrunning is an extremely effective cash-starvation weapon. Crashing the price early forces clones/copycats to sell at $1, preventing them from making the cash needed to hire hands or buy land.
* **Overhead Management**: Scaled routes are only run when shop demand exists. If a shop sequence has zero demand for non-wool crops (e.g., double Yarn Store), our agent defaults to the lower-overhead Balanced route to save up to $4,000 in land/labor costs.

---

## 📂 Repository Structure

* **[`main.py`](main.py) / [`combined_agent.py`](combined_agent.py)**: The core V16 policy containing all route streams, dynamic selection logic, and counters.
* **[`submission.py`](submission.py) / [`submission.tar.gz`](submission.tar.gz)**: The finalized submission files compiled and verified with SHA-256 integrity checks.
* **[`plan.md`](plan.md)**: The developer roadmap and detailed tournament metrics.
* **[`test_agent.py`](test_agent.py)**: Local simulation runner.

---

## 🚀 How to Run Locally

Install the required tournament library version:
```bash
pip install kaggle-environments>=1.32.6
```

Run a test match:
```bash
python3 test_agent.py
```
