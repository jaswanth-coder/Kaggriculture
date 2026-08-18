# RL Method — Notes

Framing for Kaggriculture as a sequential decision-making / RL problem
(source: LinkedIn post by luobill2017, shared by a friend).

## Problem framing

- State: farm, inventory, prices, weather, position, opponent state, remaining turns
- Actions: move, plant, water, weed, harvest, buy, sell, wait
- Objective: maximize long-term value, not just immediate reward
- Goal: learn a policy state -> action -> future state -> long-term score

## Suggested decomposition (rather than pure end-to-end RL)

1. Price forecasting — what might crops be worth later?
2. Value estimation — expected return of planting/harvesting a given crop
3. Task ranking — which action has the highest expected value per turn?
4. Opponent modeling — what is the other player likely to do?
5. Planning — how to sequence actions efficiently?

Overall agent pipeline:

Predictions -> Candidate Actions -> Value Model -> Planner -> Action

## Suggested path

Rules/heuristics -> generate simulation data -> train a model to estimate
Q(state, action) = expected final score after taking this action
-> supervised value learning -> full RL / self-play.

## Solution styles others are exploring

- Rule-based / greedy farm managers
- Economic heuristics based on expected crop profitability
- Route and action-efficiency optimization
- Market/price forecasting
- Opponent-aware strategies
- Local simulators for testing many policies
- LLM-assisted decision making
- Reinforcement learning and self-play

## Status

See [`../RL MODELS/README.md`](../RL%20MODELS/README.md) for the V0
implementation of this framing (a hand-built greedy value-estimation
baseline, tested against the environment locally) and its results.

## TODO
- [x] Build/verify local simulator (kaggle_environments has a builtin
      `kaggriculture` env, used directly)
- [x] Implement price forecasting / value-estimation baseline (V0, see
      RL MODELS/rl_v0_agent.py)
- [ ] Wire up a planner that accounts for opponent behavior
- [ ] Replace the hand-written value formula with a learned Q(state, action)
- [ ] Compare vs existing agents in this repo (c95_agent.py,
      combined_agent.py, decoded_agent.py)
