# MACvengers Team - Memory Log

## Team Info
- Team: MACvengers
- Best submission: **Combined V16: Dynamic route selector + multi-step look-ahead preemption**
- Best score: **2962.3** | Rank: **Top 11**
- Kaggle: Only 2 slots run simultaneously

## Active Submissions (Kaggle)
| Slot | Submission | Score |
|------|-----------|-------|
| 1 (Anchor) | Combined V16 | **2962.3** (11th place) |
| 2 (Trial) | Combined V16 Agent V1.32.6 | 2907.9 |

## Key Files
- `/home/jaswanth/Kaggriculture/main.py` — current submission entry point
- `/home/jaswanth/Kaggriculture/combined_agent.py` — working agent (V19 baseline)
- `/home/jaswanth/Kaggriculture/decoded_agent.py` — source to compile from
- `/home/jaswanth/Kaggriculture/scratch/main_v20.py` — V20 candidate
- `/home/jaswanth/Kaggriculture/scratch/build_v20_agent.py` — V20 build script
- `/home/jaswanth/Kaggriculture/scratch/build_v19_agent.py` — V19 rebuild script

## V20 Agent Status
**Strategy**: Always-on preemption (sell premium crops 1-2 steps early to front-run clone copycats)

### What works:
- V19 baseline earns ~53k-55k on seed 0
- Preemption logic: frontrun STRAWBERRY/MELON/MILK/WOOL sells 1-2 steps ahead
- `_CLONE_CONFIDENCE` hardcoded to 2 (always active)
- No farmer detours (proven to reduce profits)

### What failed:
- Farmer detour to plant extra wheat/carrot: tiles are Struct objects locally, signature comparison unreliable
- Seed count poisoning: `private` data not visible to opponent agent
- Extra hired hands: wage drain caused bankruptcy on Day 3/4

### Current test results (V20 vs V19, Seed 0):
- Always-on preemption build: PENDING (running now)

## Key Technical Facts
- Workers teleport to [4,4] at step 24, 48, 72... (hour 0 of each day)
- Empty tiles at step 24: [(2,4), (4,2)] only
- V19 wheat tiles: (0,0),(0,3),(1,1),(1,4),(2,2),(3,1),(4,1) — all 7 occupied
- Local env tiles are Struct objects (not dicts) — `isinstance(tile, dict)` fails
- Step 1 market: only 1 order (SELL WHEAT 3) — extra BUY_SEED fits

## Build Commands
```bash
cd /home/jaswanth/Kaggriculture
python3 scratch/build_v20_agent.py   # builds combined_agent.py
cp combined_agent.py scratch/main_v20.py
python3 scratch/build_v19_agent.py   # rebuilds V19 baseline
```

## Submit to Kaggle (when ready)
```bash
cp scratch/main_v20.py main.py
tar -czf submission.tar.gz main.py
# Upload submission.tar.gz to Kaggle
```
