# MACvengers - Kaggriculture Memory & Reference

This file contains key records, identifiers, and lessons learned for our team.

---

## 🏆 Team Profile
* **Team Name**: `MACvengers`
* **Peak Leaderboard Score**: **2962.3 (11th Place)**
* **Best Strategy**: `Combined V16: Dynamic route selector + multi-step look-ahead preemption`
  * Backup of V16 code: [`submission.py`](file:///home/jaswanth/Kaggriculture/submission.py) and [`scratch/main_v16.py`](file:///home/jaswanth/Kaggriculture/scratch/main_v16.py)

---

## 🛠️ Critical Kaggle CLI Commands
Use these commands to query our active submissions, retrieve game histories, and download match logs directly from the terminal:

* **List Match Episodes** played by our submission:
  ```bash
  kaggle competitions episodes <SUBMISSION_ID>
  ```
  *(Example: `kaggle competitions episodes 55501650`)*

* **Download Replay JSON** for a match (saves as `episode-<EPISODE_ID>-replay.json`):
  ```bash
  kaggle competitions replay <EPISODE_ID>
  ```
  *(Example: `kaggle competitions replay 92979756`)*

* **Download Agent Logs** for a match:
  ```bash
  kaggle competitions logs <EPISODE_ID> <AGENT_INDEX>
  ```

---

## 🐛 Critical Bug Fix: Local Player 1 Step-Tracking
* **The Bug**: The local `kaggle-environments` runner does NOT pass the `'step'` key in Player 1's observations, while it does for Player 0. This caused standard agents to repeat Turn 0 actions infinitely when playing from seat 1.
* **The Fix**: The robust `_step(obs)` helper function checks for the `'step'` key and falls back to `day * 24 + hour` if it's missing, ensuring correct execution in both seats locally and on the server:
  ```python
  def _step(obs):
      explicit = _get(obs, "step")
      if explicit is not None:
          return int(explicit or 0)
      return int(_get(obs, "day", 0) or 0) * 24 + int(_get(obs, "hour", 0) or 0)
  ```

---

## 🎯 V19 Core Upgrades (Ready for Slot 2)
1. **Dynamic Selector Fix**: Corrected the dominated check to be order-independent (`"YARN_STORE" in shops and "ICE_CREAM_SHOP" in shops`) so the route selector never fails when duplicates unlock.
2. **Clone Confidence Profiling**: Merged C95's signature distance checks and clone confidence counter (0 to 8) to gate preemption, preventing false-positive price crashes against non-clones.
3. **2-Step Lookahead**: Retained the aggressive V16 2-step lookahead and multi-shift repay queue to win mirror matches against copycat clones.
