# RL Models

This folder holds the code for the "value estimation + task ranking" agent
described in `RL METHOD/README.md`, plus everything needed to test and
submit it.

**Important honesty note:** despite the folder name, `rl_v0_agent.py` is
**not** a trained deep-RL policy (no gradient descent happened, no neural
net, no replay buffer). It's a hand-built greedy baseline that follows the
RL *framing* -- estimate the value of each candidate action, rank them, plan
greedily -- without yet using learned function approximation. Training an
actual RL policy needs many simulated episodes and a training loop, which
is future work (see "Next steps" below). Calling this V0 "RL" only in the
loose sense that it's Step 1 on the path the framing describes:

```
rules/heuristics -> generate simulation data -> supervised value model -> RL
```

## Files

- `rl_v0_agent.py` -- the agent source, readable/diffable.
- `rl_v0_submission.tar.gz` -- the same code packaged as `main.py` inside a
  tarball, ready to submit as-is (`kaggle competitions submit kaggriculture
  -f rl_v0_submission.tar.gz -m "RL Method V0"`).
- `test_rl_agent.py` -- local test harness (see below).

## How the agent decides what to do

Every turn, for the farmer and each hired hand independently:

1. **Value estimation** -- `_crop_value_per_day(crop, price)` estimates
   expected $/day for each of the 5 crops, using the crop's known
   seed cost / yield / growth-time table and the *current* market price.
   This is a point estimate at today's price, not a forecast of where the
   price will be by harvest time -- a real limitation, see below.
2. **Task ranking** -- crops are ranked by that estimate once per in-game
   day, and the agent commits to growing the top `_TOP_N_CROPS` (2 by
   default) for the day, so it doesn't thrash between crops turn-to-turn.
3. **Planning** -- each unit independently: harvest a ready tile > water a
   thirsty tile > clear a weed (`DIG`) > plant an empty tile with the best
   crop > walk toward the nearest tile that needs one of those things.
4. Every turn it also tops up a small seed buffer, hires up to
   `_TARGET_HANDS` extra hands per day (early hires are nearly free), and
   sells the entire shed.
5. **Endgame awareness** -- a crop is only planted if it can still reach
   `first_yield_day` before the season ends (`_crop_can_still_mature`), so
   the agent stops wasting seed money on crops that would never mature in
   the last stretch of the season.

## V0 lessons learned (from actually testing against the real engine)

Two real bugs were caught by running this against `kaggle_environments`
locally rather than just eyeballing the code -- worth recording since they'd
silently tank the score on a real submission:

1. **Planting capacity mismatch.** An early version planted on every empty
   tile it could reach with no limit. With only 1-3 units on the farm, most
   planted tiles never got watered in time and turned into weeds before
   ever producing anything -- final score $20 vs. the trivial single-tile
   `starter` baseline's $3,400+. Fixed by capping concurrently-growing
   tiles to `_MAX_TILES_PER_UNIT` (2) per unit, and hiring extra hands to
   raise that cap.
2. **Harvest-before-maturity no-op.** `HARVEST` silently does nothing until
   `day - planted_day >= first_yield_day` for that crop -- but a freshly
   planted one-time crop already reports `yield_units = 1` (the banked base
   yield), so a naive "harvestable if yield_units > 0" check kept trying to
   harvest an immature plant every turn instead of falling through to
   `WATER`. The plant died as a weed 2 days later, every time, forever.
   Fixed by gating harvestability on crop maturity too.

Both were invisible from reading the code or the docs alone -- they only
showed up by actually running full 720-turn episodes and inspecting the
`shed`/`money`/`plants` trace turn by turn.

A follow-up pass added two more fixes that weren't bugs exactly, just gaps
found by re-reading the full competition spec against the code -- neither
crashed anything, they just quietly left money on the table:

3. **Weeds were never cleared.** `DIG` removes a `WEED` tile, but nothing
   called it -- once a tile turned into a weed (random spawn chance, or any
   tile that slipped through unwatered), it stayed dead space for the rest
   of the season. Fixed by adding `DIG` as a planner priority between
   watering and planting.
4. **No endgame awareness.** The agent kept planting right up to turn 720
   with no check for whether a crop could actually mature in time -- e.g.
   planting a melon (10+ days to first yield) on day 25 just burns $80 for
   nothing. Fixed via `_crop_can_still_mature`, which excludes a crop from
   ranking/planting once there isn't enough season left for it to pay off.

## V1: land + hands + animals

V1 adds the three biggest levers from the "Next steps" list below:

- **Land buying** -- queues `BUY_LAND` for NE/SW/SE once affordable.
- **Hand scaling** -- `target_hands` grows with land owned
  (`_BASE_TARGET_HANDS + _HANDS_PER_EXTRA_QUADRANT * quadrants_owned`,
  capped at `_MAX_TARGET_HANDS`), instead of a fixed 2.
- **Animals** -- picks the single best-value animal (goose/cow/sheep) via
  `_animal_value_per_day`, and dedicates one hired hand to a full
  buy -> build structure -> place -> feed -> harvest -> care loop.

### V1 bug found by testing: land purchases starved the economy

The first cut of V1 bought land as its top priority, every single turn, as
soon as it was affordable -- no gating, no cap. Against `starter` this
**dropped** the score from V0's ~16,500 to ~8,000-11,000, i.e. land-buying
alone made the agent *worse*, not better. Tracing `money`/`unlocked_quadrants`
day by day showed why: the full $1,000 + $2,000 + $4,000 land bill got paid
within the first ~12 days out of a 3,000-starting-money, 30-day season,
leaving the agent at ~$0-150 in cash for most of the rest of the game. Land
by itself earns nothing -- it only pays off once there's cash left over for
seeds and hired hands to actually work it, and none of that capital was
available for the next three weeks.

Fixed by reordering spending priority to **hire hands, then buy seeds, then
spend any surplus on land** -- and capping land buying to at most one
quadrant per in-game day (gated to `hour == 0`, like hiring) with a small
cash cushion kept in reserve, instead of a greedy while-loop that could
buy all three quadrants back-to-back the moment funds allowed. This is the
same category of mistake as V0's two engine bugs: invisible from reading the
code, only visible by running full episodes and watching the money trace.

## Local test results

Run via `test_rl_agent.py`, full 720-turn season, both seats:

| Version | Opponent | Us | Them |
|---|---|---|---|
| V0 | `random` (seat 0) | 16,695 | 0 |
| V0 | `random` (seat 1) | 16,579 | 0 |
| V0 | `starter` (seat 0) | 16,575 | 3,464 |
| V0 | `starter` (seat 1) | 16,454 | 3,550 |
| V1 | `random` (seat 0) | 20,551 | 0 |
| V1 | `random` (seat 1) | 21,009 | 0 |
| V1 | `starter` (seat 0) | 19,353 | 3,588 |
| V1 | `starter` (seat 1) | 19,178 | 3,733 |

V1 is roughly a 15-25% improvement over V0 in 1-on-1 matches against
`random`/`starter` -- consistent with land+hands+animals being a real but
incremental gain once the money-starvation bug above was fixed, not the
"single largest score jump" it could have been if land/hands/animals were
fully exploited (see "Next steps" -- price-aware selling and opponent
modeling are likely bigger levers still on the table).

For context (not a fair fight, informational only): head-to-head against
this repo's existing tuned `submission.py` (V17) and against the uploaded
V16 "Best Models" submission, V1 still loses badly (1,660-2,565 vs
87,290-172,486). That's expected -- both of those agents are
opponent-aware and actively frontrun/undercut, and a head-to-head match
lets a price-aware opponent crash the shared market against a
price-naive one; V1's ~20,000 in isolation vs `starter` doesn't carry
over 1:1 into a match against an opponent that's actively working against
it. Opponent modeling and price-decay-aware selling (items 1-2 in "Next
steps") are what close that gap, not more land/hands/animals.

## How to re-test

```bash
pip install -U kaggle-environments
python3 test_rl_agent.py
```

Or manually, per the competition's own `AGENTS.md`:

```python
from kaggle_environments import make
env = make("kaggriculture", configuration={"episodeSteps": 720}, debug=True)
env.run(["rl_v0_agent.py", "starter"])
env.render(mode="ipython", width=1200, height=800)
```

## Next steps (V2+)

Roughly in order of expected impact:

1. **Price-decay-aware value model and staggered selling** -- right now the
   value estimate uses the *current* price and ignores that selling a lot of
   a premium good (strawberry/melon/milk/wool) crashes its own price (see
   the Price Function table in the engine's `README.md`); the agent also
   dumps the entire shed every single turn instead of spreading sales out.
   A better version would integrate the price curve over the batch being
   sold and pace sales accordingly.
2. **Opponent modeling** -- V1 is still completely opponent-blind (confirmed
   by the bad head-to-head result above). The existing `submission.py` in
   this repo shows the payoff of frontrunning/preemption; a value-model
   version would predict the opponent's likely sells and discount our own
   value estimate for goods they're about to dump.
3. **Fertilizer** -- V1 collects fertilizer as an animal byproduct but never
   uses it to boost crop yield.
4. **Actual learned value function** -- replace `_crop_value_per_day`'s
   hand-written formula with `Q(state, action)` learned from many simulated
   rollouts (self-play or vs. the existing agents in this repo), per the
   framing's suggested path: heuristics -> simulation data -> supervised
   value model -> full RL / self-play.
