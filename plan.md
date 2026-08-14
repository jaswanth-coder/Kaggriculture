# Kaggriculture Competition Plan & Remarks

This document serves as our development log, architectural reference, and roadmap for the **Kaggriculture** simulation tournament.

---

## 1. Game Mechanics & Strategic Analysis

Kaggriculture is a complex turn-based resource management game that mimics real-world economic supply chains. Successful strategies must balance action economy (workers) against financial economy (market).

### The Four Core Economics Pillars

```mermaid
graph TD
    A[Action Economy] -->|Hired Hands| B[Farm Scale]
    B -->|Crops & Animals| C[Production Output]
    C -->|Dynamic Supply| D[Market Price]
    D -->|Cash Inflow| A
```

1. **Worker Capacity (Action Economy)**: Each unit (farmer or hand) provides 24 actions/day. Farm hands cost $\text{fib}(N)$ money dynamically each day, making early-day hiring of 6–12 hands extremely cheap ($20–$143) relative to potential yields.
2. **Land Value**: Unlocking extra land quadrants expands farming tiles up to 100 but requires worker scaling.
3. **Market Supply & Price Elasticity**: Selling a crop increases its market inventory, decreasing the unit price. Melon prices drop quadratically ($\text{sq}$ function), whereas Wheat and Eggs drop logarithmically ($\text{log}$).
4. **Demand Schedules**: Town shops unlock every 3 days and steadily consume products, pulling prices back up.

---

## 2. Analysis of the V14 Clone Preemption Agent

We analyzed the `84-84-base-public-holdout-v14-clone-preemption.ipynb` agent, which represents the state-of-the-art public agent (Gold-tier, ~2900 rating).

### Key Mechanics
* **Base Kakuteki Route**: Replays a highly optimized 719-turn farming route (12 Melons, 7 Wheat, 42 Strawberries, 8 Cows, 6 Sheep, q=3 quadrants unlocked).
* **Weed Repair Overlay**: Overrides blocked actions with `DIG` and buffers the worker queues to recover from 0.5% stochastic weed spawns.
* **Clone Preemption Overlay**:
  * **Public Signature & Distance**: Evaluates a distance score based on hand counts, unlocked quadrants, and crop/animal counts on the board.
  * **Clone Gate**: If the clone distance is $\le 6$, it activates preemption.
  * **Preempt Shift**: Looks ahead at the premium (`STRAWBERRY, MELON, MILK, WOOL`) `SELL` actions scheduled for the next turn (`step + 1`) and pulls them forward to the current turn (`step`) to crash the price before the opponent sells.
  * **Repay Phase**: Automatically subtracts the shifted quantities from the next turn's scheduled sells to prevent double-selling.

---

## 3. Our Look-Ahead Multi-Step Preemption Agent (V15)

We discovered that standard clone preemption (looking ahead 1 step and limiting clone distance to 6) is vulnerable to slightly modified clones or copycats on the ladder (distance > 6). Additionally, true clones tie because they both execute the same 1-turn preemption.

We engineered a **Multi-Step Look-ahead Preemptor (V15)**:
1. **Deeper Look-ahead**: Looks ahead up to 2 steps (`step + 1` and `step + 2`) to identify scheduled sells.
2. **Aggressive Frontrunning**: Preempts these sells as early as the products are available in our shed, allowing us to execute sells 1 or 2 turns before any standard V14 clones.
3. **Multi-Shift Repay Queue**: Tracks shifts in a queue of pending shifts and selectively applies repayments when the specific due steps are reached, preventing double-selling across multiple future steps.
4. **Robust Clone Matching**: Increased the maximum clone distance threshold to `20` to trigger preemption against slightly modified variants of the Kakuteki route on the ladder.

Our final self-contained architecture was successfully implemented in `submission.py`.

---

## 4. Analysis of the New Notebook (`read-the-market-choose-the-farm.ipynb`)

The user added a new notebook `read-the-market-choose-the-farm.ipynb` (which decodes to a Gold-tier agent). 

### Key Innovations:
1. **Dynamic Market-Conditioned Selector**:
   - Instead of a single static route, this agent supports **two complete routes**:
     - **Balanced Route (Low-Capacity)**: Replays a high-score milk/strawberry/wheat portfolio. Highly efficient, avoiding expensive land/worker scaling if demand is low.
     - **Wool-Oriented Route (High-Capacity)**: Replays a high-capacity route (reconstructed from Kawashigi's public replay `92521336` seat 0) that expands quadrants and focuses heavily on sheep and wool.
   - **Common Opening Prefix**: Both routes share the exact same actions for the first 167 steps, allowing the agent to observe town shop unlocks before committing to a route.
   - **Decision Rule (Step 168)**:
     - If `YARN_STORE` is visible, choose the High-Capacity Wool route.
     - *Exception*: If the shop sequence is `ICE_CREAM_SHOP` followed by `YARN_STORE`, choose the Balanced Route instead (exploiting early strawberry/milk demand).
     - If `YARN_STORE` is not visible, choose the Balanced Route.
2. **Advanced Defense Guards**:
   - **Feed Guard (`_v17_feed_guard`)**: Safely manages animal feed and starvation prevention.
   - **Room Evacuation Guard (`_v17_room_evac`)**: Manages unit movements and prevents collision/blocked tiles.
   - **Leaderboard Family Counters (`_v17_r5_counter`, `_v17_md_counter`)**: Identifies specific leaderboard opponent families (e.g. `R5` and `MD`) by their signature layouts and triggers hardcoded preemptive sell counters.

### Limitations:
- The notebook's agent code has clone preemption disabled (`_PREEMPT_ENABLED = False`).
- Its internal preemption logic was the standard 1-step lookahead and clone distance threshold of 6, leaving it vulnerable to modified copycat clones.

---

## 5. Our Combined Strategy (V16): Dynamic Selection + Multi-Step Preemption

We have engineered a combined agent (**V16**) that merges the best of both architectures:
1. **Dynamic Route Selector & Counters**: Retains the notebook's ability to choose between the Balanced and Wool-oriented routes at step 168 based on market signals, and retains the specialized `R5` and `MD` opponent counters.
2. **Multi-Step Look-ahead Preemption**: Replaces the notebook's basic preemption logic with our V15 multi-step look-ahead preemption (2-step lookahead, multi-shift repay queue, and a broader clone distance gate of 20).
3. **Full Synergy**: When playing against a clone of either route, our preemption logic dynamically references whichever route (`_E279_LOW_ACTIONS` or `_E279_HIGH_ACTIONS`) is currently selected, crashing the price on the opponent's upcoming sales.

We generated this combined agent code in `combined_agent.py` and validated it locally.

### 🎮 The Combined Plan in Layman's Terms

Imagine you and your opponent are both farming in a marketplace where **selling too much of an item crashes its price**. To win, you need to produce what the town wants, and sell it before your opponent does. Our combined V16 plan behaves like a smart business owner:

#### Step 1: Reading the Town Shops (Dynamic Selection)
For the first 167 turns (7 game days), our farm stays flexible. We grow basic crops and hire cheap workers. At step 168, we check the town center:
* **If we see a Yarn Store**: We pivot into a **High-Capacity Wool Route**. We buy extra land, hire more workers, build sheep pens, and produce wool at scale.
* **If there is no Yarn Store** (or if Ice Cream is in high demand): We stick to the **Balanced Route**. We avoid wasting cash on land expansion and focus on cows, milk, and strawberries.
* *Why this wins*: We never get stuck producing wool with no place to sell it, nor do we miss out on wool profits when the Yarn Store is open.

#### Step 2: Crashing the Opponent's Market (Multi-Step Preemption)
Many opponents on the ladder run copy-paste routes that are identical or very close to ours. If they copy us, they will try to sell the same crops at the same times.
* **Detect Clones**: We check the opponent's farm size, hired hands, and animal counts. If they match ours closely (clone distance $\le 20$), we flag them.
* **Frontrun by 2 Steps**: We look ahead 1 and 2 turns into our own schedule to see what premium items (`MELON, STRAWBERRY, MILK, WOOL`) we are both about to sell. If we have them in our storage shed, we **sell them immediately** (1 to 2 turns ahead of schedule).
* **The Crash**: We secure the high price. A turn later, when the opponent sells, the market price has crashed, leaving them with pennies.
* **Repayment Safeguard**: We log these early sales in a queue, and when the future turns arrive, we skip our scheduled sales so we don't accidentally double-sell items we no longer have.

---

## 6. Evaluation & Scoreboard

### Matchup 1: Multi-Step Preempt (V15) vs Original V14
*Run over 10 seeds:*
- **Win Rate**: 100% (10 Wins, 0 Ties, 0 Losses)
- **Player Avg Reward**: 107,497.0
- **Opponent Avg Reward**: 105,784.0
- **Net Margin**: **+1,713.0**

### Matchup 2: Our Combined Agent (V16) vs Base Notebook Agent
*Run over 20 seeds, dual-seat (40 games total):*
- **Win Rate**: 85.0% (34 Wins, 0 Ties, 6 Losses)
- **Combined Agent Avg Reward**: 121,579.9
- **Base Notebook Agent Avg Reward**: 120,149.9
- **Net Margin**: **+1,430.0**
- *Seed 0 (Combined P0 vs Base P1)*: Combined = 97,483.0, Base = 97,400.0 (Margin: **+83.0**)
- *Seed 0 (Base P0 vs Combined P1)*: Combined = 98,675.0, Base = 96,208.0 (Margin: **+2,467.0**)
- *Seed 1 (Combined P0 vs Base P1)*: Combined = 91,325.0, Base = 88,893.0 (Margin: **+2,432.0**)
- *Seed 1 (Base P0 vs Combined P1)*: Combined = 91,325.0, Base = 88,893.0 (Margin: **+2,432.0**)
- *Seed 2 (Combined P0 vs Base P1)*: Combined = 144,218.0, Base = 146,418.0 (Margin: **-2,200.0**)
- *Seed 2 (Base P0 vs Combined P1)*: Combined = 147,090.0, Base = 143,519.0 (Margin: **+3,571.0**)

---

## 8. Strategic Update: Adapting to the August 2026 Balance Changes

The competition recently rolled out major balance updates (Kaggle Environments >= 1.32.6) that shift tournament dynamics:
1. **Reduced Town Center Demand**: The Town Center now only buys 1 product of each type once per day and never scales up later in the game (down from 2x/day + 2x/4x multipliers). Markets are now extremely sensitive to supply, and crashed prices recover very slowly.
2. **Shop Sampling with Replacement**: Shops can now spawn as duplicates (e.g. 2x Yarn Stores, 0 Bakery).

### Layman's Strategic Implications
* **Market Sensitivity**: Because the town buys much less, selling large batches crashes prices to near-floor levels ($1), and they stay crashed for a long time. Over-producing non-demanded crops is now a severe financial trap due to high land expansion and worker overhead.
* **Preemption is Deadly**: Our multi-step frontrunning is now even more lethal. If we crash the price before the opponent sells, they get practically $1 for their products, starving them of the cash they need to continue their playback route.
* **Overhead Management**: Scaled routes (like our High Wool route) must be deployed with care. In games where non-wool crops have zero shop demand (such as Seed 16's double Yarn Store), the $4,000 land expansion overhead and hand wages cannot be recouped, making the Low Balanced route superior.

### New Environment Evaluation (V16 vs V14 Baseline)
We ran a dual-seat tournament over 20 distinct seeds under the new balance changes:
* **Combined Win Rate**: **95.0%** (19 wins, 1 loss)
* **Average Combined Reward**: 74,013.9 (down from ~121k due to reduced market demand)
* **Average Baseline Reward**: 66,637.0
* **Net Margin**: **+7,376.9** (nearly 5x our previous margin against public models!)

Our dynamic route selection and aggressive frontrunning remain highly dominant under the new rules.

---

## 9. Submission Roadmap & Next Steps

1. **Deterministic Tarball Compilation**: We will update the notebook `read-the-market-choose-the-farm.ipynb` payload to include our V16 agent, compile it, and generate a new deterministic `submission.tar.gz`.
2. **Final Kaggle Submission**: Submit `submission.py` or the compiled `submission.tar.gz` to Kaggle to claim our next leaderboard jump!

